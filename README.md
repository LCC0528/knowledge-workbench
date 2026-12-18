# 个人工作台

简洁的个人日常工具合集，通过 GitHub Pages 部署访问，包含三个核心模块：

- 💰 **记账工作台**（`accounting-workbench/index.html`）：日常收支记录、分类统计、GitHub 云同步
- 📝 **英语学习工作台**（`english-workbench/index.html`）：艾宾浩斯遗忘曲线背单词、每日复习池、DeepSeek AI 自动补全
- 📡 **AI 最新资讯**（`ai-news/index.html`）：GitHub Actions 每日自动抓取 AI 热点并翻译为中文，同时支持页面内实时抓取与一键触发更新
- 🎡 **决定大转盘**（`wheel-workbench/index.html`）：吃什么/喝什么/周末干嘛等内置场景，支持自定义转盘、权重调节与本轮排除

## 目录结构

```
工作台/
├── index.html                  # 入口跳转至 web/index.html
├── web/index.html              # 工作台主页
├── accounting-workbench/       # 记账工作台
├── english-workbench/          # 英语学习工作台
├── ai-news/                    # AI 最新资讯前端页
├── wheel-workbench/            # 决定大转盘工具
├── cloud-workbench/            # AI 新闻抓取脚本与历史日报数据
├── data/                       # 前端数据文件（english-words.json、ai-news.json / ai-news.js）
└── .github/workflows/          # GitHub Actions 每日自动抓取任务（fetch-ai.yml）
```

## AI 资讯自动更新说明

1. GitHub Actions（`.github/workflows/fetch-ai.yml`）每天 UTC 00:00（北京时间 08:00）自动执行抓取，也可在 GitHub Actions 页面或 `ai-news` 页面内手动触发。
2. 如需启用 AI 自动筛选与中文翻译，请在 GitHub 仓库 `Settings -> Secrets and variables -> Actions` 中配置有效的 `DEEPSEEK_API_KEY`（并确保余额充足）。
3. 即使不配置云端 Key，也可在 `ai-news` 页面中直接使用浏览器保存的 DeepSeek Key 进行一键中文翻译，或直接实时拉取当日热点。
