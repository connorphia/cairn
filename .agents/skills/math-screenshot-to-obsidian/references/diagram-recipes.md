# 图块模板（已在本机引擎验证）

下面 TikZ 模板已用本库 `obsidian-tikzjax` 0.5.2 内核 + 插件字体样式表实际编译出图；Mermaid 模板已用 Mermaid 11 实际渲染；公式已用 MathJax 3 渲染。替换数据后保持同样的结构，出错概率最低。

## 选择规则

1. **函数图像 / 坐标曲线 / 几何图形 / 集合与区域 / 向量与受力示意图** → `tikz`。
2. **流程、决策、状态、时序、类、实体关系、思维导图** → `mermaid`（稳定语法优先；默认 `flowchart TD`）。
3. **柱状 / 折线 / 饼状数据图** → `mermaid` 的 `xychart-beta` / `pie` + Markdown 数据表（表保存精确值）。
4. **表格** → Markdown 表格。
5. **照片、复杂插图、3D 曲面、密集等高线、带大量标注的地图** → 裁剪成附件并 `![[文件名.png]]` 嵌入，附文字说明；不要硬写一个渲染不出的 TikZ。

## TikZ 约束（TikZJax 0.5.2，已实测失败点）

- 必须用 `\begin{document} ... \end{document}` 包裹 `tikzpicture`；否则 TikZJax 不会编译。
- **TikZ 块内不要写中文**：0.5.2 内核没有中文字体，节点含中文会直接编译失败（`input.dvi not found`）。把“极大值/极小值/图例说明”等中文放到块外图题或图下注释；TikZ 节点只用数学公式（`$...$`）和拉丁字母。若目标库确实使用支持中文的 TikZJax Next，仍建议把中文放图外以保持可移植。
- 节点里用 `\frac`，不要用 `\dfrac`（未加载 `amsmath` 时 `\dfrac` 会编译失败）；确实要用就先写 `\usepackage{amsmath}`。
- 不要用 `\includegraphics`（离线内核读不了本地图片）。
- 允许显式 `\usepackage` 的包只有：`amsmath`、`amstext`、`amsfonts`、`amssymb`、`array`、`pgfplots`、`chemfig`、`tikz-cd`、`circuitikz`、`tikz-3dplot`。
- 用标准图元（`\draw`、`\fill`、`\node`、`\foreach`、`scope` + `\clip`、`plot`）；颜色用 `blue!70!black` 这类 xcolor 写法，线型用 `thick` / `dashed` / `dotted` / `->`，避免依赖未验证的库与自定义样式。
- 函数曲线：
  - 图上印了表达式：`\draw[very thick,blue!70!black,domain=-2.25:2.25,samples=120,smooth] plot (\x,{\x*\x*\x-3*\x});`（乘方写成连乘更稳；正弦用弧度 `sin(\x r)`）。
  - 图上没印表达式：用 `plot[smooth] coordinates {(x1,y1) (x2,y2) ...};` 按图采样 10–20 个点，并在交付说明里注明“按图近似重绘”，不要声称有精确解析式。
- 图宽控制在 `12cm` 内（体积小、手机可读）；超过 100 行或 8000 字符就精简样式。

### 模板 1：函数图像（三次函数）

```tikz
\begin{document}
\begin{tikzpicture}[x=1.55cm,y=0.82cm]
  \begin{scope}
    \clip (-2.6,-4.6) rectangle (2.6,4.6);
    \draw[step=1,gray!35,dashed] (-2.5,-4.5) grid (2.5,4.5);
    \draw[very thick,blue!70!black,domain=-2.25:2.25,samples=120,smooth] plot (\x,{\x*\x*\x-3*\x});
  \end{scope}
  \draw[->,thick] (-2.65,0) -- (2.75,0) node[right] {$x$};
  \draw[->,thick] (0,-4.65) -- (0,4.9) node[above] {$y$};
  \foreach \t in {-2,-1,1,2} { \draw (\t,0.14) -- (\t,-0.14) node[below] {$\t$}; }
  \foreach \t in {-4,-2,2,4} { \draw (0.14,\t) -- (-0.14,\t) node[left] {$\t$}; }
  \node[below left] at (0,0) {$O$};
  \draw[dashed,gray] (-1,2) -- (-1,0) (1,-2) -- (1,0);
  \draw[dashed,gray] (-1,2) -- (0,2) (1,-2) -- (0,-2);
  \fill[red!75!black] (-1,2) circle (2.2pt) (1,-2) circle (2.2pt);
  \node[above left,red!75!black] at (-1,2) {$(-1,2)$};
  \node[below right,red!75!black] at (1,-2) {$(1,-2)$};
  \node[blue!70!black] at (1.45,2.7) {$y=x^{3}-3x$};
\end{tikzpicture}
\end{document}
```

图外注释（中文放这里）：红点为极大值点 $(-1,2)$ 与极小值点 $(1,-2)$，灰色虚线为对应坐标轴辅助线。

放置曲线标签（如 $y=x^3-3x$）时选曲线与虚线都不经过的空白区（本模板取 $(1.45,2.7)$ 附近）；若附近有网格/辅助线，可加 `fill=white, inner sep=1pt`，否则公式容易和曲线重叠。

### 模板 2：几何图（直角三角形与高）

```tikz
\begin{document}
\begin{tikzpicture}[scale=1.25]
  \draw[thick] (0,3) -- (4,0) -- (0,0) -- cycle;
  \coordinate (D) at (1.44,1.92);
  \draw[thick,red!70!black,dashed] (0,0) -- (D);
  \fill[red!70!black] (D) circle (1.6pt);
  \draw (0.3,0) -- (0.3,0.3) -- (0,0.3);
  \draw (1.664,1.752) -- (1.496,1.528) -- (1.272,1.696);
  \node[above left] at (0,3) {$A$};
  \node[below right] at (4,0) {$B$};
  \node[below left] at (0,0) {$C$};
  \node[above right,red!70!black] at (D) {$D$};
  \node[left] at (0,1.5) {$3$};
  \node[below] at (2,0) {$4$};
  \node[above right] at (2.45,1.55) {$5$};
  \node[red!70!black] at (0.55,1.15) {$?$};
\end{tikzpicture}
\end{document}
```

画几何图时先按原图比例定坐标（例：`C=(0,0)`、`A=(0,3)`、`B=(4,0)`，斜边垂足用向量投影算得 `D=(1.44,1.92)`），再放直角标记、虚线和标签；不要凭视觉随手乱放，否则长度标注和图形比例会对不上。

## Mermaid 模板（Obsidian 原生支持，无需插件）

### 流程图 / 决策图

```mermaid
flowchart TD
    A["实际问题"] --> B["建立数学模型"]
    B --> C["求解模型"]
    C --> D{"结果是否符合实际？"}
    D -->|"是"| E["给出结论"]
    D -->|"否"| F["修改模型"]
    F -->|"调整参数"| B
```

- 节点文字含括号、问号、冒号、斜杠或空格时用双引号包住：`A["文字（说明）"]`；菱形判断节点写 `D{"文字？"}`。
- 带文字边用 `-->|"文字"|`；不要让标签里出现未转义的双引号。
- 回边直接连回目标节点（`F -->|"调整参数"| B`），保持方向与原图一致。
- 复杂图先无样式跑通；不要默认加 `classDef` / HTML 标签 / 图标，容易在 Obsidian 里解析失败。

### 柱状图 / 折线图（xychart-beta）

```mermaid
xychart-beta
    title "某小组 5 次测验平均分"
    x-axis ["第1次", "第2次", "第3次", "第4次", "第5次"]
    y-axis "平均分" 0 --> 100
    bar [72, 78, 75, 85, 88]
```

```markdown
| 测验次序 | 平均分 |
| :---: | ---: |
| 第1次 | 72 |
| 第2次 | 78 |
| 第3次 | 75 |
| 第4次 | 85 |
| 第5次 | 88 |
```

- `xychart-beta` 的 `bar` / `line` 数组长度必须等于 `x-axis` 类别数；类别与含空格的标题加双引号。
- xychart 默认不在柱顶显示数值，所以**同时给 Markdown 数据表**保存精确数值；多序列、双 y 轴、堆叠柱等复杂图表改用数据表 + 说明，或 TikZ/SVG 附件，不硬塞进 xychart。
- 折线图把 `bar [...]` 换成 `line [...]`；同时画柱和线时各写一行，两行数组长度一致。

### 饼图

```mermaid
pie showData
    title 分布示例
    "A 类" : 30
    "B 类" : 70
```

- `pie` 的 `title` 不要加双引号（会把引号显示出来）；数据行格式是 `"标签" : 数值`，数值别带 `%` 或单位，单位写在标题/正文里。

## 无法重绘时的附件降级

1. 用 `scripts/prepare_crop.py` 把该图单独裁出来（必要时放大 2 倍）。
2. 存到目标库附件目录：本库默认 `附件/`；按现有习惯新图放 `附件/图/<主题>/<slug>.png`。
3. 在 Markdown 对应位置写：

```markdown
*图 3-4 某复杂曲面示意图（保留原图）*

![[某复杂曲面.png|520]]

原图为带标注的彩色三维曲面；已保留原始截图，未用 TikZ 重绘。
```

在最终回复里明确说明哪些图是 TikZ/Mermaid 重建、哪些是附件保留、哪些值是按图估算。
