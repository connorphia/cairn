# 石堆 · Cairn

> 数学笔记不是仓库，是给未来的自己垒的路标。
> 每写一条，垒一块石头；回头的人靠它认路。

这是一个 Obsidian 数学笔记 vault，也是一套**写作范式**：它规定了一个数学命题该以什么形态存在、被谁引用、怎么保证不被悄悄改错。

打开方式：Obsidian → 打开文件夹作为库 → 选中本目录 → 从 [[门厅]] 开始。

---

## 目录地图

| 目录 | 放什么 | 一句话判据 |
|---|---|---|
| `00-元/` | 门厅、范式、约定、符号表 | 库的说明书，不是笔记 |
| `10-页/` | 章节页（书/课/专题） | 可以当文章从头上尾读下来 |
| `20-单元/` | 定义、定理、引理、例子、反例 | 会被别处反复引用、可被嵌入 |
| `30-索引/` | MOC、自动总表 | 只做入口，不写正文 |
| `40-习题/` | 题目 + 折叠解答 | 做题痕迹，不进正文 |
| `50-文献/` | 一本书/一篇文的来源笔记 | 有作者、版本、页码 |
| `60-草稿/` | 未成熟的推导、失败思路 | 明确标为「未定」 |
| `INBOX/` | 原始素材（PDF、截图、白板照） | 只进不出到「已归并」 |
| `90-模板/` | 六种笔记模板 | 新建笔记从这里起手 |
| `99-附件/` | 图片、PDF 等附件 | 由 Obsidian 自动投放 |

---

## 五条铁律

1. **陈述不可静默改变。** 假设、量词、符号、依赖，任何"看起来显然"的省略都是错误。
2. **先并入，再新建。** 新建笔记前先问：这段内容放进已有页面会不会更好读？
3. **定义、定理、例子是内容，不是容器。** 不要为了整齐把每个命题剪成一张卡。
4. **名称即标识。** 不用全局自动编号；编号只属于页面，引用永远用名称。
5. **INBOX 不是笔记。** 原始素材先标注、再归并、最后移入 `INBOX/.incorporated/`。

---

## 插件取舍

本库默认**零社区插件**即可写作（定理/证明样式靠原生 Callout + 一段 CSS 片段）。可选增强：

| 插件 | 建议 | 理由 |
|---|---|---|
| Dataview | 推荐 | 自动生成单元总表；不用也不会坏，`30-索引` 里有原生 `query` 兜底 |
| LaTeX Suite | 强烈推荐 | 数学输入速度提升最大的一件武器，自带分数/上下标/矩阵展开 |
| Excalidraw | 按需 | 手绘图、交换图；不装也能用外链图片 |
| Citations / Zotero 集成 | 按需 | 文献多起来再上，几十本以内用 `50-文献/` 手写条目足够 |
| Math Booster / Academic Notes | 可选 | 自动编号与交叉引用；与"名称即标识"策略不同，二选一，别混用 |

CSS 片段 `math-callouts.css` 已随库附带，在 `设置 → 外观 → CSS 片段` 中确认开启。

---

## 三条常见动作

**捕获一个想法**：丢进 `INBOX/`，用 `模板︎来源捕获` 记来源；不要当场整理。

**记一个概念**：`Ctrl/Cmd+P` → 插入模板 → `单元-定义` / `单元-定理`；填 `domain`、`status`、`source`，正文只写陈述，证明放 `## 证明`。

**写一章**：复制 `页` 模板；把已存在的单元用 `![[名称（类型）]]` 嵌进来，而不是复制粘贴。

---

## 范式来源

本库不是凭空设计的，它综合了以下做法（详见 `docs/paradigm-research.md`）：

- [Stacks Project](https://stacks.math.columbia.edu/) — 页式数学文本、按标签导航、可引用可复用
- [dzackgarza/mathematical-obsidian-vault-steward](https://github.com/dzackgarza/ai/blob/main/opencode/skills/mathematical-obsidian-vault-steward/SKILL.md) — 粒度判据、INBOX 流水线、数学完整性纪律
- [jeetsukumaran/MathWiki](https://github.com/jeetsukumaran/MathWiki) — 定型原子单元（定义/命题/定理）+ 依赖关系字段
- [Anton Pusch · Math](https://antonpusch.de/latex/math/) — KaTeX/MathJax/LaTeX 三方兼容的宏纪律
- [Obsidian 论坛：数学与 Zettelkasten](https://forum.obsidian.md/t/how-use-obsidian-with-mathematics-at-the-university-zettelkasten-and-or-anything-else/90472) — 一章一页、拆小、公式独立成单元

## 推送到 GitHub

仓库已初始化并提交；若尚未推送：

```bash
git push -u origin main
```
