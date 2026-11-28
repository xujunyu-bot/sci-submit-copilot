#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把一锅乱炖的投稿材料整理成标准投稿包，然后自动跑预检。

输入：一个装了 manuscript / 图 / 补充材料 / cover letter 的文件夹（文件名不必规范）
输出：<out>/ 下按角色归位的文件 + submission.json + prepare-report.md + preflight.*

用法:
    python prepare.py --source <原始材料目录> --out <投稿包目录> --profile mdpi
    python prepare.py ... --review-model double-blind --fig-dpi 300

退出码: 0 已就绪（允许 warn） / 1 预检有 blocker / 2 运行错误
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scan_package import classify, docx_fields  # noqa: E402

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None

ROLE_ORDER = ["manuscript", "title_page", "cover_letter", "graphical_abstract", "highlights",
              "supplementary", "table", "figure", "references", "data", "checklist", "checklist", "other"]
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".eps", ".svg", ".pdf"}
DOCX_LIKE = {".docx"}


def ascii_name(name: str) -> str:
    stem, dot, ext = name.rpartition(".")
    if not dot:
        stem, ext = name, ""
    stem = re.sub(r"[^\w.-]+", "_", stem, flags=re.UNICODE)
    stem = re.sub(r"_+", "_", stem).strip("._") or "file"
    return f"{stem}.{ext.lower()}" if ext else stem


def natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def figure_number(p: Path) -> int | None:
    m = re.search(r"(?i)(?:fig(?:ure)?|图)\s*[_\-]?\s*(\d+)", p.name)
    return int(m.group(1)) if m else None


def scrub_docx(path: Path) -> list[str]:
    """清掉 docx 的身份元数据与批注，返回做过的操作。"""
    ops: list[str] = []
    try:
        from docx import Document
        doc = Document(str(path))
        cp = doc.core_properties
        for attr in ("author", "last_modified_by", "comments", "title", "subject",
                     "category", "keywords", "content_status", "identifier", "version"):
            try:
                if getattr(cp, attr, ""):
                    setattr(cp, attr, "")
                    ops.append(f"清空 core.{attr}")
            except Exception as e:
                ops.append(f"core.{attr} 未能清空({e})")
        try:
            if getattr(cp, "revision", 0) not in (0, 1):
                cp.revision = 1
                ops.append("重置 core.revision")
        except Exception:
            pass
        doc.save(str(path))
    except Exception as e:  # pragma: no cover
        return [f"docx 元数据清理失败: {e}"]

    tmp = path.with_name(path.stem + ".scrub.tmp")
    try:
        with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/comments.xml":
                    ops.append("删除 word/comments.xml")
                    continue
                data = zin.read(item.filename)
                if item.filename == "word/document.xml":
                    s = data.decode("utf-8")
                    s2 = re.sub(r"<w:commentRange(?:Start|End)[^>]*/>", "", s)
                    s2 = re.sub(r"<w:commentReference[^>]*/>", "", s2)
                    if s2 != s:
                        ops.append("清理正文批注标记")
                    data = s2.encode("utf-8")
                elif item.filename == "word/_rels/document.xml.rels":
                    s = data.decode("utf-8")
                    s2 = re.sub(r"<Relationship[^>]*comments\.xml[^>]*/>", "", s)
                    if s2 != s:
                        ops.append("移除 comments 关系")
                    data = s2.encode("utf-8")
                elif item.filename == "[Content_Types].xml":
                    s = data.decode("utf-8")
                    s2 = re.sub(r"<Override[^>]*comments\.xml[^>]*/>", "", s)
                    if s2 != s:
                        ops.append("移除 comments 内容类型")
                    data = s2.encode("utf-8")
                zout.writestr(item, data)
        tmp.replace(path)
    except Exception as e:
        tmp.unlink(missing_ok=True)
        ops.append(f"批注清理失败: {e}")
    return ops


def convert_figure(src: Path, dst: Path, dpi: int) -> tuple[bool, str]:
    """把位图统一转 TIFF；像素不足时不放大，只写 dpi 元数据并告警。"""
    if Image is None:
        shutil.copy2(src, dst)
        return False, "Pillow 缺失，未转换"
    try:
        with Image.open(src) as im:
            w = im.size[0]
            native_mm = w / dpi * 25.4
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im, mask=im.split()[-1])
                im = bg
            elif im.mode not in ("RGB", "L", "CMYK"):
                im = im.convert("RGB")
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.save(dst, format="TIFF", compression="tiff_lzw", dpi=(dpi, dpi))
            msg = f"{w}px → {dst.name}（按 {dpi} dpi 折算宽 {native_mm:.0f} mm）"
            if native_mm < 80:
                msg += " ⚠ 像素不足单栏 80 mm"
            return True, msg
    except Exception as e:
        shutil.copy2(src, dst)
        return False, f"转换失败（{e}），已原样复制"


def plan_targets(files: list[Path], role_hints: dict[Path, str] | None = None) -> dict[Path, tuple[str, str]]:
    """返回 {源文件: (目标相对路径, 角色)}。role_hints 优先于文件名规则。"""
    mapping: dict[Path, tuple[str, str]] = {}
    hints = role_hints or {}

    def role_of(p: Path) -> str:
        return hints.get(p) or classify(p)

    figs = [p for p in files if role_of(p) == "figure"]
    figs.sort(key=natural_key)
    fig_seq = 0
    used: set[str] = set()

    def unique(rel: str) -> str:
        if rel not in used:
            used.add(rel)
            return rel
        stem, dot, ext = rel.rpartition(".")
        i = 2
        while f"{stem}-{i}.{ext}" in used:
            i += 1
        rel = f"{stem}-{i}.{ext}"
        used.add(rel)
        return rel

    for p in sorted(files, key=natural_key):
        role = role_of(p)
        ext = p.suffix.lower()
        if role == "figure":
            fig_seq += 1
            n = figure_number(p) or fig_seq
            target_ext = ".tif" if ext in {".png", ".jpg", ".jpeg"} else ext
            rel = unique(f"figures/Fig{n}{target_ext}")
        elif role == "table":
            m = re.search(r"(\d+)", p.name)
            rel = unique(f"tables/Table{m.group(1) if m else fig_seq}{ext}")
        elif role == "supplementary":
            rel = unique(f"supplementary/{ascii_name(p.name)}")
        elif role == "title_page":
            rel = unique(f"title_page{ext}")
        elif role == "cover_letter":
            rel = unique(f"cover_letter{ext}")
        elif role == "graphical_abstract":
            rel = unique(f"graphical_abstract{ext}")
        elif role == "highlights":
            rel = unique(f"highlights{ext}")
        elif role == "manuscript":
            rel = unique(f"manuscript{ext}")
        elif role == "references":
            rel = unique(f"refs{ext}")
        elif role == "data":
            rel = unique(f"data/{ascii_name(p.name)}")
        elif role == "checklist":
            rel = unique(f"checklist/{ascii_name(p.name)}")
        else:
            rel = unique(f"misc/{ascii_name(p.name)}")
        mapping[p] = (rel, role)
    return mapping


def load_profile(profile_id: str) -> dict:
    p = HERE.parent / "profiles" / f"{profile_id}.json"
    if not p.exists():
        raise SystemExit(f"[FATAL] 未知 profile: {profile_id}（可选: {', '.join(x.stem for x in (HERE.parent / 'profiles').glob('*.json'))}）")
    return json.loads(p.read_text(encoding="utf-8"))


def build_json(src: Path, out: Path, mapping, profile: dict, args) -> dict:
    files = []
    for source, (rel, role) in mapping.items():
        item = {"path": rel, "role": role}
        if role == "figure":
            n = figure_number(source)
            item["label"] = f"Fig {n}" if n else rel
        files.append(item)
    files.sort(key=lambda f: (ROLE_ORDER.index(f["role"]) if f["role"] in ROLE_ORDER else 99, f["path"]))

    manuscript = next((s for s, (rel, role) in mapping.items() if role == "manuscript"), None)
    fields = docx_fields(manuscript) if manuscript else {"title": "", "abstract": "", "keywords": []}

    authors, affiliations = [], []
    for candidate in [Path(args.authors) if args.authors else None, src / "authors.json"]:
        if candidate and candidate.exists():
            loaded = json.loads(candidate.read_text(encoding="utf-8-sig"))
            if isinstance(loaded, dict):
                authors = loaded.get("authors", [])
                affiliations = loaded.get("affiliations", [])
            elif isinstance(loaded, list):
                authors = loaded
            break

    base = {}
    if (out / "submission.json").exists():
        base = json.loads((out / "submission.json").read_text(encoding="utf-8-sig"))

    journal = {
        "name": args.journal_name or base.get("journal", {}).get("name") or profile.get("name", ""),
        "publisher": profile.get("publisher", "other"),
        "portal": profile.get("portal", ""),
        "url": profile.get("url", ""),
        "article_type": args.article_type or base.get("journal", {}).get("article_type") or profile.get("article_type", ""),
        "review_model": args.review_model or profile.get("review_model", "single-blind"),
        "limits": {**profile.get("limits", {}), **base.get("journal", {}).get("limits", {})},
    }
    meta = {
        "title": (base.get("metadata", {}).get("title") or fields["title"]),
        "running_title": base.get("metadata", {}).get("running_title", ""),
        "abstract": (base.get("metadata", {}).get("abstract") or fields["abstract"]),
        "keywords": (base.get("metadata", {}).get("keywords") or fields["keywords"]),
        "authors": authors or base.get("metadata", {}).get("authors", []),
        "affiliations": affiliations or base.get("metadata", {}).get("affiliations", []),
        "declarations": base.get("metadata", {}).get("declarations", {}),
        "cover_letter": base.get("metadata", {}).get("cover_letter", {}),
    }
    return {"project": args.project or out.name, "journal": journal, "metadata": meta, "files": files}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="原始材料目录")
    ap.add_argument("--out", required=True, help="生成的投稿包目录（不能与 source 相同）")
    ap.add_argument("--profile", default="generic", help="期刊预置: mdpi/springer/elsevier/frontiers/bmj/baishideng/generic")
    ap.add_argument("--journal-name", default="")
    ap.add_argument("--article-type", default="")
    ap.add_argument("--review-model", default="", choices=["", "double-blind", "single-blind", "open"])
    ap.add_argument("--authors", default="", help="authors.json 路径；默认找 <source>/authors.json")
    ap.add_argument("--project", default="")
    ap.add_argument("--fig-dpi", type=int, default=0, help="覆盖 profile 的图 dpi")
    ap.add_argument("--no-convert", action="store_true", help="只复制，不把位图转 TIFF")
    ap.add_argument("--force", action="store_true", help="目标目录已存在时允许覆盖")
    ap.add_argument("--skip-preflight", action="store_true")
    args = ap.parse_args()

    src = Path(args.source).resolve()
    out = Path(args.out).resolve()
    if not src.is_dir():
        print(f"[FATAL] 源目录不存在: {src}")
        return 2
    if src == out:
        print("[FATAL] --source 与 --out 不能相同（请先复制一份再整理，避免覆盖原件）")
        return 2
    if out.exists() and any(out.iterdir()) and not args.force:
        print(f"[FATAL] 目标目录非空: {out}；加 --force 覆盖")
        return 2

    out.mkdir(parents=True, exist_ok=True)
    profile = load_profile(args.profile)
    dpi = args.fig_dpi or profile.get("figure", {}).get("dpi", 300)

    files = [p for p in sorted(src.rglob("*")) if p.is_file() and not p.name.startswith(".")]
    files = [p for p in files if p.name not in {"submission.json", "preflight.json", "preflight.md",
                                                "prepare-report.md", "prepare-report.json", "authors.json"}]
    if not files:
        print("[FATAL] 源目录没有可用文件")
        return 2

    hints: dict[Path, str] = {}
    if not any(classify(p) == "manuscript" for p in files):
        cands = [p for p in files if p.suffix.lower() in (DOCX_LIKE | {".pdf"})]
        if len(cands) == 1:
            hints[cands[0]] = "manuscript"
    mapping = plan_targets(files, hints)
    report = {"source": str(src), "out": str(out), "profile": args.profile, "actions": [], "warnings": []}
    if hints:
        report["warnings"].append(
            f"文件名里没有正文线索，已把唯一的正文类文件 {hints and list(hints)[0].name} 当作 manuscript；如不对请改名后重跑"
        )

    for source, (rel, role) in mapping.items():
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        ext = source.suffix.lower()
        if role == "figure" and not args.no_convert and ext in {".png", ".jpg", ".jpeg"}:
            ok, msg = convert_figure(source, dst, dpi)
            report["actions"].append({"from": str(source.relative_to(src)), "to": rel, "role": role, "note": msg})
            if not ok and "像素不足" in msg:
                report["warnings"].append(msg)
        else:
            shutil.copy2(source, dst)
            note = "复制"
            if role == "figure" and ext in {".tif", ".tiff"}:
                note = "复制（TIFF 原样保留，dpi 由预检核查）"
            report["actions"].append({"from": str(source.relative_to(src)), "to": rel, "role": role, "note": note})

    if args.review_model == "double-blind" or (not args.review_model and profile.get("review_model") == "double-blind"):
        for item in report["actions"]:
            if Path(item["to"]).suffix.lower() in DOCX_LIKE:
                ops = scrub_docx(out / item["to"])
                if ops:
                    item["note"] = (item["note"] + "；" if item["note"] else "") + "匿名化: " + "；".join(ops)

    data = build_json(src, out, mapping, profile, args)
    (out / "submission.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [f"# 整理报告 {out.name}", "",
             f"- 源: `{src}`", f"- 预置: `{args.profile}`（{profile.get('name', '')}）",
             f"- 审稿模式: `{data['journal']['review_model']}`", "",
             "| 源文件 | 归位到 | 角色 | 处理 |", "|---|---|---|---|"]
    for a in report["actions"]:
        lines.append(f"| {a['from']} | `{a['to']}` | {a['role']} | {a['note']} |")
    if not data["metadata"]["authors"]:
        report["warnings"].append("没有 authors 信息：请补 authors.json 或直接编辑 submission.json 的 metadata.authors（预检会因此报 blocker）")
    if report["warnings"]:
        lines += ["", "## 警告"] + [f"- {w}" for w in report["warnings"]]
    roles = {}
    for _, (rel, role) in mapping.items():
        roles[role] = roles.get(role, 0) + 1
    lines += ["", "## 角色统计", ", ".join(f"{k}={v}" for k, v in sorted(roles.items()))]
    (out / "prepare-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "prepare-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"已整理到: {out}")
    for a in report["actions"]:
        print(f"  {a['from']}  ->  {a['to']}  [{a['role']}] {a['note']}")
    for w in report["warnings"]:
        print(f"  [warn] {w}")

    if args.skip_preflight:
        return 0
    sys.stdout.flush()
    print("\n--- 预检 ---", flush=True)
    proc = subprocess.run([sys.executable, str(HERE / "preflight.py"), "--package", str(out)])
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
