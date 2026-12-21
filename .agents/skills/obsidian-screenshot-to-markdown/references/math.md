# 公式 → LaTeX（Obsidian = MathJax 3）

## 摆放位置

| 场景 | 写法 |
| --- | --- |
| 行内 | `$…$`。`$` 内侧不留空格：`$x$` 对，`$ x$` 不渲染 |
| 行间 | `$$` 和 `$$` 各自独占一行，前后留空行（Callout 里按原图的换行走，`> $$` 紧跟正文也可以）；**块内不能有空行**（空行会把公式块截断） |
| Callout / 引用内 | 每一行都以 `> ` 开头，`$$` 那两行也要 |
| 列表项内 | 整块缩进到列表项内容的缩进级别 |
| 编号 | 行末加 `\tag{1}`；正文引用写“式 $(1)$”。不要用 `\label` / `\eqref` / `\ref`（Obsidian 里不可靠） |
| 多行对齐 | `\begin{aligned} … \end{aligned}`，`&` 对齐、`\\` 换行 |
| 分段函数 | `\begin{cases} … \end{cases}` |
| 矩阵 / 行列式 | `pmatrix`（圆括号）、`bmatrix`（方括号）、`vmatrix`（行列式）、`Vmatrix`（范数） |

不要写：`\[ \]`、`\( \)`、`\begin{align}`、`\begin{equation}`、`\begin{gather}`。
顶层 `$$` 块里的 `\\` 不会换行——多行公式必须包在 `aligned` / `cases` / `array` 这类环境里。

## 记号习惯

| 原图里的东西 | 写成 | 说明 |
| --- | --- | --- |
| 微分的 d | `\mathrm{d}x` | 直立 d |
| 自然常数 e | `\mathrm{e}` | 需要与变量 e 区分时 |
| 函数名 | `\sin \cos \tan \ln \log \exp \max \min \lim \sup \inf \det \gcd \deg \arcsin` | 直立，不要写成斜体 `sin` |
| 极限 / 求和的下标 | `\lim_{x \to 0}`、`\sum_{i=1}^{n}`、`\int_{a}^{b}` | 行内想放到正下方用 `\lim\limits_{…}` |
| 向量 / 矩阵 | `\boldsymbol{v}`、`\mathbf{M}`、`\vec{v}` | 全篇统一一种 |
| 绝对值 | `\lvert x \rvert` | **表格里必须**；表格外 `\lvert x \rvert` 或 `\left| x \right|` 均可。裸 `\|` 在表格里会切断单元格 |
| 范数 | `\lVert x \rVert` | 同上 |
| “使得”“条件概率”的竖线 | `\mid` | `P(A \mid B)`、`\{x \mid x > 0\}` |
| 成对定界符 | `\left( … \right)`、`\left[ … \right]` | 必须成对；不可见的一侧写 `\left.` / `\right.` |
| 分式 | `\frac{}{}` | 行内过矮时可保持 `\frac`，不要为排版改数学内容 |
| 上下标 | `x^{2}`、`e^{-x}`、`x_{i_{j}}` | **一律加花括号**：`x^12` 只会显示成 x¹2 |
| 根式 | `\sqrt{x}`、`\sqrt[3]{x}` | 根号横线盖到哪里，花括号就括到哪里 |
| 导数 | `f'(x)`、`f''(x)` | ASCII 直引号 `'`，不要用 `’` |
| 偏导 | `\frac{\partial f}{\partial x}` | |
| 装饰 | `\hat{x}` `\bar{x}` `\tilde{x}` `\dot{x}` `\ddot{x}` `\overline{AB}` `\underline{x}` | |
| 关系与逻辑 | `\le \ge \ne \approx \equiv \sim \propto \ll \gg`；`\forall \exists \neg \land \lor` | |
| 集合 | `\in \notin \subset \subseteq \cup \cap \setminus \times \varnothing` | |
| 箭头 | `\to \rightarrow \Rightarrow \Leftrightarrow \mapsto \longrightarrow` | |
| 大算符 | `\sum \prod \int \iint \oint \bigcup \bigcap` | |
| 省略号 | `\cdots`（居中）、`\ldots`（基线）、`\vdots`、`\ddots` | 看原图位置 |
| 复合 / 度数 / 点乘 | `\circ`、`^{\circ}`、`\cdot` | 三者是完全不同的符号 |
| 文字说明 | `\text{…}` | 只放英文和符号；中文说明写在公式外的正文里（profile 可能把公式内中文视为错误） |
| 强调框 | `\boxed{…}` | 原图有方框才用 |
| 上方 / 下方标注 | `\overbrace{…}^{…}`、`\underbrace{…}_{…}`、`\overset{a}{=}`、`\underset{x \in A}{\max}` | |
| 单位 | `\mathrm{m/s}`，或写在公式外 | 全篇统一 |
| 化学 / 单位 | `\ce{H2O}`、`\pu{9.8 m/s^2}` | Obsidian 自带 mhchem 与 physics 宏包 |

所有符号都用 LaTeX 命令，不要直接贴 Unicode 字符（`−`、`×`、`≤`、`α`、`→`、`∞`）。
数学里的负号是 ASCII `-`。`%` `#` `$` 在公式里有特殊含义，字面量要写成 `\%` `\#` `\$`。

## 易混字符（读公式时逐个核对）

| 容易看成 | 实际可能是 | 怎么判断 |
| --- | --- | --- |
| `l` / `1` / `I` / `\|` | 手写体里几乎一样 | 下标位多为 l、i、j；系数位是 1；单独的竖线多半是定界符或 `\mid` |
| `O` / `0` | | 与数字一起出现的是 0；手写大写 O 更圆更大 |
| `ε` / `ϵ` / `∈` / `e` | | `\in` 只出现在集合关系里 |
| `ζ`/z、`ξ`/k/x、`κ`/k、`ν`/v、`γ`/y、`ω`/w、`ρ`/p、`τ`/t | 希腊字母斜体像拉丁字母 | 看常用搭配：ζ(s)、ξ 作积分变量、κ 曲率、ν 频率 |
| `α`/a、`β`/B、`η`/n、`μ`/u、`π`/n（手写） | | |
| `∂` / `δ` / `d` | | 偏导 `\partial`、变分 `\delta`、微分 `\mathrm{d}` |
| `×` / `x` / `*` | 乘号、变量、卷积 | 变量 x 是斜体且常带上下标 |
| `-` / `–` / `−` | 减号、连字符、负号 | 数学里一律写 `-` |
| `'` / `’` / `` ` `` | 导数撇号 | 用 ASCII `'` |
| `∫` / `f` / `S`（手写） | 积分号 | 后面跟 `… \mathrm{d}x` 的是积分 |
| `∑` / `Σ` / `M`（手写）；`√` / `V`（手写） | | 根号后有横线盖住被开方式 |
| `∇` / `Δ` / `A`（手写） | 梯度、增量 | |
| `∩` / `∪` / `U` / `∩` | 交、并 | 看集合语义 |
| `∅` / `φ` / `ϕ` | 空集、变量 phi | |
| `∞` / `oo` / `8`（手写） | `\infty` | |
| `∘` / `°` / `o` | 复合、度数、字母 o | |
| `≅` / `≈` / `≃` / `≡` / `=` | 同构、约等、渐近等、恒等、等于 | |
| `·` / `.` / `,` | 点乘、小数点、逗号 | |
| `∥` / `=` / `‖`（手写） | 平行 `\parallel`、等于、范数 | |
| `⊥` / `T` | 垂直 `\perp` | |

## 结构性误读（比单个字符更容易错）

- **上下标的层级**：`x^{a_{b}}`、`x^{a}_{b}`、`x_{a}^{b}` 是三种不同的东西。
- **分式的范围**：分子分母各包含哪些项，看分数线的起止位置；指数位置的 `\frac{1}{2}` 是指数的一部分。
- **定界符的配对与大小**：`\left(` 开、`\right.` 收；括号只包住了哪一部分。
- **根号横线的覆盖范围**：`\sqrt{a+b}` 与 `\sqrt{a}+b` 完全不同。
- **对齐点**：多行推导里每个等号对齐 → `&=`；`\begin{aligned}` 内的 `&` 数量每行一致。
- **大算符的上下限位置**：行内公式里的 `\sum`、`\int` 默认把上下限排在右下角（inline 风格），
  不必为了还原截图里的 display 样式加 `\limits` 或 `\displaystyle`；只有多重积分、上下限很长这类**区别影响阅读**的情况才加。
  行间公式里上下限本来就在正上 / 正下方。
- **矩阵括号类型**：圆括号、方括号、单竖线（行列式）、双竖线（范数）。

## 拿不准的时候

1. 放大该区域再读一次（`scripts/img.py crop … --factor 2`）。
2. 用数学一致性裁决：代入特殊值、检查量纲、对照常见公式（原图若是标准展开式，应与标准形式一致）。
3. 仍有两种合理读法：选更可能的一种，并在该行后加 Obsidian 注释 `%% ? 另一种读法：… %%`（阅读视图不显示），同时列入“待核对”。

## Obsidian 能做什么、不能做什么

- 可用：`aligned` `gathered` `cases` `array` `matrix` 系列、`\tag`、`\boxed`、`\cancel`（一般可用，写完在阅读视图确认）、`\text` `\mathrm` `\mathbf` `\boldsymbol` `\mathbb` `\mathcal` `\mathfrak`、`\ce` `\pu`。
- 不可靠：`\label` `\eqref` `\ref`、`align` / `equation` / `gather` 顶层环境、`\newcommand`（会跨笔记全局生效，别用）。
- 公式里不要出现中文，除非 profile 明确允许：`$…$` 内与 `\text{}` 内都算。
