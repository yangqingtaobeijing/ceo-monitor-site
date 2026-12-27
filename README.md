# CEO 公开信息监测站

静态网站：追踪 22 家美国互联网、AI 基础设施与半导体企业 CEO 的公开言论、财报电话会、致股东信、主题演讲与重大公告。每日新增由定时任务追加到 `data/updates.json`，站点自动展示；历史信息可按公司、来源类型与关键词筛选浏览。

- **GitHub 仓库**：https://github.com/yangqingtaobeijing/ceo-monitor-site
- **在线访问（GitHub Pages）**：https://yangqingtaobeijing.github.io/ceo-monitor-site/
- **WorkBuddy 分享链接**：https://wbapp-egsmz4bj3d1cx5bq1xsylw.app.workbuddy.cc/?sharecode=PKUV4ESD3Y

> 每日追加数据后，执行 `git add -A && git commit -m "data: daily update YYYY-MM-DD" && git push`，GitHub Pages 会自动重新构建并展示新内容（通常 1–2 分钟生效）。

## 目录结构

```
ceo-monitor-site/
├── index.html              页面入口（静态，无外部依赖）
├── assets/
│   ├── styles.css          样式
│   └── app.js              筛选、时间线渲染、hash 路由（#/company/<id>）
├── data/
│   ├── updates.json        结构化数据（meta + companies + updates，共 773 条：历史归档 692 / 基线 81）
│   └── updates.js          同内容 JS 包装，供 file:// 与静态预览直接加载
└── scripts/
    ├── add_updates.py      条目追加工具（校验、去重、同步 JSON/JS；支持 daily / history）
    └── history/            历史归档（2019–2025）生成脚本与数据源
        ├── earnings_themes.py   17 家上市公司 2019–2025 季度财报节拍（年度主线 + 单季重点）
        ├── events.py            2019–2025 非财报节点（发布会、监管、融资、高管变动等 247 条）
        └── build_history.py     展开为 history 条目（对齐财季月份、历史 CEO、去重）
```

## 数据分层与时间覆盖

| 类型（kind） | 时间范围 | 条数 | 说明 |
| --- | --- | --- | --- |
| `history` 历史归档 | 2019-01 ~ 2025-12 | 692 | 季度财报电话会 445 条 + 非财报节点 247 条；月度粒度 `YYYY-MM`，精确到日的节点用 `YYYY-MM-DD` |
| `baseline` 基线档案 | 2024 ~ 2026-12-27 | 81 | 2026 年公开资料整理的重点条目 |
| `daily` 每日新增 | 每日 09:00 定时追加 | 0 | 由定时任务调用 `add_updates.py` 写入 |

- 2019-01 至 2025-12 共 84 个月，全部公司合计每月至少 1 条记录；17 家上市公司每个财季 1 条财报电话会记录（按实际披露月归档，Snowflake 自 2020-12、CoreWeave 自 2025-05 起）。
- OpenAI、Anthropic、Databricks、Crusoe、xAI 为非上市公司，按融资、产品发布、监管与高管节点归档。
- `ceo` 字段记录该条目发生时的在任 CEO（如 Intel 2019 年 Bob Swan → 2021 年 Pat Gelsinger → 2025 年陈立武；Snowflake 2019 Frank Slootman → 2024 Sridhar Ramaswamy；Oracle 2019 起 Safra Catz → 2025-09 双 CEO）。
- 历史数据来源：公司 IR / 新闻室、SEC 文件（8-K / 10-Q / S-1）、财报电话会实录、官方博客与社媒，以及主流财经媒体交叉核对；`verifiedAt` 统一为 `2026-12-27`。非单季重点的季度条目按年度主线归档，单季明细以公司 IR 存档为准。

### 重新生成 / 补充历史归档

```bash
python3 scripts/history/build_history.py --out /tmp/history_items.json   # 展开为 history 条目（已存在条目自动跳过，幂等）
python3 scripts/add_updates.py --items /tmp/history_items.json --dry-run
python3 scripts/add_updates.py --items /tmp/history_items.json
```

需要扩充时，直接编辑 `scripts/history/earnings_themes.py`（`THEMES` 年度主线、`OVERRIDES` 单季重点）或 `scripts/history/events.py`（新增事件元组）后重跑上述命令。

## 每日追加一条/多条更新

```bash
cd ceo-monitor-site
# 1) 准备 new_items.json（列表或 {"items":[...]}），字段：
#    companyId, date(YYYY-MM-DD 或 YYYY-MM), sourceType, title, summary,
#    ceo(可选), url(可选), linkLabel(可选), verifiedAt(可选),
#    kind(可选：daily 默认 / history 历史归档)
# 2) 先干跑校验
python3 scripts/add_updates.py --items new_items.json --dry-run
# 3) 正式写入（自动标记 kind=daily，并同步 updates.json 与 updates.js）
python3 scripts/add_updates.py --items new_items.json
```

- `sourceType` 必须为：`财报电话会 / 股东信`、`博客 / 社媒 / 播客`、`演讲 / 发布会`、`监管 / 重大公告`、`媒体报道 / 传闻` 之一。
- `companyId` 可用 `python3 scripts/add_updates.py --list-companies` 查看。
- 以 `(companyId, date, 规范化标题)` 去重；`url` 去重仅对 `daily` 生效（历史归档可共用公司 IR / 新闻室入口链接）。重复条目会被跳过并在结果中列出。
- 仅手工修改了 `updates.json` 时，运行 `python3 scripts/add_updates.py --rebuild-js` 重新生成 `updates.js`。

## 本地预览

```bash
python3 -m http.server 8000 --directory ceo-monitor-site
# 打开 http://127.0.0.1:8000/
```

支持深链：`index.html#/company/nvidia` 直接打开某家公司。
