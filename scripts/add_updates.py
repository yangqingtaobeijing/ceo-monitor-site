#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""向 CEO 监测站追加「每日新增」记录，并同步 data/updates.json 与 data/updates.js。

用法：
  python3 scripts/add_updates.py --list-companies
  python3 scripts/add_updates.py --items new_items.json
  python3 scripts/add_updates.py --stdin  < new_items.json
  python3 scripts/add_updates.py --rebuild-js

new_items.json 可以是列表，或 {"items": [...]}。每条字段：
  companyId(必填) / date(必填, YYYY-MM-DD 或 YYYY-MM) / sourceType(必填) /
  title(必填) / summary(必填) / ceo(可选，默认公司现任 CEO) /
  url(可选) / linkLabel(可选) / verifiedAt(可选，默认今天) /
  kind(可选，"daily"（默认，每日新增）或 "history"（历史归档）)
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
JSON_PATH = DATA_DIR / "updates.json"
JS_PATH = DATA_DIR / "updates.js"


def load():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def save(data):
    data["meta"]["totalUpdates"] = len(data["updates"])
    text = json.dumps(data, ensure_ascii=False, indent=2)
    JSON_PATH.write_text(text, encoding="utf-8")
    JS_PATH.write_text("window.CEO_MONITOR_DATA = " + text + ";\n", encoding="utf-8")


def norm(s):
    return re.sub(r"\s+", "", str(s or "")).lower()


def make_id(company_id, date, title, existing):
    base = f"{company_id}-{date}-" + hashlib.md5(norm(title).encode("utf-8")).hexdigest()[:6]
    cand, n = base, 2
    while cand in existing:
        cand = f"{base}-{n}"
        n += 1
    return cand


def add_items(raw_items, dry_run=False):
    data = load()
    companies = {c["id"]: c for c in data["companies"]}
    types = data["meta"]["sourceTypes"]
    existing_ids = {u["id"] for u in data["updates"]}
    existing_keys = {(u["companyId"], u["date"], norm(u["title"])) for u in data["updates"]}
    existing_urls = {u["url"].rstrip("/") for u in data["updates"] if u.get("url")}

    added, skipped, errors = [], [], []
    today = dt.date.today().isoformat()
    for i, it in enumerate(raw_items):
        tag = f"item[{i}]"
        if not isinstance(it, dict):
            errors.append(f"{tag}: 不是对象")
            continue
        cid = str(it.get("companyId", "")).strip()
        date = str(it.get("date", "")).strip()
        stype = str(it.get("sourceType", "")).strip()
        title = str(it.get("title", "")).strip()
        summary = str(it.get("summary", "")).strip()
        if cid not in companies:
            errors.append(f"{tag}: 未知 companyId={cid!r}")
            continue
        if not re.match(r"^\d{4}-\d{2}(-\d{2})?$", date):
            errors.append(f"{tag}: date 格式应为 YYYY-MM-DD 或 YYYY-MM，得到 {date!r}")
            continue
        if stype not in types:
            errors.append(f"{tag}: sourceType 必须为 {types} 之一，得到 {stype!r}")
            continue
        if not title or not summary:
            errors.append(f"{tag}: title 与 summary 不能为空")
            continue
        kind = str(it.get("kind", "daily")).strip() or "daily"
        if kind not in ("daily", "history"):
            errors.append(f"{tag}: kind 只能为 daily 或 history，得到 {kind!r}")
            continue
        key = (cid, date, norm(title))
        url = str(it.get("url", "")).strip()
        if key in existing_keys:
            skipped.append({"reason": "duplicate", "companyId": cid, "date": date, "title": title})
            continue
        # 历史归档允许共用公司 IR / 新闻室入口链接，仅对每日新增做 URL 去重
        if kind == "daily" and url and url.rstrip("/") in existing_urls:
            skipped.append({"reason": "duplicate_url", "companyId": cid, "date": date, "title": title})
            continue
        new_id = make_id(cid, date, title, existing_ids)
        existing_ids.add(new_id)
        existing_keys.add(key)
        if url:
            existing_urls.add(url.rstrip("/"))
        item = {
            "companyId": cid,
            "ceo": str(it.get("ceo", "")).strip() or companies[cid]["ceo"],
            "date": date,
            "sourceType": stype,
            "title": title,
            "summary": summary,
            "url": url,
            "linkLabel": str(it.get("linkLabel", "")).strip() or ("原文链接" if url else ""),
            "verifiedAt": str(it.get("verifiedAt", "")).strip() or today,
            "kind": kind,
            "id": new_id,
        }
        added.append(item)

    if added and not dry_run:
        data["updates"].extend(added)
        data["meta"]["updatedAt"] = today
        daily_dates = [a["date"] for a in added if a["kind"] == "daily"]
        if daily_dates:
            data["meta"]["lastDailyUpdate"] = max(daily_dates)
        save(data)

    result = {
        "ok": len(errors) == 0,
        "dryRun": dry_run,
        "added": len(added),
        "skipped": len(skipped),
        "errors": errors,
        "items": [{"id": a["id"], "companyId": a["companyId"], "date": a["date"], "title": a["title"]} for a in added],
        "skippedDetail": skipped,
        "totalUpdates": len(data["updates"]) + (0 if dry_run else 0),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", help="新增条目 JSON 文件路径")
    ap.add_argument("--stdin", action="store_true", help="从标准输入读取 JSON")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list-companies", action="store_true")
    ap.add_argument("--rebuild-js", action="store_true")
    args = ap.parse_args()

    if args.list_companies:
        data = load()
        for c in data["companies"]:
            print(f"{c['id']}\t{c['name']}\t{c['ceo']}")
        return 0
    if args.rebuild_js:
        data = load()
        text = json.dumps(data, ensure_ascii=False, indent=2)
        JS_PATH.write_text("window.CEO_MONITOR_DATA = " + text + ";\n", encoding="utf-8")
        print("REBUILT", JS_PATH)
        return 0
    if args.stdin:
        payload = json.load(sys.stdin)
    elif args.items:
        payload = json.loads(Path(args.items).read_text(encoding="utf-8"))
    else:
        ap.error("需要 --items、--stdin、--list-companies 或 --rebuild-js 之一")
        return 2
    raw = payload.get("items", payload) if isinstance(payload, dict) else payload
    if not isinstance(raw, list):
        print(json.dumps({"ok": False, "errors": ["输入应为条目列表或 {\"items\": [...]}"]}, ensure_ascii=False))
        return 1
    return add_items(raw, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
