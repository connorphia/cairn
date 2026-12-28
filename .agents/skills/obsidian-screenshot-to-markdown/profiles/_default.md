# profile：_default（没有匹配到具体库时使用）

<!-- lint: callouts=; cjk-in-math=warn; h1=off -->

## 先从库里读设置

用户给了 vault 路径时，先看 `<vault>/.obsidian/app.json`（没有就按下面的默认值）：

| 设置项 | 含义 | 对输出的影响 |
| --- | --- | --- |
| `useMarkdownLinks` | `false`（默认）用 wikilink；`true` 用 Markdown 链接 | 决定内部链接与嵌入的写法 |
| `attachmentFolderPath` | 附件目录 | 裁剪图、SVG 存到这里。值为 `/` 表示库根目录；以 `./` 开头表示“当前文件夹下的子目录”；没设置就存到库根目录 |

## 嵌入与链接

- wikilink 风格：`![[名称.png]]`、`![[名称.svg]]`、`[[笔记]]`。
- Markdown 风格：`![说明](附件/名称.png)`、`[笔记](笔记.md)`。

## 标题与 frontmatter

- 标题从 `##` 开始。
- 不主动加 frontmatter；用户要求时才加，标签放 `tags:`。

## Callout 映射

定理 / 定义 / 推论 → `[!info]`（不论有没有框），写成 `> [!info] **标签**` 块，正文每行以 `>　` 开头，见 `references/obsidian-syntax.md`；
要点 → `[!important]`；备注 → `[!note]`；技巧 → `[!tip]`；注意 / 警告 → `[!warning]`；
问题 → `[!question]`；摘要 → `[!abstract]`；引用 → `[!quote]`；例题不转 Callout。

## 公式

- 规则见 `references/math.md`。
- 公式里不放中文，中文说明写在公式外。

## 图

- 裁剪的位图：存入附件目录，文件名用 Obsidian 的默认格式 `Pasted image YYYYMMDDHHMMSS.png`，或用户给的语义名。
- 重绘的函数图像 / 几何图：SVG 附件，样式：

| 元素 | 规格 |
| --- | --- |
| 根元素 | `<svg xmlns="http://www.w3.org/2000/svg" width="…" height="…" viewBox="0 0 W H" role="img" aria-labelledby="t d">` |
| 无障碍 | `<title id="t">标题</title>`、`<desc id="d">一句话描述</desc>` |
| 字体 | `font-family="'Times New Roman', 'Noto Serif CJK SC', 'Songti SC', 'SimSun', serif"` |
| 坐标轴、刻度、辅助线 | `#8C8C8C`，轴线宽 1.8，辅助线 `stroke-dasharray="8 6"` |
| 曲线 | `#3E9B4F`，线宽 3.2 |
| 强调线、切线 | `#555`，线宽 2.4；原图另外着色的关键点、虚线、标注沿用原图的颜色 |
| 文字 | 坐标轴名、刻度数字用 `#8C8C8C`；曲线标签、图内说明用 `#555`；坐标轴名 24px，曲线标签 22px，刻度 20px；变量 `font-style="italic"` |

SVG 骨架：

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="660" height="345" viewBox="0 0 660 345" role="img" aria-labelledby="t d">
  <title id="t">图题</title>
  <desc id="d">一句话描述这张图说明了什么。</desc>
  <g font-family="'Times New Roman', 'Noto Serif CJK SC', 'Songti SC', 'SimSun', serif">
    <line x1="80" y1="300" x2="625" y2="300" stroke="#8C8C8C" stroke-width="1.8"/>
    <path d="M625 300 l-9 -4 v8 z" fill="#8C8C8C"/>
    <text x="632" y="305" font-size="24" fill="#8C8C8C" font-style="italic">x</text>
  </g>
</svg>
```

## 校验

`python "<skill>/scripts/lint_md.py" out.md --vault "<vault路径>"`。
