# 🤖 AI Code Review Bot — 自动代码审查机器人

> GitHub PR 提交 → DeepSeek 自动审查 → 在 PR 下发布审查评论

<p align="center">
  <img src="https://img.shields.io/badge/AI-DeepSeek%20API-blue" />
  <img src="https://img.shields.io/badge/stack-FastAPI%20%2B%20GitHub%20API-green" />
  <img src="https://img.shields.io/badge/type-AI%20Agent-orange" />
</p>

## ✨ 功能

- **Webhook 自动审查**：PR 提交/更新时自动触发，无需人工干预
- **手动审查**：粘贴 PR URL，即时获取审查报告并发布到 PR
- **6 维度代码分析**：
  - 🐛 Bug / 逻辑错误
  - 🔒 安全漏洞（SQL注入、XSS、硬编码密钥）
  - ⚡ 性能问题（N+1查询、内存泄漏）
  - 💡 代码质量（命名、重复、异常处理）
  - 📐 最佳实践
  - ✅ 整体评价
- **自动发布评论**：审查结果直接作为 GitHub Issue Comment 发布到 PR 下
- **审查报告格式化**：带 Emoji 前缀、文件引用、修复建议

## 🛠 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI (Python) |
| AI 引擎 | DeepSeek API (deepseek-chat) |
| GitHub 集成 | GitHub REST API v3 |
| Webhook | GitHub Webhook + HMAC 签名验证 |
| HTTP 客户端 | httpx (async) |

## 🚀 快速开始

```bash
git clone https://github.com/awei321/code-review-bot.git
cd code-review-bot
pip install -r requirements.txt
```

### 配置

```bash
cp .env.example .env
```

编辑 `.env`：

```ini
DEEPSEEK_API_KEY=sk-your-key        # https://platform.deepseek.com/api_keys
GITHUB_TOKEN=ghp_your_token         # https://github.com/settings/tokens (需要 repo 权限)
```

### 启动

```bash
python main.py
```

打开 http://127.0.0.1:8000

## 📖 使用方式

### 方式一：手动模式（无需配置 Webhook）

1. 打开 http://127.0.0.1:8000
2. 粘贴 GitHub PR 链接（如 `https://github.com/owner/repo/pull/1`）
3. 点击「开始审查」
4. 审查结果自动发布到该 PR 的评论区

### 方式二：Webhook 自动模式

1. 将服务部署到公网（ngrok / VPS / Railway）
2. 在 GitHub 仓库 Settings → Webhooks → Add webhook
3. Payload URL: `https://your-domain/webhook`
4. Content type: `application/json`
5. Events: 勾选 "Pull requests"
6. 此后该仓库每次 PR 提交，Bot 自动审查

## 🤖 Agent 架构

```
┌─────────────────────────────────────────────┐
│  GitHub PR Event (Webhook / Manual)         │
│         ↓                                    │
│  Fetch PR Diff (GitHub API)                 │
│         ↓                                    │
│  DeepSeek Analysis (Prompt: 6-dimension)    │
│         ↓                                    │
│  Format Review Comment (Markdown)           │
│         ↓                                    │
│  Post to PR (GitHub Issue Comment API)      │
└─────────────────────────────────────────────┘
```

## 📁 项目结构

```
code-review-bot/
├── main.py              # FastAPI 服务 + Webhook 处理
├── reviewer.py          # DeepSeek 审查引擎 + Prompt 设计
├── github_client.py     # GitHub REST API 客户端
├── templates/
│   └── index.html       # Web UI
├── requirements.txt
└── README.md
```

## 📄 License

MIT
