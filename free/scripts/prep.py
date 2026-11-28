#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""免费版 CLI：整理（prepare）、预检（check）、环境自检（doctor）。

    python scripts/prep.py doctor
    python scripts/prep.py prepare --source <材料目录> --out <投稿包> --profile mdpi
    python scripts/prep.py check   --package <投稿包> [--strict]

只调用本目录下的 prepare.py / preflight.py，全程不联网。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def run(cmd: list[str], what: str) -> int:
    print(f"\n$ {subprocess.list2cmdline(cmd)}")
    rc = subprocess.run(cmd).returncode
    if rc != 0:
        print(f"[{what}] 退出码 {rc}")
    return rc


def py() -> str:
    return sys.executable


def do_doctor() -> int:
    print("== SCI 投稿前置整理 · 环境自检 ==\n")
    ok = True

    def line(level: str, msg: str) -> None:
        print(f"[{level:4}] {msg}")

    v = sys.version_info
    if v >= (3, 10):
        line("OK", f"python {v.major}.{v.minor}.{v.micro}")
    else:
        ok = False
        line("FAIL", f"python {v.major}.{v.minor}，需要 3.10+")

    try:
        import PIL  # noqa: F401
        from PIL import Image
        line("OK", f"Pillow {PIL.__version__}（图 dpi 校验可用）")
    except Exception:
        line("WARN", "没有 Pillow，图 dpi/尺寸检查会跳过（python -m pip install --user pillow）")

    try:
        import docx
        line("OK", f"python-docx {getattr(docx, '__version__', '?')}（docx 元数据清理/匿名化可用）")
    except Exception:
        line("WARN", "没有 python-docx，docx 身份元数据清理与匿名化会跳过（python -m pip install --user python-docx）")

    profiles = sorted(p.stem for p in (ROOT / "profiles").glob("*.json")) if (ROOT / "profiles").is_dir() else []
    if profiles:
        line("OK", f"期刊预置 {len(profiles)} 个: {', '.join(profiles)}")
    else:
        ok = False
        line("FAIL", "profiles/ 为空，无法按目标刊比限额")

    schema = ROOT / "schema" / "submission.schema.json"
    try:
        json.loads(schema.read_text(encoding="utf-8"))
        line("OK", "schema/submission.schema.json 可解析")
    except Exception as e:
        ok = False
        line("FAIL", f"schema 读不了: {e}")

    demo = ROOT / "demo-package" / "submission.json"
    if demo.exists():
        line("OK", f"示例投稿包: {demo.parent}（复制一份改名就能试跑）")
    else:
        line("INFO", "没有示例投稿包，可自己造一个小文件夹试跑")

    line("INFO", "本版不联网、不碰浏览器、不接触任何投稿门户")

    print("\n可直接复制：")
    print(f'  python "{HERE / "prep.py"}" prepare --source "<材料目录>" --out "<投稿包>" --profile mdpi')
    print(f'  python "{HERE / "prep.py"}" check   --package "<投稿包>"')
    return 0 if ok else 3


def do_prepare(a) -> int:
    cmd = [py(), str(HERE / "prepare.py"),
           "--source", str(Path(a.source).resolve()),
           "--out", str(Path(a.out).resolve()),
           "--profile", a.profile]
    for flag, val in (
        ("journal-name", a.journal_name), ("article-type", a.article_type),
        ("review-model", a.review_model), ("authors", a.authors), ("project", a.project),
    ):
        if val:
            cmd += [f"--{flag}", val]
    if a.fig_dpi:
        cmd += ["--fig-dpi", str(a.fig_dpi)]
    for flag, on in (("no-convert", a.no_convert), ("force", a.force), ("skip-preflight", a.skip_preflight)):
        if on:
            cmd.append(f"--{flag}")
    return run(cmd, "prepare")


def do_check(a) -> int:
    cmd = [py(), str(HERE / "preflight.py"), "--package", str(Path(a.package).resolve())]
    if a.strict:
        cmd.append("--strict")
    return run(cmd, "preflight")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(prog="prep.py", description="SCI 投稿前置整理（免费版，纯本地）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor")

    p = sub.add_parser("prepare")
    p.add_argument("--source", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--profile", default="generic")
    p.add_argument("--journal-name", default="")
    p.add_argument("--article-type", default="")
    p.add_argument("--review-model", default="", choices=["", "double-blind", "single-blind", "open"])
    p.add_argument("--authors", default="")
    p.add_argument("--project", default="")
    p.add_argument("--fig-dpi", type=int, default=0)
    p.add_argument("--no-convert", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--skip-preflight", action="store_true")

    p = sub.add_parser("check")
    p.add_argument("--package", required=True)
    p.add_argument("--strict", action="store_true")

    a = ap.parse_args()
    if a.cmd == "doctor":
        return do_doctor()
    if a.cmd == "prepare":
        return do_prepare(a)
    return do_check(a)


if __name__ == "__main__":
    sys.exit(main())
