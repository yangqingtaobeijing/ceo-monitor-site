# -*- coding: utf-8 -*-
"""把 earnings_themes.py 与 events.py 展开为可导入的 history 条目列表（2019–2025 历史归档）。

用法：
  python3 scripts/history/build_history.py --out /tmp/history_items.json
  python3 scripts/add_updates.py --items /tmp/history_items.json --dry-run
  python3 scripts/add_updates.py --items /tmp/history_items.json
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SITE = BASE.parent.parent
VERIFIED = "2026-12-27"


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


earn = load_mod("earnings_themes", BASE / "earnings_themes.py")
ev = load_mod("events", BASE / "events.py")
T0, T1, T2, T3, T4 = earn.T0, earn.T1, earn.T2, earn.T3, earn.T4

# (month, fiscal_year_delta, fiscal_quarter) —— 按各公司实际财报月份归档
PATTERN = {
    "apple":     [(1, 0, 1), (4, 0, 2), (7, 0, 3), (10, 0, 4)],
    "microsoft": [(1, 0, 2), (4, 0, 3), (7, 0, 4), (10, 1, 1)],
    "alphabet":  [(2, -1, 4), (4, 0, 1), (7, 0, 2), (10, 0, 3)],
    "amazon":    [(2, -1, 4), (4, 0, 1), (7, 0, 2), (10, 0, 3)],
    "meta":      [(2, -1, 4), (4, 0, 1), (7, 0, 2), (10, 0, 3)],
    "nvidia":    [(2, 0, 4), (5, 1, 1), (8, 1, 2), (11, 1, 3)],
    "tesla":     [(1, -1, 4), (4, 0, 1), (7, 0, 2), (10, 0, 3)],
    "amd":       [(2, -1, 4), (5, 0, 1), (8, 0, 2), (11, 0, 3)],
    "tsmc":      [(1, -1, 4), (4, 0, 1), (7, 0, 2), (10, 0, 3)],
    "asml":      [(1, -1, 4), (4, 0, 1), (7, 0, 2), (10, 0, 3)],
    "micron":    [(12, 1, 1), (3, 0, 2), (6, 0, 3), (9, 0, 4)],
    "intel":     [(1, -1, 4), (4, 0, 1), (7, 0, 2), (10, 0, 3)],
    "broadcom":  [(3, 0, 1), (6, 0, 2), (9, 0, 3), (12, 0, 4)],
    "qualcomm":  [(2, 0, 1), (5, 0, 2), (8, 0, 3), (11, 0, 4)],
    "oracle":    [(3, 0, 3), (6, 0, 4), (9, 1, 1), (12, 1, 2)],
    "snowflake": [(3, 0, 4), (5, 1, 1), (8, 1, 2), (11, 1, 3)],
    "coreweave": [(2, -1, 4), (5, 0, 1), (8, 0, 2), (11, 0, 3)],
}

# 2 月披露 Q4 的「12 月财年」公司：主题年份取上一年
FEB_PREV = {"meta", "amazon", "alphabet", "apple"}

# 历史 CEO（按起始日期，取 ≤ 条目日期的最近一条）
CEO_HIST = {
    "apple": [("2011-08", "Tim Cook")],
    "microsoft": [("2014-02", "Satya Nadella")],
    "alphabet": [("2015-10", "Sundar Pichai")],
    "amazon": [("2000-01", "Jeff Bezos"), ("2021-07-05", "Andy Jassy")],
    "meta": [("2004-01", "Mark Zuckerberg")],
    "nvidia": [("1993-04", "Jensen Huang 黄仁勋")],
    "tesla": [("2008-10", "Elon Musk")],
    "openai": [("2015-12", "Sam Altman")],
    "anthropic": [("2021-02", "Dario Amodei")],
    "coreweave": [("2017-09", "Michael Intrator")],
    "databricks": [("2013-09", "Ali Ghodsi")],
    "snowflake": [("2014-06", "Bob Muglia"), ("2019-04", "Frank Slootman"), ("2024-02-28", "Sridhar Ramaswamy")],
    "crusoe": [("2018-08", "Chase Lochmiller")],
    "oracle": [("2014-09", "Mark Hurd & Safra Catz"), ("2019-10-18", "Safra Catz"), ("2025-09-22", "Clay Magouyrk & Mike Sicilia")],
    "xai": [("2023-07", "Elon Musk")],
    "tsmc": [("2013-11", "魏哲家 C.C. Wei")],
    "amd": [("2014-10", "苏姿丰 Lisa Su")],
    "asml": [("2013-07", "Peter Wennink"), ("2024-04-24", "Christophe Fouquet")],
    "micron": [("2017-05", "Sanjay Mehrotra")],
    "intel": [("2019-01", "Bob Swan"), ("2021-02-15", "Pat Gelsinger"),
              ("2024-12-01", "David Zinsner & Michelle Johnston Holthaus（临时联席 CEO）"),
              ("2025-03-18", "陈立武 Lip-Bu Tan")],
    "broadcom": [("2006-03", "陈福阳 Hock E. Tan")],
    "qualcomm": [("2014-03", "Steve Mollenkopf"), ("2021-06-30", "Cristiano Amon")],
}


def ceo_at(cid, date):
    d = date + "-01" if len(date) == 7 else date
    cur = None
    for start, name in CEO_HIST[cid]:
        if start <= d:
            cur = name
    if cur is None:
        cur = CEO_HIST[cid][0][1]
    return cur


def norm(s):
    return re.sub(r"\s+", "", str(s or "")).lower()


def quarters_for(cid, year):
    return [{"month": m, "fy": year + dy, "q": q} for (m, dy, q) in PATTERN[cid]]


def apply_override(cid, year, ym, qs):
    """把 override 的月份对齐到对应财季（如 apple FY24 Q1 由 01 月改为 02 月披露）。"""
    m = int(ym[5:7])
    cand = [x for x in qs if x["month"] == m]
    if cand:
        return cand[0]["month"], cand[0]["fy"], cand[0]["q"]
    # 与相邻月份匹配（±1 月）
    for delta in (-1, 1):
        mm = ((m - 1 + delta) % 12) + 1
        cand = [x for x in qs if x["month"] == mm]
        if cand:
            x = cand[0]
            x["month"] = m
            return m, x["fy"], x["q"]
    raise ValueError(f"无法对齐 override: {cid} {ym}")


def short(theme, limit=30):
    s = theme.split("；")[0]
    if len(s) <= limit:
        return s
    cut = s[:limit]
    if "、" in cut:
        cut = cut[:cut.rfind("、")]
    return cut


def build():
    data = json.loads((SITE / "data" / "updates.json").read_text(encoding="utf-8"))
    existing_keys = {(u["companyId"], u["date"], norm(u["title"])) for u in data["updates"]}
    existing_earn = {(u["companyId"], u["date"][:7]) for u in data["updates"] if u["sourceType"] == T0}
    existing_urls = {u["url"].rstrip("/") for u in data["updates"] if u.get("url")}

    themes = {c: dict(v) for c, v in earn.THEMES.items()}
    themes.setdefault("nvidia", {})[2019] = "游戏业务受加密货币退潮拖累、渠道库存高企；Turing 新卡上市与数据中心增速放缓"
    hub = earn.HUB
    items, notes = [], []

    # ---------- 1) 季度财报节拍 ----------
    for cid, years in themes.items():
        if cid not in PATTERN:
            continue
        for year in sorted(years):
            if year < 2019 or year > 2025:
                continue
            qs = quarters_for(cid, year)
            ovs = {}
            for (oc, ym), text in earn.OVERRIDES.items():
                if oc == cid and ym.startswith(f"{year}-"):
                    m, fy, q = apply_override(cid, year, ym, qs)
                    ovs[(fy, q)] = (m, ym, text)
            for q in qs:
                fy, qq, m = q["fy"], q["q"], q["month"]
                ym = f"{year}-{m:02d}"
                if cid == "coreweave" and ym < "2025-05":
                    continue  # 2025-03 上市，Q1 起才有公开财报会
                if (cid, ym) in existing_earn:
                    notes.append(f"skip existing earnings: {cid} {ym}")
                    continue
                fylabel = f"FY{fy % 100:02d} Q{qq}"
                if (fy, qq) in ovs:
                    m2, ym2, text = ovs[(fy, qq)]
                    if ym2 != ym:
                        ym = ym2
                        if (cid, ym) in existing_earn:
                            notes.append(f"skip existing earnings(override): {cid} {ym}")
                            continue
                    if "：" in text:
                        fyl, rest = text.split("：", 1)
                        key = rest.split("；")[0].rstrip("。")
                        title = f"{fyl} 财报电话会：{key}"
                        summary = text
                    else:
                        title = f"{fylabel} 财报电话会"
                        summary = text
                    tag = "override"
                else:
                    want = year - 1 if (m == 1 or (m == 2 and cid in FEB_PREV)) else year
                    if want in years:
                        theme = years[want]
                        title = f"{fylabel} 财报电话会：{short(theme)}"
                        summary = f"{fylabel} 财报电话会（{want} 年度主线归档）：{theme}。单季明细以公司 IR 存档为准。"
                    else:
                        # 跨年边界季度（上一年度主线未收录）：用中性归档表述，避免错配年度主题
                        title = f"{fylabel} 财报电话会：业绩回顾与下季指引"
                        summary = f"{fylabel} 财报电话会（{year}-{m:02d} 归档）：管理层回顾上一季度业绩、给出下季指引并回应投资者提问；单季明细以公司 IR 存档为准。"
                    tag = "theme"
                items.append({
                    "companyId": cid, "ceo": ceo_at(cid, ym), "date": ym, "sourceType": T0,
                    "title": title, "summary": summary, "url": hub[cid][0], "linkLabel": hub[cid][1],
                    "verifiedAt": VERIFIED, "kind": "history", "_tag": tag,
                })

    # Snowflake 上市后首份财报（2020-12，FY21 Q3）
    items.append({
        "companyId": "snowflake", "ceo": "Frank Slootman", "date": "2020-12", "sourceType": T0,
        "title": "FY21 Q3 财报电话会：上市后首份财报，产品收入同比翻倍以上",
        "summary": "FY21 Q3 财报电话会：上市后首份财报，产品收入同比翻倍以上增长；消费式收入模式、净收入留存率与高估值受市场关注。",
        "url": hub["snowflake"][0], "linkLabel": hub["snowflake"][1], "verifiedAt": VERIFIED,
        "kind": "history", "_tag": "manual",
    })

    # ---------- 2) 非财报类节点 ----------
    for cid, date, stype, title, summary, url, label in ev.EVENTS:
        items.append({
            "companyId": cid, "ceo": ceo_at(cid, date), "date": date, "sourceType": stype,
            "title": title, "summary": summary, "url": url, "linkLabel": label,
            "verifiedAt": VERIFIED, "kind": "history", "_tag": "event",
        })

    # ---------- 3) 去重 ----------
    out, seen = [], set()
    for it in items:
        k = (it["companyId"], it["date"], norm(it["title"]))
        if k in existing_keys or k in seen:
            notes.append(f"dup skipped: {it['companyId']} {it['date']} {it['title'][:24]}")
            continue
        seen.add(k)
        out.append(it)
    out.sort(key=lambda x: (x["companyId"], x["date"], x["title"]))
    return out, notes


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/history_items.json", help="输出 JSON 路径")
    args = ap.parse_args()
    items, notes = build()
    Path(args.out).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print("out", args.out)
    print("total", len(items))
    print("by tag", Counter(i["_tag"] for i in items))
    print("by type", Counter(i["sourceType"] for i in items))
    print("by year", sorted(Counter(i["date"][:4] for i in items).items()))
    print("by company", sorted(Counter(i["companyId"] for i in items).items()))
    print("notes", len(notes))
    for n in notes[:20]:
        print("  ", n)
    # 每年每公司条目数抽样
    for cid in ["apple", "nvidia", "meta", "coreweave", "openai", "intel"]:
        rows = [i for i in items if i["companyId"] == cid]
        if rows:
            print(cid, len(rows), rows[0]["date"], rows[-1]["date"], "|", rows[0]["title"], "|", rows[0]["ceo"])
