#!/usr/bin/env python3
r"""投稿前格式闸门：拿"期刊事实卡"去核对你的投稿包。

prep.py 的 check 查的是"包对不对齐全"；这个脚本查的是"包对不对这本刊"。两者不重叠，
都要过。它比对六件事：

  1. 研究设计 -> 文章类型（系统评价/Meta 分析默认不是 Original Article）
  2. 摘要形态（structured / unstructured）与词数
  3. 正文词数、参考文献条数、图+表**合计**数
  4. 声明小节名（CRediT 还是 Author Contributions，各社叫法不同）
  5. 关键词个数、标题字符数
  6. 事实卡自身是否带证据（URL + 抓取日期 + 官网原文），没带的直接 BLOCK

事实卡放在 profiles/factcards/<slug>.json，格式见 _template.json。
没有事实卡就不要投——凭记忆填类型，是投稿被退回最常见的原因。

退出码：0 = PASS（允许 warn），1 = 有 blocker，2 = 参数或文件错误。

用法：
    python scripts/check_journal_fit.py --journal pediatric-pulmonology \
        --package D:\paper\pkg

    # 也可以分别指定（--manuscript 支持 .docx 或 .md）
    python scripts/check_journal_fit.py --journal pediatric-pulmonology \
        --submission D:\paper\pkg\submission.json \
        --manuscript D:\paper\pkg\manuscript.docx --json D:\paper\pkg\journal_fit.json
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
CARDS = HERE.parent / "profiles" / "factcards"

BLOCK, WARN, INFO = "BLOCK", "WARN", "INFO"

STRUCTURED_LABEL = re.compile(
    r"^\s*\*\*\s*(background|objective|aim|introduction|methods|materials and methods|"
    r"results|findings|conclusions?|discussion)\s*[.:]\s*\*\*",
    re.I,
)


def words(text: str) -> int:
    """按期刊校对的习惯数词：空白分隔、且含字母数字的才算一个词。"""
    return len([t for t in re.split(r"\s+", text.strip()) if re.search(r"[A-Za-z0-9]", t)])


def read(path: Path) -> str:
    return io.open(path, encoding="utf-8", errors="replace").read()


def docx_to_pseudo_md(path: Path) -> str:
    """把 docx 变成脚本能读的类 Markdown，保留标题层级与关键词行。"""
    try:
        from docx import Document
    except ImportError:
        raise SystemExit(
            "读 .docx 需要 python-docx：python -m pip install python-docx\n"
            "或者用 --manuscript 指向生成 docx 的 .md 源文件。"
        )

    out: list[str] = []
    doc = Document(str(path))
    for para in doc.paragraphs:
        text = (para.text or "").strip()
        if not text:
            continue
        style = (para.style.name or "").lower() if para.style is not None else ""
        if style.startswith("heading"):
            level = "".join(ch for ch in style if ch.isdigit()) or "1"
            out.append("#" * min(int(level), 6) + " " + text)
        elif re.match(r"^(keywords|key words)\s*[:：]", text, re.I):
            out.append(re.sub(r"^(keywords|key words)\s*[:：]", "**Keywords:** ", text, flags=re.I))
        else:
            runs = [r for r in para.runs if r.text.strip()]
            lead = ""
            for r in runs:
                if r.bold:
                    lead += r.text
                else:
                    break
            lead = lead.strip()
            rest = text[len(lead):].strip() if lead and text.startswith(lead) else ""
            if lead and rest:
                out.append(f"**{lead}** {rest}")
            elif lead and not rest and len(text) < 120:
                out.append(f"**{text}**")
            else:
                out.append(text)

    for table in doc.tables:
        out.append("")
        for row in table.rows:
            cells = [c.text.strip().replace("|", "/") for c in row.cells]
            out.append("| " + " | ".join(cells) + " |")
        out.append("")
    return "\n".join(out)


def load_manuscript(path: Path) -> tuple[str, str]:
    if path.suffix.lower() == ".docx":
        return docx_to_pseudo_md(path), "docx"
    return read(path), path.suffix.lstrip(".").lower() or "md"


def section(md: str, start: str, *stops: str) -> str:
    m = re.search(rf"^{re.escape(start)}\s*$", md, re.M)
    if not m:
        return ""
    rest = md[m.end():]
    cut = len(rest)
    for s in stops:
        m2 = re.search(rf"^{re.escape(s)}\s*$", rest, re.M)
        if m2:
            cut = min(cut, m2.start())
    return rest[:cut].strip()


def normalise(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", s.lower()).strip()


def detect_design(title: str, abstract: str, override: str | None) -> str:
    if override:
        return override.strip().lower()
    blob = f"{title} {abstract}".lower()
    if "systematic review" in blob or "meta-analysis" in blob or "meta analysis" in blob:
        return "systematic review"
    if "randomized controlled trial" in blob or "randomised controlled trial" in blob:
        return "randomized controlled trial"
    if "case report" in blob:
        return "case report"
    if "diagnostic accuracy" in blob:
        return "diagnostic accuracy"
    return "cohort"


def main() -> int:
    ap = argparse.ArgumentParser(description="按期刊事实卡核对投稿包")
    ap.add_argument("--journal", help="事实卡 slug，例如 pediatric-pulmonology")
    ap.add_argument("--profile", help="直接指定事实卡 json 路径")
    ap.add_argument("--package", help="投稿包目录（自动找 submission.json 与主文件）")
    ap.add_argument("--submission", help="submission.json 路径")
    ap.add_argument("--manuscript", help="正文 .docx 或 .md")
    ap.add_argument("--design", help="覆盖自动识别的设计（cohort / systematic review / ...）")
    ap.add_argument("--json", dest="json_out", help="把结果写到 json")
    args = ap.parse_args()

    if args.package:
        pkg = Path(args.package)
        args.submission = args.submission or str(pkg / "submission.json")
        if not args.manuscript:
            for name in ("manuscript.docx", "manuscript.md"):
                if (pkg / name).exists():
                    args.manuscript = str(pkg / name)
                    break

    if not args.submission or not args.manuscript:
        ap.error("给 --package，或同时给 --submission 与 --manuscript")

    if args.profile:
        card_path = Path(args.profile)
    elif args.journal:
        card_path = CARDS / f"{args.journal}.json"
    else:
        ap.error("给 --journal 或 --profile")
    if not card_path.exists():
        print(f"[{BLOCK}] 找不到事实卡：{card_path}")
        print("先按 docs/pre-submission-gate.md 的 Gate 0 建卡，再回来跑这个脚本。")
        return 2

    card = json.loads(read(card_path))
    submission = json.loads(read(Path(args.submission)))
    md, kind = load_manuscript(Path(args.manuscript))

    journal = card.get("journal", card_path.stem)
    findings: list[tuple[str, str, str]] = []

    def add(level: str, code: str, msg: str) -> None:
        findings.append((level, code, msg))

    # ---------------------------------------------------------------- 证据链
    if not card.get("evidence"):
        add(BLOCK, "card.no_evidence", "事实卡没有官网原文（evidence），无法证明规则来自刊物本身")
    if not card.get("url") or not card.get("captured"):
        add(BLOCK, "card.no_provenance", "事实卡缺 url 或 captured 日期")
    add(INFO, "card.journal", f"{journal}（{card.get('captured', '?')} 抓取）")

    # ------------------------------------------------------- 设计 -> 文章类型
    title_line = next((ln for ln in md.splitlines() if ln.startswith("# ")), "")
    abstract = section(md, "## Abstract", "## Introduction", "**Keywords")
    design = detect_design(title_line, abstract, args.design)
    mapping = {k.lower(): v for k, v in (card.get("design_to_article_type") or {}).items()}
    expected = mapping.get(design)
    chosen = (submission.get("journal", {}).get("article_type") or "").strip()
    types = card.get("article_types") or {}

    if expected and chosen and normalise(chosen) != normalise(expected):
        add(BLOCK, "type.design_mismatch",
            f"研究设计 = {design}，按事实卡必须投 “{expected}”，但 submission.json 写的是 "
            f"“{chosen}”。系统评价/Meta 分析常被归到 Review，不能默认 Original Article。")
    elif expected:
        add(INFO, "type.ok", f"设计 {design} -> 文章类型 “{chosen}”")
    if expected is None and design not in mapping:
        add(WARN, "type.unmapped",
            f"事实卡没有 “{design}” 的映射，需人工确认该刊把这类设计归到哪个类型")

    spec: dict = {}
    if chosen:
        spec = types.get(chosen) or next(
            (v for k, v in types.items() if normalise(k) == normalise(chosen)), {}
        )
    if chosen and not spec:
        add(BLOCK, "type.unknown", f"文章类型 “{chosen}” 不在事实卡的文章类型列表中")
    if chosen and not spec.get("abstract"):
        add(WARN, "type.abstract_unknown", f"事实卡没有 “{chosen}” 的摘要规则，需在官网核实后再填")

    # ------------------------------------------------------------------ 摘要
    abs_spec = spec.get("abstract") or {}
    style = (abs_spec.get("style") or "").lower()
    body_of_abstract = re.split(r"\*\*Keywords:?\*\*", abstract)[0]
    is_structured = len([ln for ln in body_of_abstract.splitlines()
                         if STRUCTURED_LABEL.match(ln)]) >= 2

    if style and style != "unknown":
        if style == "unstructured" and is_structured:
            add(BLOCK, "abstract.structured_but_unstructured_required",
                "事实卡要求非结构式摘要（不分 Background/Methods/Results 小节），稿件是结构式")
        if style == "structured" and not is_structured:
            add(BLOCK, "abstract.unstructured_but_structured_required",
                "事实卡要求结构式摘要，稿件里没有 Background/Methods/Results 小节")
        if (style == "unstructured" and not is_structured) or (style == "structured" and is_structured):
            add(INFO, "abstract.style_ok", f"摘要形态符合要求（{style}）")

    abs_max = abs_spec.get("max_words")
    abs_words = words(body_of_abstract)
    if abs_max and abs_words > abs_max:
        add(BLOCK, "abstract.too_long", f"摘要 {abs_words} 词 > 上限 {abs_max} 词")
    elif abs_max:
        add(INFO, "abstract.length_ok", f"摘要 {abs_words}/{abs_max} 词")

    # ------------------------------------------------------------------ 正文
    body = section(md, "## Introduction", "## Declarations", "## References",
                   "## Figure legends", "## Tables")
    body_words = words(re.sub(r"^\|.*\|$", "", body, flags=re.M))
    text_max = spec.get("text_max_words")
    if text_max and body_words > text_max:
        add(BLOCK, "body.too_long", f"正文 {body_words} 词 > 上限 {text_max} 词")
    elif text_max:
        margin = text_max - body_words
        add(WARN if margin < 100 else INFO, "body.length",
            f"正文 {body_words}/{text_max} 词（余量 {margin}）")

    # -------------------------------------------------------------- 参考文献
    refs_block = section(md, "## References", "## Figure legends", "## Tables")
    n_refs = len(re.findall(r"^\s*\d+\.\s+\S", refs_block, re.M))
    refs_max = spec.get("refs_max")
    if refs_max and n_refs > refs_max:
        add(BLOCK, "refs.too_many", f"参考文献 {n_refs} 条 > 上限 {refs_max} 条")
    elif refs_max:
        add(INFO, "refs.ok", f"参考文献 {n_refs}/{refs_max} 条")
    elif n_refs:
        add(WARN, "refs.unknown_max", f"事实卡没写该类型的文献上限（现 {n_refs} 条），需官网核实")

    # ---------------------------------------------------------- 图表合计
    files = submission.get("files") or []
    n_fig = len([f for f in files if f.get("role") == "figure"])
    n_tab = len([f for f in files if f.get("role") == "table"])
    display_max = spec.get("display_items_max")
    if display_max and (n_fig + n_tab) > display_max:
        add(BLOCK, "display.too_many",
            f"图 {n_fig} + 表 {n_tab} = {n_fig + n_tab} 项 > 上限 {display_max}（上限按合计算，多出的转补充材料）")
    elif display_max:
        add(INFO, "display.ok", f"图 {n_fig} + 表 {n_tab} = {n_fig + n_tab}/{display_max} 项")

    # -------------------------------------------------------------- 声明小节
    required = card.get("required_declarations") or []
    present, absent = [], []
    for d in required:
        pattern = (rf"^(?:#+\s*|\*\*\s*)?\s*{re.escape(d)}\s*(?:\*\*)?\s*[.:]?")
        (present if re.search(pattern, md, re.M | re.I) else absent).append(d)
    if absent:
        add(BLOCK, "declarations.missing", "缺少声明小节：" + "、".join(absent))
    elif required:
        add(INFO, "declarations.ok", f"声明 {len(required)} 节齐备（{'、'.join(present)}）")

    # ---------------------------------------------------------------- 关键词
    kw_spec = card.get("keywords") or {}
    kw_match = re.search(r"\*\*Keywords:?\*\*\s*(.+)", md)
    if kw_match:
        kws = [k for k in re.split(r"[;,]", kw_match.group(1)) if k.strip()]
        lo, hi = kw_spec.get("min"), kw_spec.get("max")
        if lo and len(kws) < lo:
            add(BLOCK, "keywords.too_few", f"关键词 {len(kws)} 个 < 下限 {lo}")
        elif hi and len(kws) > hi:
            add(BLOCK, "keywords.too_many", f"关键词 {len(kws)} 个 > 上限 {hi}")
        else:
            add(INFO, "keywords.ok", f"关键词 {len(kws)} 个")
    else:
        add(WARN, "keywords.missing", "稿件里没找到 Keywords 行")

    # ------------------------------------------------------------------ 标题
    title_chars = len(title_line.lstrip("# ").strip())
    tmax = card.get("title_chars_max")
    if tmax and title_chars > tmax:
        add(BLOCK, "title.too_long", f"标题 {title_chars} 字符 > 上限 {tmax}")
    elif tmax:
        add(INFO, "title.ok", f"标题 {title_chars}/{tmax} 字符")

    # ------------------------------------------------------------ 事实卡缺口
    for item in card.get("unknowns") or []:
        add(WARN, "card.unknown", f"事实卡未覆盖：{item}")

    # ------------------------------------------------------------------ 输出
    print(f"\n=== 期刊适配：{journal} ===")
    print(f"事实卡 : {card_path}")
    print(f"投稿包 : {args.submission}")
    print(f"稿件   : {args.manuscript}（{kind}）")
    print(f"设计   : {design}  ->  文章类型 {chosen or '(未填)'}\n")
    order = {BLOCK: 0, WARN: 1, INFO: 2}
    for level, code, msg in sorted(findings, key=lambda f: order[f[0]]):
        print(f"[{level:5}] {code:44} {msg}")

    n_block = sum(1 for f in findings if f[0] == BLOCK)
    n_warn = sum(1 for f in findings if f[0] == WARN)
    verdict = "FAIL" if n_block else "PASS"
    print(f"\nVERDICT: {verdict}  (blockers={n_block}, warnings={n_warn})")
    if n_block:
        print("先按上面的 BLOCK 改，改完再重跑本脚本；VERDICT: PASS 之后才去开门户。")

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"journal": journal, "verdict": verdict,
                        "findings": [{"level": a, "code": b, "message": c} for a, b, c in findings]},
                       ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
    return 0 if not n_block else 1


if __name__ == "__main__":
    raise SystemExit(main())
