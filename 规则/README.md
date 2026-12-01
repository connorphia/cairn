---
type: meta
---

# 石堆 · Cairn

> 数学笔记不是仓库，是给未来的自己垒的路标。这里只记录**知识点**和它们之间的逻辑关系。

这是一个 Obsidian 数学笔记库：**没有书页、没有文献条目、不记录来源**，只有知识点节点与索引。

## 目录

| 目录 | 放什么 |
|---|---|
| `规则/` | 规范：知识点层、约定、标号与引用、范式、Stacks 复现、目录结构、插件清单、符号表、调研与审计、README、AI 约定 |
| `单元/` | 知识点：`单元/<学科>/<形态>/`（概率论、实分析 × 定义/定理/例子/反例），每个节点有 `code` 与关系 |
| `索引/` | `学科/`（各学科入口）+ `全库/`（知识点索引、标签总表、关系图） |
| `模板/` | 三个模板：单元-定义 / 单元-定理 / 单元-例子 |
| `草稿/` | 未定思路 |
| `附件/` | 图片等附件 |
| `工具/` | 安装插件、校验库、生成关系图 |

## 三条核心规则

1. **一个知识点全库只有一份正文**；例子帮助理解，独立成节点挂回概念。
2. **关系只写在 frontmatter**：`requires`（学习顺序）、`depends`（证明依赖）、`generalizes` / `relates` / `variants` / `example_of` / `counterexample_of`；两条 DAG 必须无环。
3. **理解状态显式**：`seed → explained → stable`；没有「理解」小节的节点不许标 `explained`。

规则全文：[知识点层](<知识点层.md>)。

## 插件（已安装）

Obsidian 1.12.7；启用 Dataview / LaTeX Suite / Excalidraw，Academic Notes 停用。详见 [插件清单](<插件清单.md>)。

## 校验

```bash
python 工具/校验库.py      # 0 问题才算干净
python 工具/生成关系图.py  # 重建 索引/全库/关系图.md
```

## 来源

结构参考 Stacks Project（标签与引用）、ProofWiki（多定义并存）、Matuschak 的 concept-oriented notes；调研文档已删（git 历史可查，或直接问 AI）。
