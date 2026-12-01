# YOMXXX AI 博客项目规范

## 项目概述

Astro 5 + TypeScript + Tailwind CSS 4 + MDX 技术博客，部署在 Cloudflare Pages。

## 文章规范

### 文件命名

- 格式：`{YYYY-MM-DD}-{slug}.mdx`
- 日期**必须**是实际发布当天的日期，禁止使用未来日期
- slug 使用英文小写 + 连字符

### Frontmatter 必填字段

```yaml
title: "标题"                    # 8-100 字符
description: "描述"              # 80-160 字符
column: "workshop"               # workshop | long-form | paper | tools | weekly
tags: ["tag1", "tag2"]           # 1-8 个标签，禁止包含 / 等特殊字符
pubDate: YYYY-MM-DD              # 实际发布日期
template: "classic"    # 可选，缺省 classic；可选值 classic|terminal|editorial|dossier|digest，与栏目正交，每日任务随机抽
featured: false                  # 慎用，精选文章才设为 true
tldr: "摘要"                     # 50-300 字符
author: "YOMXXX"                 # 固定值
faq:                             # 必须 5 条，中文
  - q: "问题"                    # 8-120 字符
    a: "回答"                    # 20-400 字符
```

### 栏目说明

| 栏目 | 说明 | 内容类型 |
|------|------|----------|
| `workshop` | 实战工坊 | LLM API、Agent、RAG、微调，代码优先 |
| `long-form` | 深度长文 | 架构剖析、系统设计、原理推导 |
| `paper` | 论文速读 | arXiv 精读、核心贡献、工程意义 |
| `tools` | 工具速评 | IDE、框架、AI 工具横评 |
| `weekly` | AI 周报 | 趋势速览、5 条要点 |

### 内容质量要求

- 每篇不少于 1500 字
- FAQ 必须 5 条，使用**中文**
- 代码示例必须可运行或有明确的伪代码标注
- 禁止出现占位符文本（如 `@yourhandle`、`example.com`）

### MDX 特殊字符转义

MDX 会将正文中的 `<` 解析为 HTML 标签起始。以下字符**必须转义**（代码块 ` ``` ` 内除外）：

| 字符 | 转义写法 | 场景 |
|------|---------|------|
| `<` | `&lt;` | 小于号、百分比（如 `<0.5%`、`<2%`）、HTML 标签前缀 |
| `>` | `&gt;` | 大于号（如 `>100 tokens`） |
| `{` | `\{` 或 `{'{'}` | 花括号（如 JSON 示例 `{key: value}`） |
| `}` | `\}` 或 `{'}'}` | 花括号 |

**反面案例**：`精度损失 <0.5%` → MDX 解析 `<0` 为非法标签名，构建报错
**正面案例**：`精度损失 &lt;0.5%` → 正确渲染为 `<0.5%`

**特别注意数学公式**：正文中含下标的变量（如 `m_{t-1}`、`Phi_{c+1}`）**必须**包在反引号 `` ` `` 内或代码块中，否则 MDX 会把 `{t-1}` 当 JSX 表达式解析，报 `t is not defined` 错误。

**反面案例**：`m_t = β·m_{t-1} + (1-β)·g_t`（裸写在正文里）→ 构建失败
**正面案例**：`` `m_t = β·m_{t-1} + (1-β)·g_t` ``（包在反引号里）→ 正常

FAQ 中的 `<` 不需要转义（YAML frontmatter 由 YAML 解析器处理，不经过 MDX）。

### MDX 组件使用规范

本项目 **没有** `Callout`、`Card`、`Tabs` 等第三方 MDX 组件。文章中**禁止**使用这些未定义的 JSX 组件。需要高亮/提示内容时，使用标准 Markdown：

- 提示块：`> **💡 提示内容**`（引用块 + 粗体 + emoji）
- 重要警告：`> **⚠️ 警告内容**`
- 禁止使用：`<Callout>`、`<Card>`、`<Tabs>` 等未导入的组件

### LaTeX 数学符号

项目未配置数学渲染（KaTeX/MathJax），**禁止**在正文中使用 `$...$` LaTeX 语法。需要表示数学变量时：

- 使用内联代码：`` `π_θ` ``、`` `x` ``、`` `e_i` ```
- 复杂公式放入代码块（```）中展示
- 或改用自然语言描述

## 选题流程（必须执行）

每次发文前**必须**按以下流程选题，禁止凭经验拍脑袋。

### Step 1: 从信息源搜索热点

按优先级依次搜索以下渠道（使用 `tvly search`），每个渠道至少看 5 条结果：

| 优先级 | 渠道 | 搜索方式 | 适合栏目 |
|--------|------|---------|---------|
| P0 | **arXiv cs.AI / cs.CL** | `tvly search "arXiv AI {今天日期} new papers"` | paper |
| P0 | **Hugging Face Daily Papers** | `tvly search "huggingface daily papers site:huggingface.co"` | paper |
| P1 | **Hacker News 首页** | `tvly search "hacker news AI top stories today"` | tools, workshop |
| P1 | **GitHub Trending** | `tvly search "github trending AI machine-learning today"` | tools, workshop |
| P2 | **Reddit r/MachineLearning** | `tvly search "reddit MachineLearning hot posts this week"` | paper, long-form |
| P2 | **Reddit r/LocalLLaMA** | `tvly search "reddit LocalLLaMA hot posts"` | workshop, tools |
| P3 | **Twitter/X AI KOL** | `tvly search "AI news twitter trending this week"` | weekly |
| P3 | **产品发布/公告** | `tvly search "AI product launch announcement {当月}"` | tools |

### Step 2: 筛选和去重

1. 从搜索结果中提取 10-15 个候选主题
2. 与已有文章对比（`ls src/content/posts/`），排除已覆盖的主题
3. 按以下标准打分：
   - **时效性**（3 天内的话题 > 1 周内 > 1 月内）
   - **开发者实用性**（能用的 > 能看的 > 只能聊的）
   - **深度空间**（能写 1500+ 字的 > 只能写 500 字的）

### Step 3: 确定当日 1 篇选题

按「每周发文计划」的星期门控确定当日栏目，从候选主题中选出 1 篇。优先选择：
- 有**完整代码示例**可写的主题（workshop）
- 有**明确论文来源**的主题（paper）
- 有**多方对比数据**的主题（tools）
- 有**架构级洞察**的主题（long-form）

## 每周发文计划（3 篇/周）

> **2026-10-21 起从「每日 5 篇」降频为「每周 3 篇」。** 机械日更是 Google「scaled content abuse」政策的典型打击对象，曾导致本站被 AdSense 以「低价值内容」拒绝 3+ 次。写作由 WorkBuddy 自动化在每周一/三/五 08:00 执行，其余日期跳过（星期门控见 `scripts/workbuddy-prompt.md` 与 `scripts/daily-write-prompt.md`）。

| 星期 | 栏目 | 主题选择策略 |
|------|------|-------------|
| 周一 | `workshop` | 从 GitHub Trending / HN 中选新框架或工具，写实战教程（必须含实际跑过的代码与真实输出） |
| 周三 | `paper` | 从 arXiv / HF Daily Papers 中选高引论文精读（必须含自己的工程判断） |
| 周五 | `long-form` / `tools` 轮换 | long-form 从 Reddit 讨论或行业趋势中选深度架构分析；tools 从产品发布或 HN 讨论中选工具横评（必须含实测数据） |

- `weekly` 栏目暂停新更，存量文章保留。
- 原创性红线：全站单篇选题不得与已有文章重复；各栏目第一手内容要求见 `scripts/daily-write-prompt.md`。

## 代码规范

### OG Image

- 格式：PNG（非 SVG），通过 satori + sharp 生成
- 尺寸：1200x630
- 引用路径：`/og/{slug}.png`

### SEO

- 文章页 `og:type` 必须为 `article`
- 必须包含 `twitter:title`、`twitter:description`、`twitter:image`
- Article Schema 必须包含 `publisher` 字段
- 不得声明不存在的 SearchAction 端点

### 存量文章 noindex（AdSense 整改机制）

2026-11 起本站保留**核心精选集**对外索引，其余页面 noindex。根因是 2026-05 ~ 10 期间每天 3-5 篇的批量产出（537 篇共用 5 套模板），被 AdSense 判定为「低价值内容」。

- 清单单一事实源：`src/data/noindex.json`，**不要手改**，由 `scripts/score-posts.py` 生成
- 生效路径：文章页 `<meta name="robots" content="noindex, follow">`、sitemap 过滤、
  `/posts` 列表 / 首页 / tag / year 页 / 相关推荐 / RSS / Atom / feed.json / llms.txt 全部排除
- noindex 页面保持 200 可访问，**不删除、不 404**，避免产生死链
- 重新生成（改配额力度用 `--scale 1.5` 更保守、`0.7` 更激进）：
  `python3 scripts/score-posts.py --out src/data/noindex.json`
- 新增文章默认可见，无需改动清单；重跑脚本时 2026-10-21 之后发布的文章会被强制保留
- 发布后检查：`dist/sitemap-0.xml` 的 URL 数应 ≈ 保留集数量 + 10 个静态页

### 样式

- 颜色值使用 `tokens.css` 中定义的 CSS 变量，禁止硬编码 hex
- Tailwind CSS 4 使用 CSS-first 配置，不需要 `tailwind.config.ts`

### PWA

- SW 注册由 `@vite-pwa/astro` 自动处理，禁止手动注册
- `registerType` 设为 `autoUpdate`

## 发布前检查清单（必须逐项执行）

每次提交文章前**必须**完成以下检查，缺一不可：

1. **类型检查**：运行 `pnpm run check`，确认 0 errors
2. **MDX 角括号扫描**：运行 `grep -rn '<[0-9%]' src/content/posts/{新文件}.mdx`，确认正文（非代码块、非 frontmatter）中无未转义的 `<`，有则改为 `&lt;`
3. **Frontmatter 校验**：确认 description 80-160 字符、tldr 50-300 字符、FAQ 5 条且每条回答 20-400 字符
4. **字数检查**：正文不少于 1500 字
5. **本地预览**：运行 `pnpm run dev` 在浏览器中打开文章，确认渲染正常
6. **提交并推送**：`git add` 相关文件 → `git commit`（不带 AI 标识）→ `git push origin master`

## Git 规范

- commit 信息使用中文或英文均可，**禁止**带 AI 标识（如 Co-Authored-By）
- 写完文章后必须运行 `pnpm run check` 确保类型检查通过
- `.superpowers/` 和 `docs/superpowers/` 不得提交到 git

## 定时任务

每周 3 篇（周一/三/五）的写作与发布由 **WorkBuddy 本机自动化**在 **08:00（Asia/Shanghai）** 自动触发，已不再使用 launchd / Qoder / Codex / Grok Bot。
- 自动化 ID：`cda81023-d270-4fae-bac4-eba9515df7bf`；工作目录即本仓库根目录
- 提示词正文见 `scripts/workbuddy-prompt.md`；触发方式与历史沿革见 `scripts/DAILY-TRIGGER.md`
- 2026-10-21 起：自动化仍每天 08:00 触发，但提示词与 `scripts/daily-write-prompt.md` 内含**星期门控**，仅周一/三/五写稿。若在 App 内把 rrule 改为 `FREQ=WEEKLY;BYDAY=MO,WE,FR;BYHOUR=8;BYMINUTE=0`，与星期门控二选一，不要叠加
- 执行前先跑 `bash scripts/preflight.sh`：7 项环境预检（Node / pnpm / 依赖 / git 身份 / IndexNow key / 远端可读 / 推送凭据）
- **前提**：08:00 时 Mac 已唤醒且 WorkBuddy 客户端在运行
- `pnpm`、`tvly` 位于 `/usr/local/bin`，命令前需 `export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"`
- `scripts/daily-write.sh` 已停用，**不要**重新挂回 launchd
