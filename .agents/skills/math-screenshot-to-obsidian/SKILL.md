---
name: math-screenshot-to-obsidian
description: 把数学教材/讲义/板书截图转成可粘贴到 Obsidian 的 Markdown：公式用 LaTeX，函数/几何图转 TikZ，流程/统计图转 Mermaid，表格转 Markdown。Use when the user says "截图数学书", "识别图里的公式", "转成 Obsidian", "转成 LaTeX/Markdown 笔记", "把函数图像/图表画出来", or sends an image with math for notes/transcription. 任意模型/harness 通用；Do NOT use for 纯文本总结、只解题不转写、只翻译、无图排版或整本 PDF 批量抽取（用 PDF 工具）。
metadata:
  category: math
---

# Math Screenshot → Obsidian

把图片当教材页来读：先保真转写，再把公式、表格、函数图像、几何图、流程图和统计图转成**可编辑、可渲染、可直接粘贴**的 Obsidian Markdown。只贴 OCR 纯文本、把整张截图原样贴回、或丢掉图都不算完成。

本技能是**模型与 harness 中立**的：不依赖任何特定 agent 产品、专有工具名或固定模型。规范根目录就是本 `SKILL.md` 所在目录（项目共享位置：`.agents/skills/math-screenshot-to-obsidian/`）。若从其他技能目录的入口文件被唤醒，按入口提示回到这个规范目录解析 `references/`、`scripts/`。

## 能力前提与通道

按当前模型/harness 实际具备的能力选通道，不要假设不存在的能力：

- **能直接看图**（多模态模型、图片附件、`view_image` 类工具）：直接用原生视觉，按流程裁切放大即可。
- **看不了图**（纯文本模型或无视觉工具）：用 `scripts/vision_bridge.py` 调任意 **OpenAI 兼容 `/chat/completions` 的视觉模型**——云端网关或本地 Ollama/vLLM 均可；环境变量与命令见 `references/recognition-adapters.md`。也可以用 harness 自带的视觉工具、视觉子代理或本地 OCR。
- **没有 shell/Python 的纯对话 harness**：仍可按本文件完成识别、转换与交付；裁剪/视觉桥/结构校验脚本可跳过，但要在交付说明写明“未运行结构校验”，并更仔细人工核对。
- **harness 不自动发现本技能**：把 `SKILL.md` 路径直接给模型让它读取并按此执行，或把整个规范目录复制/链接到该 harness 的技能目录；不要只复制入口文件而漏掉 `references/` 与 `scripts/`。

## Inputs

- 图片来源：会话里的图片附件、用户给的本地路径或当前截图。没有图片就向用户要，不要凭标题猜内容。
- 输出模式：默认只交付一个可直接复制的 `markdown` 代码块，不落盘；用户要求“保存/新建笔记/写进某页”或给出目标路径时才写文件。
- 目标库：当前工作目录若含 `.obsidian/` 即视为 Obsidian 库；查看 `.obsidian/plugins/obsidian-tikzjax/manifest.json` 是否存在来决定 TikZ 依赖说明。已给图片时不要为确认这些细节反复追问。
- 已有图片与明确目标时直接开始，不做审问式追问；只有缺图片、缺关键信息或写文件会覆盖既有内容时才问。

## Procedure

1. **定输出范围**
   - 只让识别/转换：按默认输出粘贴块；用户没提落盘就不要改仓库文件。
   - 要写入文件：先查目标是否存在；已存在则读后合并或只写用户指定的区块，不覆盖原有内容。新建笔记时遵循目标库 frontmatter 约定（本库常见 `tags:`）；粘贴片段默认不带 frontmatter。
   - 图片严重模糊、关键公式被裁掉：说明缺什么并请用户补图/放大；若只是局部不清，先按下一步裁剪放大，不因小问题中断整页。

2. **图像分诊**
   - 行高过小（约 < 18px）、长截图、多栏、多图、倾斜或手写：先按内容裁成“正文块 / 每个图 / 表格”的小图，必要时放大 1.5–2 倍再识别。可用 `scripts/prepare_crop.py`（Python + Pillow；命令见 `references/recognition-adapters.md`）；没有 Pillow 或脚本时用 harness 自带图像工具或让用户提供更清晰的局部图。
   - 单张清晰的图或公式页直接识别即可，不为走流程而重复裁剪。
   - 每张图都要在对应图区单独再看一遍；不要只靠全文转写里顺带的一句描述，那里最容易漏下标、图例和分支标签。

3. **第一遍：全文转写**
   - 用能力前提里选定的视觉通道识别原图（原生视觉 → 通用视觉桥 → harness 视觉工具/子代理 → 本地 OCR）。当前模型看不了图又没有可用通道时，停下说明，不要猜。
   - 按阅读顺序转写，保留原文语言、标题、定理/例题编号、强调、列表、表头与单元格、图题表题；忽略页眉、页脚、页码、扫描水印（用户要求保留时除外）。
   - 公式保真转成 LaTeX：上下标、极限趋向、撇号、分段函数、矩阵、方程组编号都保留；不翻译、不补解、不“顺手化简”。看不清写 `[?]`，不要脑补。
   - 图表在图出现的位置留占位（如 `[FIGURE 1: 图题]`），下一步单独出规格。
   - 用视觉桥时先跑 `--mode transcribe`（第一遍）；模型返回若带外层代码围栏、单行 `$$...$$` 或页眉页脚，自行按下一步规整。

4. **第二遍：图表规格**
   - 逐图只记录可见事实（视觉桥用 `--mode figure`，数据图表可用 `--mode data`；模板见 `references/recognition-adapters.md`）：
     - 函数图像：是否印出函数式、坐标轴与刻度、显示范围、极值/交点等关键点及坐标、虚线/辅助线、曲线标签。
     - 几何图：顶点与标签、边长、直角/平行标记、虚线、垂足、未知量位置与图题。
     - 流程图：节点形状与文字、所有有向边、边标签、回边指向、标题。
     - 数据图表：标题、轴标签与范围、单位、图例、每个类别的精确数值；图上没标数值时写“约”，标明是读图估计。
   - 自己核对类别数、数值个数与分支是否完整；模型给的数据与图不一致时以图为准，不确定处标 `[?]`。
   - 图里没印函数表达式时，不要为了写出漂亮公式而编一个解析式；按下一节用采样点近似重绘并注明“按图近似重绘”。

5. **规整正文为 Obsidian Markdown**
   - 完整规则见 `references/obsidian-output.md`，生成时逐条落实：
     - 行内 `$...$`；独立公式 `$$` 各自独占行、块内不留空行；多行推导用 `aligned`，分段函数用 `cases`，矩阵用 `pmatrix` 等；编号用 `\tag{3.1}`。
     - 不用 `\(...\)` / `\[...\]`（Obsidian 默认不解析）；行内 `$` 内侧紧贴内容不留空格。
     - 中文不进入公式或 `\text{}`（本库 `工具/校验库.py` 会报 `math-cjk`）；把连接词移到 `$` 外，公式内必要文字用英文 `\text{if }` / `\operatorname{rank}`。
     - 表格用标准管道表，前后空行；单元格内绝对值写 `\lvert x \rvert` 或转义 `\|`，否则竖线会拆列。
     - 图题、表题、编号保留；普通内容用标题/加粗即可，只有目标库已有 callout 风格且本次写库时才跟随（本库可选 `> [!figures]` 嵌套 `> [!note]`）。
     - 粘贴片段默认无 frontmatter；不添加原文没有的结论、翻译或解题步骤。

6. **逐图转换**
   - 选择规则（模板与实测限制见 `references/diagram-recipes.md`）：
     - **函数图像、坐标曲线、几何/集合/区域/向量图** → `tikz` 代码块，用 `\begin{document}...\end{document}` 包裹。
     - **流程图、决策图、状态/时序/类图、关系图** → `mermaid` 代码块（默认稳定语法 `flowchart TD`）。
     - **柱状/折线/饼图等数据图表** → `mermaid`（`xychart-beta` / `pie`）**加上**精确的 Markdown 数据表；xychart 不在柱顶显示数值，表负责保数据。
     - **表格** → Markdown 管道表。
     - **照片、复杂插图、三维曲面、密集等高线图** → 不硬画 TikZ；裁剪该图存为附件并嵌入，附文字说明。本库附件根为 `附件/`，新图放 `附件/图/<主题>/<slug>.png`，嵌入用 `![[文件名.png|宽度]]`。若当前是“只输出粘贴块、不落盘”模式，先说明需要保存裁剪附件，并询问是否允许写入附件目录，或在用户已授权落盘时直接保存。
   - TikZ 在本库（TikZJax 0.5.2）的硬约束，违反会编译失败：
     - TikZ 块内不写中文（内核无中文字体，会报 `input.dvi not found`）；中文标签/说明放图外图题或图下注释，块内只用公式与拉丁字母/数字。
     - 节点公式用 `\frac`，不用 `\dfrac`（除非显式 `\usepackage{amsmath}`）；不用 `\includegraphics`；宏包只用允许列表。
     - 函数式曲线用 `plot[domain=...,samples=...,smooth] (\x,{...})`；未印函数式时用 `plot[smooth] coordinates {...}` 采样重绘并注明近似。
   - 目标库没有 TikZJax 插件时，不要默认 TikZ 能直接显示：明确告知用户“TikZ 块需启用 TikZJax”，并给出降级选择（保存 SVG/PNG 附件嵌入；纯关系图可改 Mermaid）。本库已安装 TikZJax，可直接输出 TikZ 并在结尾一句话提示。
   - 每张图都必须有归宿：已转换代码块、附件嵌入、或带原因的占位；不能静默丢图。
   - Mermaid/TikZ 若在本机校验或预览失败：先按失败处理清单简化，不要交付明知渲染失败的块。

7. **校验后再交付**
   - 若环境能运行 Python 3：把要交付的完整 Markdown 写入临时 `.md`（或直接写入目标文件），默认用 `--strict` 作为交付闸门：
     - `python <skill-root>/scripts/validate_obsidian_math.py <file.md> --strict`（macOS/Linux 通常为 `python3`；Windows 可用 `python` 或 `py -3`）
     - 粘贴模式也可用 `-` 从标准输入校验。具体命令见下方平台注记；技能不在项目根或换了目录时把 `<skill-root>` 换成 `SKILL.md` 实际所在目录。
   - 校验器检查：公式定界符/花括号/环境、中文入公式、行内与独立公式混用、TikZ 文档包裹与上述 0.5.2 限制、Mermaid 基本结构与 xychart/pie 数据、表格列数、代码围栏闭合。`FAIL` 和 `WARN` 都修到 0 个再交付；确属可接受的 `WARN` 才在交付说明里写明原因。
   - 校验器不能替代对读和渲染：再对照原图核一遍关键公式的符号/上下标、表格数值、图中分支与回边。能预览就预览；不能预览时只说“结构校验通过”，不要声称已在 Obsidian 里渲染过。
   - 当前环境没有 Python/脚本执行能力时，跳过脚本校验，按 `references/obsidian-output.md` 人工逐条核对，并在交付说明写“未运行结构校验”。
   - 可选：如果写入了目标库且 Obsidian 正在运行，让用户在 Obsidian 中打开该笔记做最终目视检查（未实际预览时不要声称已目视验证）。

8. **交付**
   - **粘贴模式（默认）**：先一句说明（如“可直接复制到 Obsidian（TikZ 块需启用 TikZJax）：”），再给一个完整的 `markdown` fenced code block，内含全部可粘贴内容；框内不要混入解释。内容里有 TikZ/Mermaid 的三反引号代码块时，**外层围栏改用四反引号**（````markdown ... ````），否则外层代码块会在第一个 `tikz` 围栏处被提前截断。框后用简短列表写：
     - 需核对/估算项（`[?]`、按图近似的曲线、无标注的读数）；
     - 保留为附件的图及文件位置；
     - 运行环境要求（仅当用了 TikZ 而目标库可能没装 TikZJax）。
     没有任何注意事项时可以直接只给代码块和一句校验结果。
   - **落盘模式**：写 UTF-8 `.md`（保留目标文件原有换行风格）；附件实际写入并核对存在；最后报告文件路径、公式/图块数量、校验结果（`0 errors`）与待核对项。用户要预览内容时再附代码块，不把整份长文重复贴两遍。
   - 多张截图：可按 `## 截图 1` 分节输出，但不要截断公式或图块；所有部分都给全。

## Output contract

- 一份可直接粘贴或已落盘的 Obsidian Markdown：公式为 LaTeX（`$...$` / `$$...$$`），表格为 Markdown 表，函数/几何图为带 `document` 包裹的 `tikz` 块，流程/数据图为 `mermaid` 块（数据图另附数据表），保留原图的复杂插图用真实存在的附件 `![[...]]` 嵌入。
- 粘贴模式的外层 `markdown` 围栏必须比内容中最长的反引号串更长（内容含 `tikz`/`mermaid` 三反引号块时外层用四反引号），保证用户能一次复制完整内容。
- 不默认带 frontmatter；不翻译、不补解、不造图里没有的公式或数值；不确定处显式 `[?]` / “约”并在交付说明中列出。
- 结构校验 0 个 `FAIL`（能运行时还应 0 个 `WARN`）；没有脚本环境或无法做视觉预览时如实说明。

## Failure handling

- **模型/工具看不了图**：先尝试 `scripts/vision_bridge.py` 配置的 OpenAI 兼容视觉端点（云端或本地 Ollama）或 harness 自带视觉；都没有就停下说明缺什么，请用户换视觉模型/配置端点/提供 OCR 文本。不要从文件名猜内容。
- **视觉桥未配置或报错**：检查 `MATH_SHOT_VISION_MODEL` 是否填了视觉模型、`BASE_URL` 是否指向 OpenAI 兼容端点（本地 Ollama 用 `http://127.0.0.1:11434/v1`）、Key 是否只在环境变量里；不要把 Key 写进仓库、命令行、聊天或输出文件。HTTP 错误时读脚本 stderr 的状态码与响应片段。
- **公式/文字不清**：先裁剪放大再看；仍不清就写 `[?]` 并列入待核对；关键公式完全不可辨时请用户补图，不要默默省略或编造。
- **只有曲线没有表达式**：用 `plot[smooth] coordinates` 按图采样并明确说“按图近似重绘”，不虚构解析式或精确极值坐标。
- **TikZ 在 TikZJax 失败**：检查中文是否进入块内、是否用了 `\dfrac` 未载 `amsmath`、宏包是否在允许列表、是否漏 `document` 包裹；还不行就精简为基本图元，或将图裁成附件嵌入并说明。
- **Mermaid 解析不稳**：去掉样式/HTML/图标，给标签加引号，拆分过大的图；数据图保留数据表；仍不行改附件。
- **目标库没有 TikZJax**：说明依赖，给 SVG/PNG 附件方案或 Mermaid 替代；不要假装 TikZ 会原生渲染。
- **目标文件已存在**：不覆盖；读取后合并到合适位置，或只输出建议片段让用户粘贴。
- **隐私/本地限定**：用户说图片不能上传/必须离线时，不要用云端视觉接口或会上传临时 URL 的工具；改用本机视觉或本地视觉端点（如 Ollama），做不到就停下说明。

## Examples

### 例 1：公式页（节选）

输入：一张含定理 3.2 与分段函数求导的教材页截图。

输出节选：

```markdown
### 定理 3.2（导数与单调性）

设函数 $f(x)$ 在区间 $I$ 上可导。

(1) 若对任意 $x \in I$，有 $f'(x) > 0$，则 $f(x)$ 在 $I$ 上严格单调递增；

**证明** 任取 $x_{1}, x_{2} \in I$，且 $x_{1} < x_{2}$。由拉格朗日中值定理，存在 $\xi \in (x_{1}, x_{2})$，使得

$$
f(x_{2}) - f(x_{1}) = f'(\xi)\,(x_{2} - x_{1}). \tag{3.1}
$$

**例 3.4** 设

$$
f(x) =
\begin{cases}
x^{2}, & x \ge 0, \\
-x, & x < 0.
\end{cases}
$$
```

页眉“微积分讲义”和页脚页码被忽略；分段函数用 `cases`，编号用 `\tag{3.1}`。

### 例 2：函数图像

输入：一张标有 `y = x^3 - 3x`、极大值 `(-1,2)`、极小值 `(1,-2)` 的函数图像截图。

输出（图题与中文说明留在 TikZ 块外；块内代码已用本库 TikZJax 0.5.2 编译通过）：

````markdown
*图 3-1 函数 $y = x^{3} - 3x$ 的图像*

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

红点为极大值点 $(-1, 2)$ 与极小值点 $(1, -2)$，灰色虚线为对应的坐标轴辅助线。
````

交付说明：结构校验通过（0 errors）；TikZ 块需启用 TikZJax。

## 跨平台与 Windows (win32) 说明

- Windows PowerShell 5.1+ 用 `python`（或 `py -3`）；macOS/Linux 用 `python3`。不要假设 `node`、`python3` 或 `bash` 一定存在；`validate_obsidian_math.py` 与 `vision_bridge.py` 只用 Python 3 标准库，`prepare_crop.py` 另需 Pillow（`pip install pillow`，缺失时提示用户，不自动安装）。
- 以下命令假设当前目录在仓库根；技能位于其他目录时，把 `.agents/skills/math-screenshot-to-obsidian` 换成实际的 `<skill-root>`：

```powershell
# 结构校验（文件或标准输入）
python .agents/skills/math-screenshot-to-obsidian/scripts/validate_obsidian_math.py "D:\notes\out.md" --strict
Get-Content -Raw -Encoding UTF8 "D:\notes\out.md" | python .agents/skills/math-screenshot-to-obsidian/scripts/validate_obsidian_math.py - --strict

# 图像裁剪 / 放大
python .agents/skills/math-screenshot-to-obsidian/scripts/prepare_crop.py "D:\in\page.png" --info

# 通用视觉桥（先在本机设置 MATH_SHOT_VISION_* 环境变量，见 references/recognition-adapters.md）
python .agents/skills/math-screenshot-to-obsidian/scripts/vision_bridge.py --image "D:\in\page.png" --mode transcribe
```

- PowerShell 5.1 的 `Set-Content -Encoding UTF8` 会带 BOM；写文件优先用代理自己的写文件工具。校验器与视觉桥都能读 UTF-8 BOM。
- macOS/Linux 中等价地把 `python` 换成 `python3`，环境变量用 `export NAME=value`；路径含空格或中文时加引号。
- 本仓库在 `.agents/skills/math-screenshot-to-obsidian/` 保存完整规范；其他 harness 专用目录（若存在）只是 4–5 行的入口文件。把技能带到别的项目时，整体复制 `.agents/skills/math-screenshot-to-obsidian/` 即可，不依赖本仓库的其他文件。
