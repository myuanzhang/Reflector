# Reflector - 优质文章策展系统

一个帮助策展人发现、翻译和策展海外优质英文文章的工作流系统。

## 🌟 核心特性

- **🔍 智能提取**：
  - 自动识别网页正文，去除广告干扰
  - **动态网页支持**：内置 Jina Reader 智能回退，完美处理 React/Vue 等动态单页应用
  - **图片自动下载**：自动抓取文章图片至本地，并更新 Markdown 链接
- **🌐 Reflection 深度翻译**：
  - 模拟人类专家的"初译-反思-改进"三步翻译法
  - 自动长文分块处理，并带有防限流保护
- **✍️ 小红书策展**：
  - 自动生成高点击率标题（爆款 3 选 1）
  - 生成符合社区调性的策展正文和标签
- **📂 灵活输入与保存**：
  - **支持批量处理**：一键处理多个 URL，带任务汇总报告
  - **支持本地文件**：可直接翻译本地 `.md` 文件
  - **渐进式保存**：每一步完成后立即写入磁盘，防止数据丢失
  - **多模模型支持**：兼容 OpenAI, Gemini, Claude, DeepSeek, GLM 等

## 🚀 快速开始

### 安装

```bash
cd /path/to/Reflector
pip install -e .
```

### 配置

复制环境变量文件：

```bash
cp .env.example .env
```

配置 `LLM_PROVIDER` 和对应的 API Key。目前支持：
- **OpenAI** (GPT-4o)
- **Google / Gemini** (Gemini 1.5 Pro/Flash) - 需安装 `reflector[google]`，支持 `GOOGLE_BASE_URL` 代理
- **Anthropic** (Claude 3.5 Sonnet) - 需安装 `reflector[anthropic]`
- **DeepSeek** (深度求索)
- **Qwen** (通义千问)
- **GLM** (智谱清言)
- **MiMo** (小米)

## 📖 使用指南

### 1. 完整策展工作流（推荐）

一键完成提取、翻译、策展全流程。支持批量 URL。

```bash
# 单个文章
reflector workflow "https://example.com/great-article"

# 批量处理（自动模式）
reflector workflow "url1" "url2" "url3" --auto
```

### 2. 独立功能命令

**提取文章 (Extract)**
提取正文并下载图片：
```bash
reflector extract "https://example.com/article"
```

**深度翻译 (Translate)**
支持 URL 或直接文本：
```bash
# 翻译网页
reflector translate "https://example.com/article"

# 翻译本地文件
reflector translate "./my_article.md"

# 翻译一段话
reflector translate "Mystic Chords of Memory: Learning From the American Story"
```

**生成策展 (Curate)**
基于已提取的内容生成文案：
```bash
reflector curate "https://example.com/article"
```

**翻译并策展 (Translate-Curate)**
深度翻译后询问是否一键生成策展（支持 URL 或本地文件）：
```bash
reflector translate-curate "https://example.com/great-article"
# 或
reflector translate-curate "./my_article.md"
```

## 📂 存储结构

所有内容默认保存在 `~/Documents/02-Project/Reflector/articles`（可选在 .env 中自定义）：

```text
articles/
└── 2026-01-16-article-slug/
    ├── original.md      # 英文原文（含图片目录引用）
    ├── translation.md   # Reflection 模式精译
    ├── curation.md      # 策展文案与标题方案
    ├── xiaohongshu.txt  # 包含标签的发布格式
    └── images/          # 自动下载的文章插图
        ├── image1.jpg
        └── ...
```

## License

MIT
