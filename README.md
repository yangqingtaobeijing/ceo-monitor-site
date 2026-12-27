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
│   ├── updates.json        结构化数据（companies + updates）
│   └── updates.js          同内容 JS 包装，供 file:// 与静态预览直接加载
└── scripts/
    └── add_updates.py      每日新增追加工具（校验、去重、同步 JSON/JS）
```

## 每日追加一条/多条更新

```bash
cd ceo-monitor-site
# 1) 准备 new_items.json（列表或 {"items":[...]}），字段：
#    companyId, date(YYYY-MM-DD 或 YYYY-MM), sourceType, title, summary,
#    ceo(可选), url(可选), linkLabel(可选), verifiedAt(可选)
# 2) 先干跑校验
python3 scripts/add_updates.py --items new_items.json --dry-run
# 3) 正式写入（自动标记 kind=daily，并同步 updates.json 与 updates.js）
python3 scripts/add_updates.py --items new_items.json
```

- `sourceType` 必须为：`财报电话会 / 股东信`、`博客 / 社媒 / 播客`、`演讲 / 发布会`、`监管 / 重大公告`、`媒体报道 / 传闻` 之一。
- `companyId` 可用 `python3 scripts/add_updates.py --list-companies` 查看。
- 以 `(companyId, date, 规范化标题)` 与 `url` 去重；重复条目会被跳过并在结果中列出。
- 仅手工修改了 `updates.json` 时，运行 `python3 scripts/add_updates.py --rebuild-js` 重新生成 `updates.js`。

## 本地预览

```bash
python3 -m http.server 8000 --directory ceo-monitor-site
# 打开 http://127.0.0.1:8000/
```

支持深链：`index.html#/company/nvidia` 直接打开某家公司。
