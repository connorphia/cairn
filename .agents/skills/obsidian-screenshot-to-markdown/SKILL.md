---
name: obsidian-screenshot-to-markdown
description: Convert a screenshot, photo or scan (text, layout, math formulas, tables, charts, diagrams, images) into precise Obsidian Markdown and deliver it as one copy-paste block. Use when a user shares or mentions a screenshot, 截图, 图片 or 照片 and wants it recognized (识别), transcribed, OCR'd or converted to Markdown / Obsidian notes — formulas to LaTeX, tables, charts to Mermaid or SVG, boxes to callouts.
license: MIT
compatibility: Needs an image-capable model. Optional helper scripts need Python 3.9+; only the image helpers (zoom, tile, crop) need Pillow.
metadata:
  category: obsidian
  version: "1.0"
---

# 截图 → Obsidian Markdown

把一张（或一组）截图、照片、扫描件转成**可直接粘贴进 Obsidian 的 Markdown 源码**，交付为一个粘贴块。
“精准”靠的不是一眼扫过凭印象转写，而是：先看全局分区，再逐区放大精读，最后用脚本校验结构。

## 能力映射（与 harness 无关）

| 需要的能力 | 怎么做 |
| --- | --- |
| 看图 | 用你所在 harness 的读图能力（读文件工具、图片附件、多模态输入均可） |
| 跑脚本 | 任一 shell 工具：`python "<skill>/scripts/xxx.py" …`。`<skill>` 指本 SKILL.md 所在目录，路径含空格或中文要加引号 |
| 存文件 | 文件写入工具，或让脚本输出到指定路径 |

`<skill>` 目录里有什么就用什么：它可能是一个指向技能库的链接，但那和技能库是同一份文件，不要去别处找“另一份副本”。

脚本是放大镜和尺子，不是必需品：没有 Python 时跳过脚本步骤，按下面的“降级流程”做。
**看不到图就不要臆造内容**——直接告诉用户需要换用支持视觉的模型或会话。

## 流程

```
取图 → 体检 → 版面分区 → 分区精读 → 组装 → 校验 → 交付
```

小而简单的截图（一两段文字、没有公式和表格）可以省去分区与切图，直接转写，但**校验与交付格式不能省**。

### 1. 取图与体检

- 图片是文件路径 → 直接读；在剪贴板里 → 先 `scripts/img.py clip --out shot.png` 存成文件；聊天附件 → 已可见，直接读。
- `scripts/img.py info <图片>` 看尺寸。长边超过约 1600 px 时模型多半会降采样，小字号和上下标会糊掉，走“大图”分支；
  长边不足 800 px 时先 `scripts/img.py upscale <图片> --factor 2`。

### 2. 版面分区：先看全局，不急着转写

整图读一遍，只做一件事——列出**分区图**。它是工作笔记，写进工作目录（见本节末尾，如 `<工作目录>/shot.regions.json`），不要放进给用户的回复。

```json
{
  "image": "shot.png", "size": [1920, 1080],
  "regions": [
    {"id": "r1", "type": "heading",         "box": [120, 60, 900, 110],   "conf": 0.98, "note": "二级标题"},
    {"id": "r2", "type": "paragraph",       "box": [120, 130, 1800, 260], "conf": 0.95},
    {"id": "r3", "type": "formula-display", "box": [400, 280, 1400, 420], "conf": 0.80, "note": "多行推导，需放大"},
    {"id": "r4", "type": "table",           "box": [120, 440, 1800, 700], "conf": 0.90},
    {"id": "r5", "type": "figure-diagram",  "box": [600, 720, 1320, 1040],"conf": 0.70}
  ],
  "reading_order": ["r1", "r2", "r3", "r4", "r5"],
  "drop": ["浏览器地址栏", "鼠标光标"]
}
```

- `type` 取值：`heading / paragraph / list / table / formula-display / code / callout-box / figure-photo / figure-diagram / chart / footnote / caption / page-chrome`。
- `box` 是像素 `[x0, y0, x1, y1]`，宁可放大一圈、不要切掉内容。坐标拿不准就先 `scripts/img.py grid <图片> --out grid.png`，在带坐标网格的副本上读数。
- 大图：`scripts/img.py tile <图片> --n 3` 切成带重叠的横条后逐条读；重叠处的内容只取一次。
- 中间产物（网格图、切片、裁剪图、分区图、组装出的 Markdown）集中放在一个**工作目录**：系统临时目录下的
  `obsidian-screenshot-to-markdown/<原图名>/`。脚本不指定输出位置、或 `--out` 只给文件名（`--out r3.png`）时都写到这里，
  JSON 输出里的 `out` 就是实际路径。
- **不要往当前目录写任何中间文件**——harness 的当前目录通常就是笔记库根目录，文件一落进去就被 Obsidian 当附件索引；
  更不要在原图旁边生成文件——原图可能就在笔记库的附件目录里。
- 双栏、环绕图之类的版面，`reading_order` 要写清楚，这是最容易被读乱的地方。
- `page-chrome`（页码、页眉页脚、页面分界线、扫描噪点）不转写。一句话被分页截成两段时按阅读顺序接回去，不保留分页造成的空隙；
  被截图边缘裁掉一半的字符照常转写，并列入“待核对”。

### 3. 分区精读

按 `reading_order` 逐区转写，三条铁律：

- **密集区先放大再读**。公式、表格、带上下标的段落，用 `scripts/img.py crop <图片> --box x0,y0,x1,y1 --factor 2 --out r3.png` 裁出来放大后再读，以放大图为准。
- **忠实优先**。保留原文的措辞、语序、标点与编号；不润色、不翻译、不补全原文没有的内容。输出语言跟随原图。
- **认不出就占位**。实在认不出的字符写 `〔?〕`，并在交付时列入“待核对”；不要猜一个像样的。

每种类型有自己的规则文件，**遇到才读**，一次只读需要的那份：

| 区类型 | 先读 |
| --- | --- |
| 公式、数学符号 | `references/math.md` |
| 表格 | `references/tables.md` |
| 图表、流程图、几何图、照片、插画 | `references/figures.md` |
| Callout、列表、脚注、转义、公式块摆放 | `references/obsidian-syntax.md` |

### 4. 组装成 Obsidian Markdown

先定**目标库约定（profile）**，它决定嵌入语法、附件路径、Callout 映射、标题层级：

- 用户给了 vault 路径 → 找 `profiles/<vault目录名>.md`，存在就按它；
- 没给路径或没有对应文件 → 读 `profiles/_default.md`。

默认映射（profile 可以覆盖）：

| 截图里的元素 | Obsidian 形式 |
| --- | --- |
| 定理 / 定义 / 推论（不论原图有没有框） | Callout：`> [!info] **定理 2.3.2**`，正文每行以 `>　` 开头；写法见 `references/obsidian-syntax.md` |
| 带框 / 带底色的提示、注意、警告 | Callout：`[!note]`、`[!tip]`、`[!warning]` |
| 例题及其他加粗行内标签 | 加粗段落 `**例 2.2.4**　证明：…`，不转 Callout |
| 行内公式 | `$…$` |
| 行间公式 | `$$` 与 `$$` 各自独占一行；多行用 `aligned`；编号用 `\tag{n}` |
| 表格 | 管道表格；合并单元格的处理见 `references/tables.md` |
| 流程图 / 思维导图 / 时间线 / 时序图 / 状态图 | ` ```mermaid ` 代码块 |
| 柱状 / 折线 / 饼图等数据图 | 数据表（数值注明是估算），简单图可再配一个 Mermaid |
| 函数图像 / 几何图 | SVG 附件（或 profile 指定的 TikZ），不贴位图 |
| 照片 / 插画 / 无法重绘的图 | `scripts/img.py crop` 裁出，存入 profile 指定的附件目录，`![[名称.png]]` 嵌入 |
| 章节标题（“第三章 …”“3.1 …”） | 从 `##` 开始（H1 留给文件名），层级按截图里的视觉层级对应；截图里的主标题照写，文件名由用户决定 |
| 图题、表题（“图 3-1 …”“表 2 …”） | **不是标题**：加粗的一行，放在图或表格的上方 |
| 列表、引用、代码、脚注 | `-` / `1.` 列表；普通引用用 `>`；带语言标签的围栏代码；`[^1]` 脚注 |
| 浏览器界面、光标、水印等杂物 | 不写入 |

图和图表怎么分类、哪些重绘哪些裁剪，全在 `references/figures.md`。

### 5. 校验（交付前必做）

1. 把组装好的 Markdown 写进工作目录的 `out.md`，运行
   `python "<skill>/scripts/lint_md.py" out.md --vault "<vault路径>"`。
   给出 `--vault` 时会自动套用与库目录同名的 profile；没有库路径但用户说明了目标约定时，手动加 `--profile <名称>`。
   附件放在工作目录时用 `--vault "<附件所在目录>" --profile <名称>`：既按库约定校验，又能查嵌入的文件是否真的存在。
   **有 error 必须修到 0**；warning 逐条判断。
2. 对照 `references/checklist.md` 回看原图。最容易丢的是：负号、导数撇号、上下标的上下标、单位、表格表头、图例、脚注标记、句末标点、编号。
3. 分区图里每个 `regions[*]` 都要能在输出里找到对应内容；`drop` 里的东西不得出现。

### 6. 交付

固定格式：**一行摘要 + 一个粘贴块 + 待核对清单**。

- 粘贴块用 ` ```md ` 围栏包住**完整可粘贴内容**，块内不夹说明文字。内容本身含 ``` 时，外层改用更长的围栏（` ````md `）。
- 摘要写清识别到什么、图是怎么处理的，例如：`识别：标题 1、段落 4、行间公式 3、表格 1、函数图像 1（已重绘为 SVG）`。
- 没有待核对项就不写这一节。
- 附件（裁剪图、SVG）没能存进目标库时，在摘要里写明文件现在在哪里、应该放到库里的哪个目录——`![[名称.svg]]` 本身不带路径。
- 用户要求时再做：`scripts/clipboard.py put-file out.md` 写入系统剪贴板；或写入 vault 笔记并回 `[[笔记名]]` 链接。
- 提醒用户：粘贴时用代码块的复制按钮，或在 Obsidian 里按 Ctrl/⌘+Shift+V 粘贴为纯文本——否则编辑器可能把它再包一层代码块。

## 降级流程

| 情况 | 做法 |
| --- | --- |
| 能看图 + 能跑脚本 | 完整流程 |
| 能看图，不能跑脚本 | 跳过 grid / tile / crop：同一张图分多次读，每次只盯一个区域（“这次只看左上四分之一”）；用 `references/checklist.md` 人工替代 lint |
| 看不到图 | 明确告知用户当前模型或会话不支持读图，请换用支持视觉的会话；不要根据文件名或上下文编造 |

## 多张图

按用户给的顺序处理。同一页被截成多张时，先各出分区图，再按阅读顺序拼成一份输出，接缝处不要重复。

## 示例（节选）

输入：一张教材截图，含一个“定义”框和一条编号公式。

````text
识别：标题 1、定义框 1、行间公式 2（其中 1 条带编号 (1)）

```md
## 导数

> [!info] **定义 1　导数的定义**
>　函数 $f(x)$ 关于变量 $x$ 的导数是函数 $f'$，它在 $x$ 的值为
> $$
> f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h} \tag{1}
> $$
>　只要极限存在。
```

⚠ 待核对
- $f'$ 的撇号在原图较淡，请确认
````

测试样例与迭代记录在 `evals/`。
