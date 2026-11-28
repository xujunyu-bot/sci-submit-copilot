#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""扫描一个已按角色整理好的投稿文件夹，生成 submission.draft.json。

只做“猜角色 + 抄元数据”，作者/单位/声明仍需人工补全。
用法: python scan_package.py --dir <投稿文件夹> [--force]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    from docx import Document
except Exception:  # pragma: no cover
    Document = None

ROLE_RULES = [
    ("title_page", r"title[\s_-]?page|标题页|作者信息"),
    ("cover_letter", r"cover[\s_-]?letter|投稿信"),
    ("graphical_abstract", r"graphical[\s_-]?abstract|graphic[\s_-]?abstract|图文摘要"),
    ("highlights", r"highlight|亮点"),
    ("checklist", r"consort|prisma|strobe|checklist|清单"),
    ("supplementary", r"supp|supplement|附录|补充"),
    ("table", r"^table[\s_-]?\d|表\d"),
    ("figure", r"^fig(ure)?[\s_-]?\d|^图\d"),
    ("references", r"\.(bib|ris|enw)$|refs?\b"),
    ("manuscript", r"manuscript|main[\s_-]?text|main[\s_-]?doc|正文|全文|原稿|稿件|稿子|论文正文"),
]


def classify(path: Path) -> str:
    name = path.name.lower()
    for role, pat in ROLE_RULES:
        if re.search(pat, name):
            return role
    return "other"


def docx_fields(p: Path) -> dict:
    out = {"title": "", "abstract": "", "keywords": []}
    if Document is None or p.suffix.lower() != ".docx":
        return out
    try:
        doc = Document(str(p))
    except Exception:
        return out
    paras = [x.text.strip() for x in doc.paragraphs if x.text.strip()]
    for i, t in enumerate(paras[:15]):
        if 20 <= len(t) <= 300 and not re.match(r"(?i)^(abstract|keywords|introduction|running title|short title)", t):
            out["title"] = t
            break
    joined = "\n".join(paras)
    m = re.search(r"(?is)\babstract\b[:\s]*(.+?)(?:\n\s*(?:keywords?|key words)\b|\n\s*1\.?\s*introduction\b)", joined)
    if m:
        out["abstract"] = re.sub(r"\s+", " ", m.group(1)).strip()[:4000]
    m = re.search(r"(?is)\b(?:keywords?|key words)\b[:\s]*(.+)", joined)
    if m:
        line = m.group(1).split("\n")[0]
        out["keywords"] = [k.strip(" .;") for k in re.split(r"[;,]", line) if k.strip(" .;")][:10]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--force", action="store_true", help="覆盖已存在的 submission.json")
    args = ap.parse_args()
    root = Path(args.dir).resolve()
    if not root.is_dir():
        print(f"[FATAL] 不是目录: {root}")
        return 2
    out = root / "submission.json"
    if out.exists() and not args.force:
        print(f"[FATAL] {out} 已存在，加 --force 覆盖（会丢手工填写内容）")
        return 2

    files = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.name.startswith("."):
            continue
        if p.name in {"submission.json", "preflight.json", "preflight.md", "submission.draft.json"}:
            continue
        role = classify(p)
        item = {"path": p.relative_to(root).as_posix(), "role": role}
        if role == "figure":
            m = re.search(r"(\d+)", p.name)
            item["label"] = f"Fig {m.group(1)}" if m else ""
        files.append(item)

    ms = next((f for f in files if f["role"] == "manuscript"), None)
    fields = docx_fields(root / ms["path"]) if ms else {"title": "", "abstract": "", "keywords": []}

    draft = {
        "project": root.name,
        "journal": {"name": "", "publisher": "other", "portal": "", "url": "", "article_type": "", "review_model": "double-blind"},
        "metadata": {
            "title": fields["title"], "abstract": fields["abstract"], "keywords": fields["keywords"],
            "authors": [], "affiliations": [], "declarations": {}, "cover_letter": {},
        },
        "files": files,
    }
    out.write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")
    roles = {}
    for f in files:
        roles[f["role"]] = roles.get(f["role"], 0) + 1
    print(f"已生成 {out}")
    print("角色统计: " + ", ".join(f"{k}={v}" for k, v in sorted(roles.items())))
    print("下一步: 补全 journal 与 metadata.authors/affiliations，然后跑 preflight.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
