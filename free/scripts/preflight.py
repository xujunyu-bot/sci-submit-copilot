#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""投稿包预检：文件、元数据、匿名化、图件规格。

用法:
    python preflight.py --package <包含 submission.json 的目录> [--strict]

退出码: 0 通过(可有 warn) / 1 有 blocker / 2 运行错误
产物: <package>/preflight.json, <package>/preflight.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from dataclasses import dataclass, asdict, field
from pathlib import Path

try:
    from docx import Document
except Exception:  # pragma: no cover
    Document = None

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None

ROLE_EXT = {
    "manuscript": {".docx", ".doc", ".pdf", ".tex"},
    "title_page": {".docx", ".doc", ".pdf"},
    "cover_letter": {".docx", ".doc", ".pdf", ".txt"},
    "figure": {".tif", ".tiff", ".eps", ".png", ".jpg", ".jpeg", ".pdf", ".svg"},
    "table": {".docx", ".doc", ".xlsx", ".pdf"},
    "supplementary": {".docx", ".doc", ".pdf", ".xlsx", ".zip", ".mp4", ".csv"},
    "graphical_abstract": {".tif", ".tiff", ".png", ".jpg", ".jpeg", ".pdf", ".eps"},
    "highlights": {".docx", ".doc", ".pdf", ".txt"},
    "references": {".bib", ".ris", ".enw", ".txt"},
    "data": {".zip", ".csv", ".xlsx", ".txt", ".pdf"},
    "checklist": {".docx", ".doc", ".pdf", ".txt"},
    "other": set(),
}

FIGURE_EXTS = ROLE_EXT["figure"]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

DEFAULT_LIMITS = {
    "abstract_words_max": 350,
    "title_chars_max": 250,
    "keywords_min": 3,
    "keywords_max": 10,
    "figures_max": 10,
    "file_mb_max": 50,
}


@dataclass
class Finding:
    level: str  # blocker | warn | info
    code: str
    message: str
    hint: str = ""


@dataclass
class Report:
    package: str
    blockers: list = field(default_factory=list)
    warns: list = field(default_factory=list)
    infos: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def add(self, level: str, code: str, message: str, hint: str = "") -> None:
        f = Finding(level, code, message, hint)
        {"blocker": self.blockers, "warn": self.warns, "info": self.infos}[level].append(f)


def words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", text or ""))


def load_package(pkg: Path) -> dict:
    sp = pkg / "submission.json"
    if not sp.exists():
        raise SystemExit(f"[FATAL] 缺少 {sp}；可先运行 scan_package.py 生成草稿，或复制 templates/submission.example.json")
    try:
        return json.loads(sp.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"[FATAL] submission.json 不是合法 JSON: {e}")


def validate_structure(data: dict, rep: Report) -> None:
    for key in ("project", "journal", "metadata", "files"):
        if key not in data:
            rep.add("blocker", "schema.missing", f"缺少顶层字段 {key}")
    j = data.get("journal", {}) or {}
    for key in ("name", "publisher", "portal"):
        if not j.get(key):
            rep.add("blocker", "schema.journal", f"journal.{key} 为空")
    if j.get("publisher") not in {"elsevier", "springer", "frontiers", "bmj", "baishideng", "mdpi", "other"}:
        rep.add("warn", "schema.publisher", f"未识别的 publisher: {j.get('publisher')!r}，适配器将无法自动选择")
    m = data.get("metadata", {}) or {}
    for key in ("title", "abstract", "keywords", "authors"):
        if not m.get(key):
            rep.add("blocker", "schema.metadata", f"metadata.{key} 为空")
    if not isinstance(data.get("files"), list) or not data.get("files"):
        rep.add("blocker", "schema.files", "files 必须是非空数组")


def check_files(pkg: Path, data: dict, rep: Report) -> None:
    files = data.get("files") or []
    limits = {**DEFAULT_LIMITS, **(data.get("journal", {}).get("limits") or {})}
    seen_roles = {}
    figure_labels = []
    total_mb = 0.0

    for idx, f in enumerate(files):
        role = f.get("role", "other")
        rel = f.get("path", "")
        if not rel:
            rep.add("blocker", "file.path", f"files[{idx}] 缺少 path")
            continue
        p = (pkg / rel).resolve()
        if not p.exists():
            rep.add("blocker", "file.missing", f"文件不存在: {rel}", "检查相对路径是否相对 submission.json 所在目录")
            continue
        if p.stat().st_size == 0:
            rep.add("blocker", "file.empty", f"空文件: {rel}")
            continue
        mb = p.stat().st_size / 1024 / 1024
        total_mb += mb
        if mb > limits["file_mb_max"]:
            rep.add("warn", "file.size", f"{rel} 为 {mb:.1f} MB，超过阈值 {limits['file_mb_max']} MB", "多数门户单文件上限 20–50 MB，压缩或拆分")
        ext = p.suffix.lower()
        if role in ROLE_EXT and ROLE_EXT[role] and ext not in ROLE_EXT[role]:
            rep.add("warn", "file.ext", f"{rel} 扩展名 {ext} 与角色 {role} 常见格式不符")
        if not SAFE_NAME_RE.match(p.name):
            rep.add("warn", "file.name", f"文件名含空格/中文/特殊字符: {p.name}", "统一改成 Fig1.tif / Manuscript.docx 这类 ASCII 名")
        if role in ("manuscript", "title_page", "cover_letter"):
            seen_roles.setdefault(role, []).append(rel)
        if role == "figure":
            if f.get("label"):
                figure_labels.append(f["label"])
                check_figure(p, f.get("label"), rep, limits)
            else:
                rep.add("warn", "figure.label", f"图 {rel} 没有 label，上传后需要人工选 Figure 编号")

    for role, paths in seen_roles.items():
        if len(paths) > 1:
            rep.add("warn", "file.duplicate", f"角色 {role} 有多个文件: {paths}", "确认门户是否允许多个；否则合并")
    if figure_labels:
        dup = {x for x in figure_labels if figure_labels.count(x) > 1}
        if dup:
            rep.add("blocker", "figure.duplicate", f"图编号重复: {sorted(dup)}")
        if len(figure_labels) > limits["figures_max"]:
            rep.add("warn", "figure.count", f"图 {len(figure_labels)} 张，超过阈值 {limits['figures_max']}")

    rep.stats["file_count"] = len(files)
    rep.stats["total_mb"] = round(total_mb, 2)

    roles = {f.get("role") for f in files}
    if "manuscript" not in roles:
        rep.add("blocker", "role.manuscript", "没有 manuscript 角色文件")
    if data.get("journal", {}).get("review_model") == "double-blind":
        if "title_page" not in roles:
            rep.add("warn", "role.title_page", "双盲投稿但没有单独 title_page", "把作者、单位、致谢、基金移到 Title Page")
    if "cover_letter" not in roles:
        rep.add("warn", "role.cover_letter", "没有 cover_letter", "多数期刊要求投稿信")
    if "references" not in roles:
        rep.add("info", "role.references", "没有独立 refs.bib（若参考文献已嵌在正文可忽略）")


def check_figure(p: Path, label: str, rep: Report, limits: dict) -> None:
    if Image is None:
        return
    try:
        with Image.open(p) as im:
            dpi = im.info.get("dpi")
            w_px = im.size[0]
            if dpi:
                dpi_x = float(dpi[0]) if isinstance(dpi, (tuple, list)) else float(dpi)
                width_mm = w_px / dpi_x * 25.4
                rep.stats.setdefault("figures", []).append({"label": label, "dpi": round(dpi_x), "width_mm": round(width_mm, 1)})
                if dpi_x < 299.5:
                    rep.add("warn", "figure.dpi", f"{label} 分辨率 {dpi_x:.0f} dpi < 300", "多数期刊要求线条图 ≥600 dpi、灰度/彩图 ≥300 dpi")
                if width_mm < 80:
                    rep.add("warn", "figure.width", f"{label} 宽 {width_mm:.1f} mm，单栏通常 80–90 mm")
            else:
                rep.add("info", "figure.dpi", f"{label} 未写入 dpi 元数据，门户/排版可能按 72 dpi 处理")
    except Exception as e:
        rep.add("warn", "figure.read", f"{label} 无法读取图像信息: {e}")


def check_metadata(data: dict, rep: Report) -> None:
    m = data.get("metadata", {}) or {}
    limits = {**DEFAULT_LIMITS, **(data.get("journal", {}).get("limits") or {})}
    title = (m.get("title") or "").strip()
    if len(title) < 10:
        rep.add("blocker", "meta.title", "标题过短或为空")
    if len(title) > limits["title_chars_max"]:
        rep.add("warn", "meta.title_len", f"标题 {len(title)} 字符，超过阈值 {limits['title_chars_max']}")
    if re.search(r"\b(TBD|TODO|待定|xxx)\b", title, re.I):
        rep.add("blocker", "meta.title_placeholder", "标题里还有占位词")

    abstract = m.get("abstract") or ""
    wc = words(abstract)
    rep.stats["abstract_words"] = wc
    if wc < 80:
        rep.add("warn", "meta.abstract_short", f"摘要 {wc} 词，可能不完整")
    if wc > limits["abstract_words_max"]:
        rep.add("warn", "meta.abstract_len", f"摘要 {wc} 词，超过阈值 {limits['abstract_words_max']}", "按目标刊 Guide for Authors 删减，不同刊 200–350 不等")
    if re.search(r"Background:|Methods:|Results:|Conclusions:", abstract) and wc > limits["abstract_words_max"]:
        rep.add("info", "meta.abstract_struct", "结构化摘要，注意门户可能要求分栏填写")

    kws = m.get("keywords") or []
    if len(kws) < limits["keywords_min"]:
        rep.add("warn", "meta.keywords", f"关键词只有 {len(kws)} 个，少于 {limits['keywords_min']}")
    if len(kws) > limits["keywords_max"]:
        rep.add("warn", "meta.keywords", f"关键词 {len(kws)} 个，多于 {limits['keywords_max']}")
    if any("," in k for k in kws):
        rep.add("warn", "meta.keywords_comma", "关键词里含逗号，部分门户按逗号拆分会造成错位")

    authors = m.get("authors") or []
    affs = {a.get("id") for a in (m.get("affiliations") or [])}
    corresponding = 0
    for i, a in enumerate(authors):
        who = f"{a.get('given','')} {a.get('family','')}".strip() or f"authors[{i}]"
        if not a.get("family"):
            rep.add("blocker", "meta.author_family", f"{who} 缺 family name")
        if a.get("corresponding"):
            corresponding += 1
            if not a.get("email"):
                rep.add("blocker", "meta.corresponding_email", f"通讯作者 {who} 没有 email")
        email = a.get("email")
        if email and not EMAIL_RE.match(email):
            rep.add("warn", "meta.email", f"{who} 邮箱格式可疑: {email}")
        ids = a.get("affiliations") or []
        if not ids:
            rep.add("blocker", "meta.author_aff", f"{who} 没有单位")
        for aid in ids:
            if aid not in affs:
                rep.add("blocker", "meta.aff_ref", f"{who} 引用了不存在的单位 id={aid}")
    if authors and corresponding != 1:
        rep.add("blocker", "meta.corresponding", f"通讯作者数量为 {corresponding}，必须恰好 1 个")


def docx_text_and_meta(p: Path) -> tuple[str, dict, list]:
    """返回 (全文, 元数据, 结构问题列表)。"""
    text_parts: list[str] = []
    meta: dict = {}
    issues: list[str] = []
    if Document is None:
        return "", {"__error__": "python-docx 不可用"}, ["python-docx 不可用，跳过 docx 深度检查"]
    try:
        doc = Document(str(p))
    except Exception as e:
        return "", {"__error__": str(e)}, [f"无法打开 docx: {e}"]
    for para in doc.paragraphs:
        text_parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text_parts.append(cell.text)
    for section in doc.sections:
        for part in (section.header, section.footer):
            try:
                for para in part.paragraphs:
                    text_parts.append(para.text)
            except Exception:
                pass
    cp = doc.core_properties
    meta = {
        "author": cp.author or "",
        "last_modified_by": cp.last_modified_by or "",
        "title": cp.title or "",
        "comments": cp.comments or "",
        "created": str(cp.created or ""),
    }
    try:
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            if "word/comments.xml" in names:
                issues.append("文档内含批注 (comments.xml)")
            xml = z.read("word/document.xml").decode("utf-8", "ignore")
            if "<w:ins " in xml or "<w:del " in xml:
                issues.append("文档含未接受的修订 (tracked changes)")
    except Exception:
        pass
    return "\n".join(text_parts), meta, issues


SELF_ID_PATTERNS = [
    (r"(?im)^\s*acknowledg(e)?ments?\b", "致谢段"),
    (r"(?im)^\s*funding\b", "基金段"),
    (r"(?im)^\s*author contributions?\b", "作者贡献段"),
    (r"(?im)^\s*(conflict of interest|competing interests?|declaration of interests)\b", "利益冲突声明"),
    (r"\b(our (previous|earlier|prior) (work|study|paper|report))\b", "自引式自我指认"),
    (r"\b(we (have )?previously (reported|shown|published))\b", "自引式自我指认"),
]

# 与 metadata 无关的通用自我指认线索：metadata 里通常已把作者/单位删空，
# 所以正文扫描不能只依赖 terms 列表，否则最该拦的泄漏反而漏掉。
EMAIL_SCAN_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
REF_HEAD_RE = re.compile(r"(?im)^[ \t]*(references|reference list|bibliography|参考文献|参考资料)[ \t]*$")
AFFIL_LINE_RE = re.compile(
    r"(?im)^[^\n]{0,160}?\b(department of|division of|school of|faculty of|college of|"
    r"institute of|institute for|university|university hospital|hospital|laboratory|"
    r"academy of|centre for|center for)\b[^\n]{0,160}$"
)
AFFIL_CJK_RE = re.compile(r"(大学|学院|研究所|研究院|重点实验室|附属[\u4e00-\u9fa5]{0,8}医院|[\u4e00-\u9fa5]{2,10}医院)")


def body_before_references(text: str) -> str:
    """只看参考文献之前的部分：参考文献里本来就有别人的单位，扫了全是假阳性。"""
    mm = REF_HEAD_RE.search(text)
    return text[: mm.start()] if mm else text


def scan_generic_identity(text: str) -> tuple[list[str], list[str]]:
    """返回 (邮箱列表, 疑似单位行列表)，均为去重后的片段。"""
    body = body_before_references(text)
    emails: list[str] = []
    for mm in EMAIL_SCAN_RE.finditer(body):
        val = mm.group(0)
        if val not in emails:
            emails.append(val)
    affil: list[str] = []
    for line in body.splitlines():
        s = line.strip()
        if not s or len(s) > 200:
            continue
        if AFFIL_LINE_RE.search(s) or AFFIL_CJK_RE.search(s):
            if s not in affil:
                affil.append(s)
    return emails[:5], affil[:5]


def check_anonymity(data: dict, pkg: Path, rep: Report) -> None:
    if data.get("journal", {}).get("review_model") != "double-blind":
        rep.add("info", "anon.skip", "非双盲，跳过匿名化扫描")
        return
    m = data.get("metadata", {}) or {}
    terms: list[tuple[str, str]] = []
    for a in m.get("authors") or []:
        fam = (a.get("family") or "").strip()
        if len(fam) >= 3:
            terms.append((fam, f"作者姓氏 {fam}"))
        if a.get("email"):
            terms.append((a["email"], f"作者邮箱 {a['email']}"))
    for aff in m.get("affiliations") or []:
        name = (aff.get("name") or "").strip()
        if len(name) >= 4:
            terms.append((name, f"单位 {name}"))
        city = (aff.get("city") or "").strip()
        if len(city) >= 4:
            terms.append((city, f"城市 {city}"))

    scanned = 0
    for f in data.get("files") or []:
        role = f.get("role")
        if role not in ("manuscript", "figure", "supplementary"):
            continue
        p = pkg / f.get("path", "")
        if not p.exists():
            continue
        if p.suffix.lower() != ".docx":
            if role == "manuscript" and p.suffix.lower() == ".pdf":
                rep.add("warn", "anon.pdf", "正文是 PDF，无法逐段扫描匿名信息，请人工通读", "双盲稿件建议保留 docx 源文件用于检查")
            continue
        text, meta, issues = docx_text_and_meta(p)
        scanned += 1
        for issue in issues:
            rep.add("warn", "anon.docx_struct", f"{f.get('path')}: {issue}")
        low = text.lower()
        for term, label in terms:
            if len(term) < 3:
                continue
            if re.search(r"(?<![A-Za-z])" + re.escape(term.lower()) + r"(?![A-Za-z])", low):
                rep.add("blocker", "anon.term", f"{f.get('path')} 中出现 {label}",
                        "双盲要求正文/图/补充材料都不含身份信息；移到 Title Page")
        for pat, label in SELF_ID_PATTERNS:
            if re.search(pat, text):
                lvl = "blocker" if label in ("致谢段", "作者贡献段") else "warn"
                rep.add(lvl, "anon.section", f"{f.get('path')} 含「{label}」", "双盲稿件应删除或移到 Title Page")
        emails, affils = scan_generic_identity(text)
        for em in emails:
            rep.add("blocker", "anon.email", f"{f.get('path')} 正文出现邮箱 {em}",
                    "双盲正文不能出现任何邮箱，移到 Title Page")
        for line in affils:
            rep.add("warn", "anon.affil", f"{f.get('path')} 疑似单位行: {line[:80]}",
                    "双盲正文一般要删掉单位/院系/医院名；确认是否属于必须保留的方法学描述")
        for key in ("author", "last_modified_by", "comments", "title", "subject",
                    "category", "keywords", "identifier", "content_status"):
            val = (meta.get(key) or "").strip()
            if val and any(t.lower() in val.lower() for t, _ in terms if len(t) >= 3):
                rep.add("warn", "anon.metadata", f"{f.get('path')} 文档属性 {key}={val!r} 暴露身份", "清除 Word 作者/最后修改者属性")
    if scanned == 0:
        rep.add("info", "anon.none", "没有可扫描的 docx 正文")


def write_reports(pkg: Path, rep: Report) -> None:
    payload = {
        "package": rep.package,
        "blockers": [asdict(x) for x in rep.blockers],
        "warns": [asdict(x) for x in rep.warns],
        "infos": [asdict(x) for x in rep.infos],
        "stats": rep.stats,
    }
    (pkg / "preflight.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [f"# 投稿预检报告", "", f"包目录: `{rep.package}`", ""]
    lines.append(f"结论: **{'不通过' if rep.blockers else '通过'}** — blocker {len(rep.blockers)} / warn {len(rep.warns)} / info {len(rep.infos)}")
    lines.append("")
    if rep.stats:
        lines.append("统计: " + ", ".join(f"{k}={v}" for k, v in rep.stats.items() if k != "figures"))
        lines.append("")
    for title, items in (("Blocker（必须修）", rep.blockers), ("Warning（建议修）", rep.warns), ("Info", rep.infos)):
        if not items:
            continue
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| 代码 | 说明 | 建议 |")
        lines.append("|---|---|---|")
        for x in items:
            lines.append(f"| `{x.code}` | {x.message} | {x.hint} |")
        lines.append("")
    (pkg / "preflight.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True, help="包含 submission.json 的目录")
    ap.add_argument("--strict", action="store_true", help="把 warn 也视为失败")
    args = ap.parse_args()
    pkg = Path(args.package).resolve()
    if not pkg.is_dir():
        print(f"[FATAL] 不是目录: {pkg}")
        return 2
    data = load_package(pkg)
    rep = Report(package=str(pkg))
    validate_structure(data, rep)
    check_files(pkg, data, rep)
    check_metadata(data, rep)
    check_anonymity(data, pkg, rep)
    write_reports(pkg, rep)

    print(f"预检: {pkg}")
    print(f"  blocker={len(rep.blockers)} warn={len(rep.warns)} info={len(rep.infos)}")
    for x in rep.blockers:
        print(f"  [BLOCK] {x.message}  -> {x.hint}")
    for x in rep.warns[:20]:
        print(f"  [warn ] {x.message}")
    print(f"  报告: {pkg / 'preflight.md'}")
    if rep.blockers:
        return 1
    if args.strict and rep.warns:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
