---
type: meta
---

# 石堆 · Cairn

> 本文档位于 `规则/`；库根入口是 [`../门厅.md`](<../门厅.md>)。

> 数学笔记不是仓库，是给未来的自己垒的路标。每写一条，垒一块石头。

这是一个 Obsidian 数学笔记 vault，也是一套写作规范：信息结构照 [Stacks Project](https://stacks.math.columbia.edu/) 的设计（永久标签、稳定引用、结果内联在可读文本里），构建链用 Obsidian 原生能力替代。能复现到什么程度，见 [Stacks 复现](<Stacks 复现.md>)。

打开方式：Obsidian → 打开文件夹作为库 → 选中 `cairn/` → 从 [门厅](<../门厅.md>) 开始。

---

## 目录

路径均相对库根。

| 目录 | 放什么 | 一句话判据 |
|---|---|---|
| `规则/` | 范式、约定、标号与引用、Stacks 复现、目录结构、插件清单、符号表、调研记录、知识点层、知识点组织调研、审计报告、README、AI 工作约定 | 规范与说明集中在一处，改规则不碰正文 |
| `页/` | 阅读路径：导读（知识点表 + 例题题干）与专题页 | 能按顺序读下来，但正文在节点里 |
| `单元/` | 知识点层：定义、定理、例子、反例；带 `code`、`understanding`、关系字段 | 有「理解」且能连进关系图 |
| `索引/` | 索引页、单元总表、标签总表 | 只做入口，不写正文 |
| `习题/` | 题目 + 折叠解答 | 做题痕迹，不进正文 |
| `文献/` | 一本书 / 一篇文的来源笔记 | 有作者、版本、页码 |
| `草稿/` | 未成熟的推导、失败思路 | 明确标为 `draft` |
| `模板/` | 七种笔记模板 | 新建笔记从这里起手 |
| `附件/` | 图片、PDF 等附件 | 由 Obsidian 自动投放 |
| `收件箱/` | 原始素材（PDF 截图、白板照） | 只进不出到「已归并」 |

## 三条核心规则

1. **页是正文，单元是复用。** 默认把结果内联在页里；只有当第二个页面要引用它时，才拆成单元。
2. **身份三层。** 文件名 → `[[链接]]`；`code`（4 位永久标签，如 `00A4`）→ 对外指认；编号 `章.序` → 只服务页内阅读。编号永不进入跨页链接。
3. **数学完整性。** 假设、量词、符号、依赖、来源，一律不静默修改。

## 页内怎么写

```markdown
> [!theorem] 定理 2.2（全概率公式）
> 设 $\{B_i\}$ 是 $\Omega$ 的可数划分，且 $P(B_i)>0$，则
> $$P(A)=\sum_{i\ge1}P(A\mid B_i)P(B_i). \tag{2.2}$$
> 有限划分时右端是有限和。 ^thm-total-probability
```

引用写 `[[#^thm-total-probability|定理 2.2]]`；跨页引用单元写 `[[Banach 压缩映射原理（定理）]]`；对外指认补 `00A4`。

完整规则见 [标号与引用](<标号与引用.md>)。

## 插件（已安装）

Obsidian 1.12.7。二进制不入库，版本固定在 [插件清单](<插件清单.md>)，换机器运行 `工具/安装插件.ps1` 重装。

| 插件 | 状态 | 版本 | 说明 |
|---|---|---|---|
| Dataview | ✅ 启用 | 0.5.68 | 单元总表、标签总表自动生成 |
| LaTeX Suite | ✅ 启用 | 1.14.5 | 数学输入效率的第一杠杆 |
| Excalidraw | ✅ 启用 | 2.29.4 | 手绘图、交换图 |
| Academic Notes | ⏸ 已装未启用（自动编号，与手写编号冲突） | 2.15.7 | 保留备用；切换自动编号时再启用 |
| Citations | 🗑 已卸载（2026-11-30） | 0.4.5 | Obsidian 1.12 下无法加载；文献用 `文献/` 手写条目，或换 Zotero Integration |
| LaTeX-like Theorem & Equation Referencer（原 Math Booster） | 🗑 已卸载（2026-11-30） | 2.2.0 | 已知加载 bug（issues #233/#258）+ 与手写编号冲突 |

CSS 片段 `math-callouts.css` 已随库附带，`设置 → 外观 → CSS 片段` 里确认开启。

装完插件需**重载应用**（`Ctrl+R`）才会加载。

## 校验

改完编号、批量移动或新增页后，运行 `python 工具/校验库.py`（0 问题才算通过）：检查断链、编号/锚点重复、`code` 冲突、frontmatter、中文进公式与表格。Obsidian 左侧「未解析链接」面板可做肉眼兜底。

## 范式来源

- [Stacks Project](https://stacks.math.columbia.edu/) — 页式文本、永久标签、按标签引用
- [dzackgarza · mathematical-obsidian-vault-steward](https://github.com/dzackgarza/ai/blob/main/opencode/skills/mathematical-obsidian-vault-steward/SKILL.md) — 粒度判据、收件箱流水线、数学完整性纪律
- [jeetsukumaran/MathWiki](https://github.com/jeetsukumaran/MathWiki) — 定型单元与依赖字段
- [Anton Pusch · Math](https://antonpusch.de/latex/math/) — KaTeX/MathJax/LaTeX 兼容的宏纪律
- [Obsidian 论坛：数学与 Zettelkasten](https://forum.obsidian.md/t/how-use-obsidian-with-mathematics-at-the-university-zettelkasten-and-or-anything-else/90472) — 一章一页、再拆单元

调研全文：[调研记录](调研记录.md)。

## 推送到 GitHub

```bash
git config http.version HTTP/1.1   # 本机 HTTP/2 推 GitHub 会被重置
git push
```
