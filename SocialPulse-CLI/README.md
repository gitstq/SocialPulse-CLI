<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-✓-success.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Cross_Platform-🖥️-informational.svg" alt="Cross Platform">
  <img src="https://img.shields.io/badge/Sources-4_🟢-blueviolet.svg" alt="4 Sources">
</p>

<h1 align="center">📡 SocialPulse-CLI</h1>

<p align="center">
  <strong>Lightweight Terminal Social Signal Aggregation & Intelligent Insight Engine</strong><br>
  轻量级终端社交信号聚合与智能洞察引擎
</p>

<p align="center">
  <a href="#-简体中文">简体中文</a> •
  <a href="#-繁體中文">繁體中文</a> •
  <a href="#-english">English</a>
</p>

---

## 🎉 项目介绍 | Project Introduction

### 简体中文

**SocialPulse-CLI** 是一款轻量级终端社交信号聚合与智能洞察引擎，专为开发者和研究人员打造。它能够从 **Reddit、Hacker News、GitHub Trending、Product Hunt** 四大主流平台实时采集热门内容，通过智能聚类、多维评分和趋势检测，帮你快速洞察技术圈最热门的话题和趋势。

**💡 灵感来源**：受 AI 驱动的社交信号聚合工具启发，我们独立自研了这款零依赖、纯终端的轻量级替代方案，专注于开发者信息情报的高效聚合。

**✨ 自研差异化亮点**：
- 🚫 **零外部依赖** — 仅使用 Python 标准库，无需 pip install 任何第三方包
- 🧠 **智能跨源聚类** — 自动将不同平台的相同话题合并，避免信息碎片化
- 📊 **多维热度评分** — 综合互动量、时效衰减、源权重、参与度比率计算综合热度
- 🗄️ **SQLite 本地缓存** — 增量抓取 + 去重，避免重复请求，支持历史数据回溯
- 📋 **多格式报告导出** — Markdown / JSON / HTML（暗色主题）/ CSV 四种格式
- 🔍 **关键词追踪** — 持久化订阅关键词，追踪热度变化趋势
- 🖥️ **终端 TUI 仪表盘** — 彩色终端可视化展示，响应式布局

---

### 繁體中文

**SocialPulse-CLI** 是一款輕量級終端社交信號聚合與智能洞察引擎，專為開發者和研究人員打造。它能夠從 **Reddit、Hacker News、GitHub Trending、Product Hunt** 四大主流平台即時採集熱門內容，透過智能聚類、多維評分和趨勢檢測，幫你快速洞察技術圈最熱門的話題和趨勢。

**💡 靈感來源**：受 AI 驅動的社交信號聚合工具啟發，我們獨立自研了這款零依賴、純終端的輕量級替代方案，專注於開發者情報資訊的高效聚合。

**✨ 自研差異化亮點**：
- 🚫 **零外部依賴** — 僅使用 Python 標準庫，無需 pip install 任何第三方套件
- 🧠 **智能跨源聚類** — 自動將不同平台的相同話題合併，避免資訊碎片化
- 📊 **多維熱度評分** — 綜合互動量、時效衰減、源權重、參與度比率計算綜合熱度
- 🗄️ **SQLite 本地快取** — 增量抓取 + 去重，避免重複請求，支援歷史資料回溯
- 📋 **多格式報告匯出** — Markdown / JSON / HTML（暗色主題）/ CSV 四種格式
- 🔍 **關鍵字追蹤** — 持久化訂閱關鍵字，追蹤熱度變化趨勢
- 🖥️ **終端 TUI 儀表盤** — 彩色終端視覺化展示，響應式佈局

---

### English

**SocialPulse-CLI** is a lightweight terminal social signal aggregation and intelligent insight engine built for developers and researchers. It aggregates trending content from **Reddit, Hacker News, GitHub Trending, and Product Hunt**, then uses intelligent clustering, multi-dimensional scoring, and trend detection to help you quickly discover the hottest topics in the tech world.

**💡 Inspiration**: Inspired by AI-driven social signal aggregation tools, we independently developed this zero-dependency, terminal-native lightweight alternative focused on efficient developer intelligence gathering.

**✨ Key Differentiators**:
- 🚫 **Zero External Dependencies** — Uses only Python standard library, no third-party packages needed
- 🧠 **Smart Cross-Source Clustering** — Automatically merges related topics across platforms to eliminate information fragmentation
- 📊 **Multi-Dimensional Scoring** — Composite scores based on engagement, time decay, source weight, and participation ratio
- 🗄️ **SQLite Local Cache** — Incremental fetching with deduplication, historical data lookback supported
- 📋 **Multi-Format Reports** — Export to Markdown / JSON / HTML (dark theme) / CSV
- 🔍 **Keyword Tracking** — Persistent keyword subscriptions with trend monitoring
- 🖥️ **Terminal TUI Dashboard** — Colorized terminal visualization with responsive layout

---

## ✨ 核心特性 | Core Features

| 特性 | 描述 |
|------|------|
| 🔍 **多源数据采集** | Reddit (5个子版块)、Hacker News Top 30、GitHub Trending、Product Hunt |
| 🧠 **智能聚类引擎** | 基于 Jaccard 相似度的跨源话题聚类，自动合并相关内容 |
| 📊 **多维评分系统** | 互动量 + 时效衰减（24h半衰期）+ 源权重 + 参与度比率 → 0-100综合分 |
| 📈 **趋势检测** | 对比历史数据，识别热度快速上升的话题 |
| 🗄️ **SQLite 持久化** | 本地数据库存储，支持增量抓取、去重、历史回溯 |
| 📋 **多格式报告** | Markdown、JSON、暗色主题 HTML、CSV 四种导出格式 |
| 🔑 **关键词追踪** | 添加/移除追踪关键词，监控话题热度变化 |
| 🖥️ **TUI 仪表盘** | ANSI 彩色终端展示，自适应终端宽度 |
| ⚙️ **灵活配置** | JSON 配置文件，可自定义数据源、评分阈值、缓存策略等 |
| 🚫 **零依赖** | 纯 Python 标准库实现，pip install 即可使用 |

---

## 🚀 快速开始 | Quick Start

### 环境要求 | Requirements

- **Python 3.8+** （无需任何第三方依赖）
- **网络访问** （需要访问 Reddit/HN/GitHub/PH 的 API）

### 安装 | Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/SocialPulse-CLI.git
cd SocialPulse-CLI

# Install (editable mode)
pip install -e .

# Or install directly
pip install .
```

### 初始化 | Initialize

```bash
socialpulse init
```

### 基本使用 | Basic Usage

```bash
# 查看今日跨平台趋势话题
socialpulse trending

# 搜索特定关键词
socialpulse search "python"

# 仅从指定数据源获取
socialpulse trending --sources hackernews,github

# 生成 HTML 报告
socialpulse report --format html --output report.html

# 生成 JSON 报告
socialpulse report --format json --output report.json

# 追踪关键词
socialpulse track "artificial intelligence"
socialpulse track "rust"

# 查看追踪的关键词
socialpulse history

# 取消追踪
socialpulse untrack "rust"

# 查看配置
socialpulse config

# 修改配置
socialpulse config --set hn_limit=50
```

---

## 📖 详细使用指南 | Detailed Guide

### 子命令一览 | All Commands

| 命令 | 描述 | 示例 |
|------|------|------|
| `socialpulse init` | 初始化数据库和配置 | `socialpulse init` |
| `socialpulse trending` | 获取今日趋势话题 | `socialpulse trending -s reddit,hackernews` |
| `socialpulse search [query]` | 搜索特定关键词 | `socialpulse search "AI"` |
| `socialpulse track <keyword>` | 添加关键词追踪 | `socialpulse track "LLM"` |
| `socialpulse untrack <keyword>` | 移除关键词追踪 | `socialpulse untrack "LLM"` |
| `socialpulse report` | 生成报告 | `socialpulse report -f html -o report.html` |
| `socialpulse history` | 查看历史数据 | `socialpulse history --days 7` |
| `socialpulse config` | 管理配置 | `socialpulse config --set cache_hours=12` |

### 全局参数 | Global Flags

| 参数 | 描述 |
|------|------|
| `--verbose, -v` | 启用详细输出，显示抓取/解析/聚类过程 |
| `--quiet, -q` | 静默模式，仅输出关键信息 |
| `--sources, -s` | 指定数据源（逗号分隔）：reddit,hackernews,github,producthunt |

### 数据源说明 | Data Sources

| 数据源 | 说明 | API |
|--------|------|-----|
| 🔴 **Reddit** | 5个技术子版块的热门帖子 | Reddit JSON API |
| 🟠 **Hacker News** | Top 30 热门故事 | HN Firebase API |
| 🟢 **GitHub** | 今日 Trending 仓库 | GitHub Trending 页面 |
| 🔵 **Product Hunt** | 最新发布的产品 | Product Hunt 页面 |

### 配置项 | Configuration

默认配置存储在 `~/.socialpulse/config.json`：

```json
{
  "subreddits": ["programming", "technology", "python", "machinelearning", "webdev"],
  "hn_limit": 30,
  "gh_trending": true,
  "ph_enabled": true,
  "score_threshold": 5,
  "cluster_threshold": 0.3,
  "cache_hours": 6,
  "output_format": "md",
  "history_days": 7,
  "request_timeout": 15
}
```

### 数据存储 | Data Storage

所有数据存储在 `~/.socialpulse/data.db`（SQLite 数据库），包含以下表：
- `items` — 采集的内容条目（去重哈希、评分、元数据）
- `clusters` — 聚类结果（代表标题、综合评分、关键词）
- `keywords` — 关键词统计（出现频次、最后出现时间）
- `tracked_keywords` — 用户追踪的关键词列表

---

## 💡 设计思路与迭代规划 | Design & Roadmap

### 设计理念 | Design Philosophy

1. **零依赖原则** — 拒绝引入任何第三方依赖，确保在任何 Python 环境下都能开箱即用
2. **终端优先** — 所有功能都在终端完成，无需打开浏览器，适合开发者的日常工作流
3. **增量处理** — 通过 SQLite 缓存和哈希去重，避免重复抓取，节省网络资源
4. **智能聚合** — 跨源聚类让用户看到完整的话题图景，而非碎片化的信息

### 技术选型原因 | Tech Choices

| 选择 | 原因 |
|------|------|
| Python 标准库 | 零依赖、跨平台、生态成熟 |
| SQLite | 内置支持、无需安装、适合本地缓存场景 |
| urllib | 标准库 HTTP 客户端，满足 API 抓取需求 |
| html.parser | 标准库 HTML 解析器，轻量可靠 |
| argparse | 标准库 CLI 框架，功能完善 |

### 后续迭代计划 | Roadmap

- [ ] 🔌 **更多数据源** — Twitter/X、Dev.to、Lobsters、Indie Hackers
- [ ] 🤖 **AI 摘要** — 集成本地 LLM 生成话题摘要（可选）
- [ ] 📊 **趋势图表** — 终端 ASCII 趋势折线图
- [ ] 🔔 **通知推送** — 关键词热度突破阈值时通知
- [ ] 🌐 **Web UI** — 可选的 Web 仪表盘界面
- [ ] 🔄 **定时任务** — 内置 cron 定时采集模式
- [ ] 📱 **API 服务** — REST API 模式，支持远程查询

---

## 📦 安装与部署 | Installation & Deployment

### 从源码安装 | Install from Source

```bash
git clone https://github.com/gitstq/SocialPulse-CLI.git
cd SocialPulse-CLI
pip install -e .
```

### 直接运行 | Run Directly

```bash
git clone https://github.com/gitstq/SocialPulse-CLI.git
cd SocialPulse-CLI
python -m socialpulse.cli init
python -m socialpulse.cli trending
```

### 卸载 | Uninstall

```bash
pip uninstall socialpulse-cli
rm -rf ~/.socialpulse  # 可选：删除数据目录
```

### 兼容环境 | Compatibility

| 环境 | 支持情况 |
|------|---------|
| Python 3.8+ | ✅ 完全支持 |
| Python 3.7 | ❌ 不支持（使用了 walrus operator） |
| Windows | ✅ 支持 |
| macOS | ✅ 支持 |
| Linux | ✅ 支持 |
| WSL | ✅ 支持 |

---

## 🤝 贡献指南 | Contributing

我们欢迎所有形式的贡献！请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

### 快速开始

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

### 提交规范 | Commit Convention

遵循 Angular 提交规范：
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

---

## 📄 开源协议 | License

本项目基于 [MIT License](LICENSE) 开源。

```
MIT License

Copyright (c) 2026 SocialPulse Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:
...
```

---

<p align="center">
  <strong>Built with ❤️ by SocialPulse Contributors</strong><br>
  <sub>Zero Dependencies • Terminal First • Cross Platform</sub>
</p>
