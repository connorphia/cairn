# profile：cairn（`D:\AIWorkSpace\cairn`）

匹配条件：目标 vault 的目录名是 `cairn`。
设置来源：`.obsidian/app.json`、`.obsidian/snippets/`，以及现有笔记的实际写法。

<!-- lint: callouts=figures,multi-column,theorem,proposition,lemma,corollary,definition,notation,construction,example,counterexample,conjecture,question,proof,remark; cjk-in-math=warn; h1=warn; brace-scripts=warn -->

## 语言与文风

- 简体中文正文，全角标点，引用词用「」；数学与标识符保持原文。
- 全角标点后接行内公式不加空格（“证明：$…$。”），库内现有笔记一律如此；截图里的句末标点照原图，库内公式后多写 `$。`。
- 不写 H1：标题即文件名。正文从 `##` 开始，常用骨架 `## 定义 / ## 定理 / ## 例子 / ## 证明`。
- 截图里的主标题照写进正文（`##`），不替用户起文件名，也不要因为“标题是文件名”就把截图的标题丢掉。
- 不主动加 frontmatter。用户要求时只加 `tags:`，块列表写法，每行一个 `  - 标签`，标签用中文概念名加类别（如 `初等函数`、`微积分定理`）。

## 公式

- 行内 `$…$`；行间 `$$` 独占行；编号用 `\tag{n}`，正文引用写成“式 $(1)$”。
- 微分写 `\mathrm{d}x`。
- 公式内不出现中文（`$…$` 内与 `\text{}` 内都算），中文说明写在公式外。这条来自库内原先的校验脚本（已删除），
  lint 里设为 warning；想要硬拦截，把上面 lint 指令里的 `cjk-in-math` 改成 `error`。
- 现有笔记没有用 `\boxed`、`\displaystyle`、`\dfrac` 的习惯，除非原图如此。

## Callout

- **截图里的定理 / 定义 / 推论**（用户 2026-12-25 指定）：不论有没有框，一律写成 `> [!info] **标签**` 块，正文每行以 `>　` 开头：

  ```md
  > [!info] **定理 2.3.2**
  >　设 $\{x_{n}\}$ 是无穷大量, 若当 $n > N_{0}$ 时, $|y_{n}| \ge \delta > 0$ 成立, 则 $\{x_{n} y_{n}\}$ 是无穷大量.
  ```

  例题保持加粗段落（`**例 2.2.4**　证明：…`）；证明没有框时照写成普通段落。
- 本库启用了两个 CSS 片段，另提供两套类型（`lint_md.py` 已登记），手写笔记或用户点名时可用：
  - `math-callouts.css`：语义类型。定义 → `[!definition]`；定理 / 引理 / 推理 / 命题 → `[!theorem]` `[!lemma]` `[!corollary]` `[!proposition]`；
    例 / 反例 → `[!example]` `[!counterexample]`；证明 → `[!proof]`（无框、结尾自动加 ∎）；备注 → `[!remark]`；
    记号 → `[!notation]`；猜想 / 问题 → `[!conjecture]` `[!question]`。
  - 现有微积分笔记也用 `[!important] 标题` 放定义、`[!note]` 放备注。
- 内置类型（`note`、`tip`、`warning`…）随时可用；上面 lint 指令里登记的只是额外的自定义类型。
- `[!proof]` 写成 `> [!proof] 证明`（标题里的“证明”会显示出来）；正文结尾不要再写 ■ 或 ∎，CSS 会自动补 ∎。原图末尾的 ■ 因此省略时，在“待核对”里说一句。
- 上下标一律加花括号（`x^{2}`、`x_{k}`、`a_{i_{j}}`），与本库现有笔记一致；lint 里设为 warning。
- 图文并排（`两栏.css`）：

```md
> [!multi-column]
>
>> [!note]
>> 左栏正文
>
>> [!note]
>> ![[图-a.svg]]
>>
>> 图注
```

- `[!multi-column]` 只用于“一段短文字 + 一张图”并排。一栏里有大段推导、行间公式、列表或代码时，不要硬塞进嵌套 Callout，
  按阅读顺序线性输出（左栏读完再读右栏）。
- 两张图并排：

```md
> [!figures]
>
>> [!note]
>> ![[图-a.svg]]
>
>> [!note]
>> ![[图-b.svg]]
```

## 图片与附件

`.obsidian/app.json`：`attachmentFolderPath: "附件"`，`useMarkdownLinks: false`。

- 一律 wikilink 嵌入：`![[名称.svg]]`、`![[名称.png]]`。不用 `![](...)`。
- 截图裁出的位图 → `附件/截图/`；重绘的数学图 → `附件/图/<学科>/`。
  学科目录以库里实际存在的为准（列出 `附件/图/` 的子目录来确认），不要猜。
- 图名用中文语义名，同一概念的多张图加 `-a`、`-b` 后缀（`罗尔定理-a.svg`）。
- 没有语义名的位图（装饰图、占位图）用所在小节名加 `-插图`；命名细则见 `references/figures.md`。
- SVG 样式同 `profiles/_default.md`（即本库现有图的样子：Times New Roman + 中文衬线、灰色坐标轴 `#8C8C8C`、绿色曲线 `#3E9B4F`、带 `<title>` / `<desc>`）。

## 插件

已装：TikZJax（可在 `$$` 内写 `\begin{tikzpicture}`）、Excalidraw、Linter、Dataview。
默认仍优先 SVG 附件；TikZ 只在用户要求时使用。

## 校验

`python "<skill>/scripts/lint_md.py" out.md --vault "D:\AIWorkSpace\cairn"`
（给出 `--vault` 后会自动套用本 profile。）
