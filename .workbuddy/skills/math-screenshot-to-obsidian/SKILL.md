---
name: math-screenshot-to-obsidian
description: 把数学教材/讲义/板书截图转成可粘贴到 Obsidian 的 Markdown：公式用 LaTeX，函数/几何图转 TikZ，流程/统计图转 Mermaid，表格转 Markdown。Use when the user says "截图数学书", "识别图里的公式", "转成 Obsidian", "转成 LaTeX/Markdown 笔记", "把函数图像/图表画出来", or sends an image with math for notes/transcription. 任意模型/harness 通用；Do NOT use for 纯文本总结、只解题不转写、只翻译、无图排版或整本 PDF 批量抽取（用 PDF 工具）。
---

# 入口：math-screenshot-to-obsidian

本文件只是某 harness 专用技能目录里的轻量入口；完整规范在项目共享目录 `.agents/skills/math-screenshot-to-obsidian/`（模型与 harness 中立，可整体复制到任意项目或技能目录）：

- `.agents/skills/math-screenshot-to-obsidian/SKILL.md`
- `.agents/skills/math-screenshot-to-obsidian/references/`
- `.agents/skills/math-screenshot-to-obsidian/scripts/`

**下一步（本回合内必须完成）**：读取 `.agents/skills/math-screenshot-to-obsidian/SKILL.md` 并严格按其中流程与输出契约执行。

所有 `references/...`、`scripts/...` 相对路径都相对 `.agents/skills/math-screenshot-to-obsidian/` 解析，不要相对本入口目录解析。若当前工作目录不在仓库根，先向上找到包含 `.agents/skills/math-screenshot-to-obsidian/SKILL.md` 的目录，或使用其绝对路径。
