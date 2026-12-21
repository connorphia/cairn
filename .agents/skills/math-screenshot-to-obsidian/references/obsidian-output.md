# Obsidian 输出规范

## 正文与结构

- 用 Obsidian Flavored Markdown：标题、段落、粗体、列表、引用/callout；保持原文语言、编号、术语，不改写、不翻译、不补解。
- 按阅读顺序输出；忽略页眉、页脚、页码、扫描水印（用户明确要求保留时除外）。图题、表题、题注要保留。
- 默认不带 YAML frontmatter；只有写入新笔记且目标库/目标文件要求时才补。粘贴到现有笔记的片段带 frontmatter 会破坏原文件。
- 普通内容用标题或加粗标签即可（如 `**定理 3.2（导数与单调性）**`）。只有目标库已有 callout 风格、且本次要写入该库时，才跟随其写法（例如本库可见 `> [!important] 标题`、`> [!figures]` 嵌套 `> [!note]`）；不要给每段都套 callout。

## 数学公式（Obsidian = MathJax + LaTeX）

- 行内公式：`$...$`；独立公式：`$$` 单独一行、内容、`$$` 单独一行。Obsidian 默认**不解析** `\(...\)` 与 `\[...\]`。
- `$` 与内容之间不要留空格（`$x$` 而不是 `$ x $`）。一个 `$$` 块只放一个公式或一组 `aligned` 推导；块内不要出现空行。
- 多行推导用 `aligned`（在 `&` 处对齐）；分段函数用 `cases`；矩阵用 `pmatrix` / `bmatrix` / `vmatrix`；编号写 `\tag{3.1}`（只在独立公式块里用）。
- **不要把中文写进公式或 `\text{}`**：本库 `工具/校验库.py` 会按 `math-cjk` 报错，Obsidian/KaTeX 兼容性也差。中文连接词放 `$` 外面；需要文字标签时用英文（`\text{if }`、`\operatorname{rank}`）。
- 保真优先：区分 `\xi` / `\zeta`、`\varphi` / `\epsilon`、`\to` / `\mapsto`、一撇/两撇；上下标、极限趋向、正负号、等号/不等号照图转写。`f'(x)` 与 `f^{\prime}(x)` 这类等价写法都可以，但同一份输出保持一致。
- 不要补原文没有的推导或条件；看不清就标 `[?]` 并在交付说明里列出。

已验证可渲染的写法：

```markdown
$$
\begin{aligned}
f'_{+}(0) &= \lim_{h \to 0^{+}} \frac{f(h) - f(0)}{h} = 0, \\
f'_{-}(0) &= \lim_{h \to 0^{-}} \frac{f(h) - f(0)}{h} = -1.
\end{aligned}
$$
```

## 表格

- 标准管道表：表头行 + 分隔行（`---`，可加对齐冒号）+ 数据行；前后各留一个空行；每行列数一致。
- 单元格里的公式不要用裸竖线：绝对值写 `\lvert x \rvert`，范数写 `\lVert v \rVert`，或把竖线转义成 `\|`，否则竖线会被当成列分隔符。
- Markdown 不支持合并单元格/跨行表头：拆成“字段 | 值”长表或把类别单列；无法可靠恢复的表用多行列表，不造不可渲染的 HTML 表格。
- 保留单位、表头、脚注和数值精度；缺失数据用原文占位（`—` / `[?]`），不要补 0。

## 图题、图块与嵌入

- 图题单独一行，通常放图块上方或下方并保持编号，如 `*图 3-1 函数 $y = x^{3} - 3x$ 的图像*`；表题同理。
- 代码块前后空行。多子图分别给块，用 (a)/(b) 标明；共用图题放在对应块旁。
- 只有无法可靠重建的图才保留位图/矢量附件：先裁剪为独立文件（见 `scripts/prepare_crop.py`），保存到附件目录；本库默认附件根为 `附件/`（见 `.obsidian/app.json`），新图可放 `附件/图/<主题>/<slug>.png`。
- 嵌入用 Obsidian 语法 `![[文件名.png]]`（可设宽度 `![[文件名.png|420]]`）；粘贴片段若引用附件，要同时说明文件实际保存位置，不能只给一个不存在的嵌入路径。
- 保留承载语义的视觉编码：虚线=辅助线/渐近线、红点=极值点/垂足、实心/空心点、阴影=积分区域；颜色本身是数据（热力图、图例）时需保留图例或说明。纯装饰性配色不必复刻。

## 图块类型选择（速查）

| 原图内容 | 输出 | 说明 |
| --- | --- | --- |
| 函数图像、坐标曲线、几何/集合/向量图、区域图 | `tikz` 代码块 | 需 TikZJax；遵守 `references/diagram-recipes.md` 的限制 |
| 流程图、框图、决策图、状态/时序/类图、关系图 | `mermaid` 代码块 | Obsidian 原生渲染，无需插件 |
| 柱状图、折线图、饼图等数据图表 | `mermaid`（`xychart-beta` / `pie`）+ Markdown 数据表 | 表格保存精确数值；xychart 不显示柱顶数值 |
| 表格 | Markdown 表格 | 不转成图片或 Mermaid |
| 照片、复杂插图、密集三维/等高线图等 TikZ 重画成本过高的图 | 裁剪附件 + `![[...]]` + 文字说明 | 明确告知这是保留原图，不算重绘 |

## 来源依据

- Obsidian Flavored Markdown（支持 MathJax 的 LaTeX 与 Mermaid）：https://help.obsidian.md/obsidian-flavored-markdown
- Obsidian 高级格式（MathJax 的 `$...$` / `$$...$$`、Mermaid 代码块、表格）：https://help.obsidian.md/editing-and-formatting/advanced-formatting-syntax
- Mermaid XY Chart（`xychart-beta` 语法）：https://mermaid.js.org/syntax/xyChart.html
- TikZJax 插件（本库版本 0.5.2）：https://github.com/artisticat1/obsidian-tikzjax
