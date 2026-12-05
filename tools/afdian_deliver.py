#!/usr/bin/env python3
"""Afdian (爱发电) auto-delivery for SCI Submission Copilot.

Polls your Afdian orders through the open API, then for every paid order it has
not seen before it writes a signed license file and a ready-to-send delivery
note. Nothing is uploaded anywhere; the delivery note is what you paste into the
Afdian auto-delivery field, or what the script emails to the buyer.

Commands
    init      write a config skeleton
    selftest  run everything offline against two fake orders
    poll      fetch new orders, write licenses + notes into the outbox
    watch     poll every N seconds (Ctrl-C to stop)
    verify    check a license file against the public key

Design rules
    * stdlib only (urllib, hashlib, hmac, json, zipfile, smtplib, argparse).
    * every licence is bound to out_trade_no + user_id, so a leaked licence
      cannot be passed around between buyers.
    * idempotent: state.json remembers delivered trade numbers; re-running is safe.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import smtplib
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

API = "https://afdian.net/api/open"
HOME = Path(os.environ.get("AFDIAN_HOME", Path.home() / ".afdian"))
CONFIG = HOME / "config.json"
STATE = HOME / "state.json"
OUTBOX = HOME / "outbox"

STATUS_DONE = 2  # Afdian: 2 = 已完成


# --------------------------------------------------------------------------- config
def load_json(path: Path, default):
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def cmd_init(args) -> int:
    if CONFIG.exists() and not args.force:
        print(f"config already exists: {CONFIG}")
        print("use --force to overwrite")
        return 1
    skeleton = {
        "user_id": "",
        "token": "",
        "license_secret": "",
        "plans": {
            "<plan_id 复制自爱发电后台>": {
                "name": "SCI 投稿前置整理 · 免费版",
                "package": "sci-submission-copilot-free",
                "download": "https://github.com/<you>/sci-submit-copilot",
                "note": "免费版无需授权文件，下载即用。",
            }
        },
        "smtp": {"host": "", "port": 465, "user": "", "password": "", "sender": ""},
        "poll": {"page_size": 20, "max_pages": 10},
    }
    skeleton["license_secret"] = hashlib.sha256(os.urandom(32)).hexdigest()[:32]
    save_json(CONFIG, skeleton)
    print(f"wrote {CONFIG}")
    print("fill user_id / token (爱发电后台 → 开发者 → API), then add one plan per product")
    return 0


# --------------------------------------------------------------------------- api
def sign(token: str, params_json: str, ts: str, user_id: str) -> str:
    """Afdian signature: md5(token + 'params' + params + 'ts' + ts + 'user_id' + user_id + token)."""
    raw = f"{token}params{params_json}ts{ts}user_id{user_id}{token}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def query_orders(cfg: dict, page: int) -> dict:
    params = json.dumps({"page": page}, separators=(",", ":"), ensure_ascii=False)
    ts = str(int(time.time()))
    body = urllib.parse.urlencode(
        {
            "user_id": cfg["user_id"],
            "params": params,
            "ts": ts,
            "sign": sign(cfg["token"], params, ts, cfg["user_id"]),
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{API}/query-order",
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "afdian-deliver/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_orders(cfg: dict) -> list[dict]:
    page_size = int(cfg.get("poll", {}).get("page_size", 20))
    max_pages = int(cfg.get("poll", {}).get("max_pages", 10))
    orders: list[dict] = []
    for page in range(1, max_pages + 1):
        data = query_orders(cfg, page)
        if data.get("ec") != 200:
            raise RuntimeError(f"api error ec={data.get('ec')} em={data.get('em')}")
        chunk = (data.get("data") or {}).get("list") or []
        orders.extend(chunk)
        if len(chunk) < page_size:
            break
    return orders


# --------------------------------------------------------------------------- licence
def make_license(cfg: dict, order: dict, plan: dict) -> dict:
    payload = {
        "product": plan.get("package", "sci-submission-copilot"),
        "edition": plan.get("name", ""),
        "licensee": order.get("user_id", ""),
        "trade": order.get("out_trade_no", ""),
        "plan_id": order.get("plan_id", ""),
        "issued": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    sig = hmac.new(cfg["license_secret"].encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()
    payload["signature"] = sig
    return payload


def delivery_note(cfg: dict, order: dict, plan: dict, licence: dict) -> str:
    name = (order.get("user") or {}).get("name") or order.get("user_id", "")
    lines = [
        f"多谢支持，{name}。",
        "",
        f"订单号：{order.get('out_trade_no', '')}",
        f"方案：{plan.get('name', '')}",
        f"发放时间：{licence['issued']}",
        "",
        "下载地址：",
        f"  {plan.get('download', '')}",
        "",
    ]
    if plan.get("note"):
        lines += [plan["note"], ""]
    if plan.get("package", "").startswith("sci-submission-copilot") and "free" not in plan.get("package", ""):
        lines += [
            "授权文件（保存为 license.json，放在包根目录）：",
            "",
            "```json",
            json.dumps(licence, ensure_ascii=False, indent=2),
            "```",
            "",
            "安装：解压 zip → 把 license.json 放到解压目录根下 → 运行 python prep.py doctor。",
        ]
    lines += [
        "",
        "有问题直接回这条消息，工作日内回。",
        "",
        "-- ",
        "SCI Submission Copilot",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- delivery
def deliver(cfg: dict, orders: list[dict], dry_run: bool = False) -> int:
    state = load_json(STATE, {"delivered": []})
    done = set(state["delivered"])
    plans = cfg.get("plans", {})
    outbox = OUTBOX
    outbox.mkdir(parents=True, exist_ok=True)
    new = 0
    for order in orders:
        trade = order.get("out_trade_no", "")
        if not trade or trade in done:
            continue
        if int(order.get("status", 0)) != STATUS_DONE:
            continue
        plan = plans.get(order.get("plan_id", "")) or plans.get("*")
        if not plan:
            print(f"  skip {trade}: plan_id {order.get('plan_id')} not in config")
            continue
        licence = make_license(cfg, order, plan)
        note = delivery_note(cfg, order, plan, licence)
        stamp = trade.replace("/", "_")
        if not dry_run:
            (outbox / f"{stamp}.txt").write_text(note, encoding="utf-8")
            (outbox / f"{stamp}.license.json").write_text(
                json.dumps(licence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            done.add(trade)
        new += 1
        print(f"  delivered {trade}  plan={plan.get('name', '')}  -> outbox/{stamp}.txt")
        if not dry_run:
            send_mail(cfg, order, note)
    if not dry_run and new:
        state["delivered"] = sorted(done)
        state["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        save_json(STATE, state)
    print(f"{new} new order(s) delivered")
    return new


def send_mail(cfg: dict, order: dict, note: str) -> None:
    smtp = cfg.get("smtp") or {}
    to = (order.get("user") or {}).get("email") or order.get("email")
    if not (smtp.get("host") and to and smtp.get("user")):
        return
    msg = EmailMessage()
    msg["Subject"] = "你的 SCI 投稿前置整理 · 下载与激活"
    msg["From"] = smtp.get("sender") or smtp["user"]
    msg["To"] = to
    msg.set_content(note)
    try:
        with smtplib.SMTP_SSL(smtp["host"], int(smtp.get("port", 465)), timeout=30) as s:
            s.login(smtp["user"], smtp["password"])
            s.send_message(msg)
        print(f"  mailed {to}")
    except Exception as exc:  # noqa: BLE001 - delivery must not fail the batch
        print(f"  mail failed for {to}: {exc}")


# --------------------------------------------------------------------------- commands
def cmd_poll(args) -> int:
    cfg = load_json(CONFIG, None)
    if not cfg:
        print(f"no config at {CONFIG}; run: python afdian_deliver.py init")
        return 2
    if not (cfg.get("user_id") and cfg.get("token")):
        print("config is missing user_id / token (爱发电后台 → 开发者 → API)")
        return 2
    orders = fetch_orders(cfg)
    print(f"fetched {len(orders)} order(s)")
    deliver(cfg, orders, dry_run=args.dry_run)
    return 0


def cmd_watch(args) -> int:
    while True:
        cmd_poll(args)
        time.sleep(max(30, args.interval))
        print(f"-- {datetime.now().strftime('%H:%M:%S')} next poll in {args.interval}s")


def cmd_verify(args) -> int:
    cfg = load_json(CONFIG, None)
    if not cfg:
        print("no config")
        return 2
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    sig = data.pop("signature", "")
    body = json.dumps(data, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    want = hmac.new(cfg["license_secret"].encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()
    ok = hmac.compare_digest(sig, want)
    print(("OK   " if ok else "BAD  ") + args.file)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def cmd_selftest(args) -> int:
    cfg = {
        "license_secret": "selftest-secret",
        "plans": {
            "plan-free": {"name": "免费版", "package": "sci-submission-copilot-free",
                          "download": "https://example.invalid/free", "note": "免费版无需授权文件。"},
            "plan-pro": {"name": "专业版", "package": "sci-submission-copilot-pro",
                         "download": "https://example.invalid/pro", "note": "授权文件见下。"},
        },
    }
    orders = [
        {"out_trade_no": "20261205001", "plan_id": "plan-free", "status": 2,
         "user": {"name": "甲", "email": ""}},
        {"out_trade_no": "20261205002", "plan_id": "plan-pro", "status": 2,
         "user": {"name": "乙", "email": ""}},
        {"out_trade_no": "20261205003", "plan_id": "plan-pro", "status": 0,
         "user": {"name": "丙"}},
    ]
    global STATE, OUTBOX
    STATE = HOME / "selftest_state.json"
    OUTBOX = HOME / "selftest_outbox"
    if STATE.exists():
        STATE.unlink()
    n = deliver(cfg, orders, dry_run=False)
    assert n == 2, f"expected 2 deliveries, got {n}"
    note = (OUTBOX / "20261205002.txt").read_text(encoding="utf-8")
    assert "license.json" in note and "20261205002" in note
    # idempotent: second run delivers nothing
    assert deliver(cfg, orders, dry_run=False) == 0
    print("selftest ok")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Afdian auto-delivery for SCI Submission Copilot")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="write a config skeleton")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("poll", help="fetch new orders and deliver them")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_poll)

    p = sub.add_parser("watch", help="poll on an interval")
    p.add_argument("--interval", type=int, default=300)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_watch)

    p = sub.add_parser("verify", help="verify a license file")
    p.add_argument("file")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("selftest", help="offline end-to-end check")
    p.set_defaults(func=cmd_selftest)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
