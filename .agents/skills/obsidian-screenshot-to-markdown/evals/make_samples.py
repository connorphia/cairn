#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_samples.py —— 离线生成“截图 → Obsidian Markdown”技能的合成测试样例。

每个样例三件套，存放在本脚本同级的 samples/synthetic/ 下：
  NN-名称.png            用无头浏览器把页面截成的图（识别时的输入）
  NN-名称.expected.md    理想输出（Obsidian Markdown，按 cairn profile）
  src/NN-名称.html       页面源文件（人眼核对用）

依赖：pandoc（把 LaTeX 公式转成 MathML）和一个 Chromium 系浏览器（Edge 或 Chrome）。
生成好的样例已随技能保存；只有修改样例时才需要重新运行本脚本。

用法：python make_samples.py [--only 名称片段]
"""
from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = Path(__file__).resolve().parent
OUT = HERE / "samples" / "synthetic"
SRC = OUT / "src"

CSS = """
body { margin: 0; background: #fff; color: #111; font-family: "Times New Roman", "SimSun", serif;
       font-size: 20px; line-height: 1.75; counter-reset: eq; }
main { padding: 48px 64px; max-width: 980px; }
h1 { font-size: 30px; font-weight: 700; margin: 0 0 24px; }
h2 { font-size: 24px; font-weight: 700; margin: 28px 0 12px; }
.math-display { display: block; text-align: center; margin: 14px 0; }
.def, .thm, .proof, .remark, .tip { padding: 10px 18px; margin: 16px 0; border-radius: 3px; }
.def { border-left: 4px solid #2f6db3; background: #eef4fb; }
.thm { border-left: 4px solid #b83232; background: #fbeeec; }
.proof { border-left: 2px solid #999; }
.remark { background: #fff8e1; border: 1px solid #e6d9a8; }
.tip { border-left: 4px solid #2e8b57; background: #eef8f1; }
.tagged { position: relative; display: flex; justify-content: center; align-items: center; counter-increment: eq; }
.tagged .math-display { flex: 1; }
.tagged::after { content: "(" counter(eq) ")"; position: absolute; right: 0; }
table { border-collapse: collapse; margin: 12px auto; font-size: 20px; }
th, td { border: 1px solid #555; padding: 6px 16px; text-align: left; }
th { background: #f0f0f0; text-align: center; }
td[style*="right"], th[style*="right"] { text-align: right; }
.cap { text-align: center; font-weight: 600; margin-bottom: 4px; }
.note { font-size: 17px; color: #333; }
sup { font-size: 70%; }
pre { background: #f6f6f6; border: 1px solid #ddd; padding: 10px 14px;
      font-family: Consolas, "Courier New", monospace; font-size: 17px; line-height: 1.5; }
blockquote { border-left: 3px solid #999; margin: 12px 0; padding: 2px 16px; color: #333; }
.two-col { column-count: 2; column-gap: 44px; }
.footnotes { font-size: 16px; border-top: 1px solid #999; margin-top: 28px; padding-top: 8px; }
.photo { display: block; width: 320px; height: 200px; margin: 10px auto; border: 1px solid #777;
         background: linear-gradient(135deg, #6aa6e8, #e8d06a 55%, #3b6f45); }
.small { font-size: 13px; line-height: 1.6; }
.small math { font-size: 13px; }
"""

PAGE = "<!doctype html>\n<html lang=\"zh-CN\"><head><meta charset=\"utf-8\"><style>%s</style></head>\n<body><main>%s</main></body></html>\n"


def find_browser() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidates:
        if Path(c).is_file():
            return c
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    sys.exit("找不到 Chromium 系浏览器（Edge / Chrome），无法生成样例截图。")


def to_html_fragment(md: str) -> str:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        sys.exit("找不到 pandoc（公式转 MathML 需要），无法生成样例。")
    r = subprocess.run([pandoc, "-f", "markdown", "-t", "html", "--math-method=mathml"],
                       input=md, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout


def screenshot(browser: str, html_path: Path, png_path: Path, size) -> None:
    if png_path.exists():
        png_path.unlink()
    cmd = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           "--force-device-scale-factor=1", f"--window-size={size[0]},{size[1]}",
           f"--screenshot={png_path}", html_path.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    # Windows 上启动器会立刻返回，截图由子进程异步写出：等文件出现并且写完
    deadline, last = time.time() + 90, -1
    while time.time() < deadline:
        size_now = png_path.stat().st_size if png_path.exists() else -1
        if size_now > 0 and size_now == last:
            return
        last = size_now
        time.sleep(0.5)
    raise RuntimeError(f"截图失败：{r.stderr[-400:]}")


# ---------------------------------------------------------------- 样例内容

SAMPLES = {}

SAMPLES["01-formulas"] = dict(
    title="教材页：定义框、定理框、带编号的行间公式、多行推导",
    size=(1100, 1480),
    md="""# 第三章　导数与微分

## 3.1　导数的定义

函数 $f(x)$ 关于变量 $x$ 的导数是函数 $f'$，它在 $x$ 的值为

<div class="tagged">

$$f'(x) = \\lim_{h \\to 0} \\frac{f(x+h) - f(x)}{h}$$

</div>

只要极限存在。记 $h = \\Delta x$，由 $\\Delta y = f(x + \\Delta x) - f(x)$，上式也可以写成

<div class="tagged">

$$f'(x) = \\lim_{\\Delta x \\to 0} \\frac{\\Delta y}{\\Delta x} = \\frac{\\mathrm{d}y}{\\mathrm{d}x}$$

</div>

<div class="def">

**定义 3.1**　若 $f'(x_0)$ 存在，则称 $f$ 在点 $x_0$ 处**可微**；若 $f'(x)$ 在区间 $I$ 上每一点都存在，则称 $f$ 在 $I$ 上可微。

</div>

<div class="thm">

**定理 3.2（链式法则）**　设 $u = g(x)$ 在点 $x$ 可导，$y = f(u)$ 在对应点 $u$ 可导，则复合函数 $y = f(g(x))$ 在点 $x$ 可导，且

<div class="tagged">

$$\\frac{\\mathrm{d}y}{\\mathrm{d}x} = \\frac{\\mathrm{d}y}{\\mathrm{d}u} \\cdot \\frac{\\mathrm{d}u}{\\mathrm{d}x}$$

</div>

</div>

<div class="proof">

**证明**　给 $x$ 以增量 $\\Delta x$，则 $u$ 取得增量 $\\Delta u$，从而 $y$ 取得增量 $\\Delta y$。当 $\\Delta u \\ne 0$ 时，

$$\\begin{aligned}
\\frac{\\Delta y}{\\Delta x} &= \\frac{\\Delta y}{\\Delta u} \\cdot \\frac{\\Delta u}{\\Delta x} \\\\
&= f'(u) \\, g'(x)
\\end{aligned}$$

令 $\\Delta x \\to 0$，即得所证。$\\blacksquare$

</div>

<div class="remark">

**注意**　$\\dfrac{\\mathrm{d}y}{\\mathrm{d}x}$ 是一个整体记号，不能理解为 $\\mathrm{d}y$ 与 $\\mathrm{d}x$ 之商。

</div>
""",
    expected="""## 导数与微分

### 3.1 导数的定义

函数 $f(x)$ 关于变量 $x$ 的导数是函数 $f'$，它在 $x$ 的值为

$$
f'(x) = \\lim_{h \\to 0} \\frac{f(x+h) - f(x)}{h} \\tag{1}
$$

只要极限存在。记 $h = \\Delta x$，由 $\\Delta y = f(x + \\Delta x) - f(x)$，上式也可以写成

$$
f'(x) = \\lim_{\\Delta x \\to 0} \\frac{\\Delta y}{\\Delta x} = \\frac{\\mathrm{d}y}{\\mathrm{d}x} \\tag{2}
$$

> [!info] **定义 3.1**
>　若 $f'(x_{0})$ 存在，则称 $f$ 在点 $x_{0}$ 处**可微**；若 $f'(x)$ 在区间 $I$ 上每一点都存在，则称 $f$ 在 $I$ 上可微。

> [!info] **定理 3.2（链式法则）**
>　设 $u = g(x)$ 在点 $x$ 可导，$y = f(u)$ 在对应点 $u$ 可导，则复合函数 $y = f(g(x))$ 在点 $x$ 可导，且
> $$
> \\frac{\\mathrm{d}y}{\\mathrm{d}x} = \\frac{\\mathrm{d}y}{\\mathrm{d}u} \\cdot \\frac{\\mathrm{d}u}{\\mathrm{d}x} \\tag{3}
> $$

> [!proof] 证明
> 给 $x$ 以增量 $\\Delta x$，则 $u$ 取得增量 $\\Delta u$，从而 $y$ 取得增量 $\\Delta y$。当 $\\Delta u \\ne 0$ 时，
> $$
> \\begin{aligned}
> \\frac{\\Delta y}{\\Delta x} &= \\frac{\\Delta y}{\\Delta u} \\cdot \\frac{\\Delta u}{\\Delta x} \\\\
> &= f'(u) \\, g'(x)
> \\end{aligned}
> $$
> 令 $\\Delta x \\to 0$，即得所证。

> [!remark] 注意
> $\\dfrac{\\mathrm{d}y}{\\mathrm{d}x}$ 是一个整体记号，不能理解为 $\\mathrm{d}y$ 与 $\\mathrm{d}x$ 之商。
""",
)

SAMPLES["02-table"] = dict(
    title="表格页：合并表头、单元格内公式、右对齐数字、脚注标记",
    size=(1100, 1000),
    md="""<p class="cap"><strong>表 1</strong>　基本初等函数的导数公式</p>

<table>
<thead>
<tr><th rowspan="2">函数</th><th colspan="2">导数</th></tr>
<tr><th>$f'(x)$</th><th>成立条件</th></tr>
</thead>
<tbody>
<tr><td>$x^{n}$</td><td>$n x^{n-1}$</td><td>$n \\in \\mathbb{R}$</td></tr>
<tr><td>$a^{x}$</td><td>$a^{x} \\ln a$</td><td>$a > 0$，$a \\ne 1$</td></tr>
<tr><td>$\\log_{a} x$</td><td>$\\dfrac{1}{x \\ln a}$</td><td>$x > 0$<sup class="fn">[*]</sup></td></tr>
<tr><td>$\\sin x$</td><td>$\\cos x$</td><td></td></tr>
<tr><td>$\\arctan x$</td><td>$\\dfrac{1}{1 + x^{2}}$</td><td></td></tr>
</tbody>
</table>

<p class="note">注：对数函数的导数公式要求底数 $a > 0$ 且 $a \\ne 1$<sup class="fn">[*]</sup>。</p>

<p class="cap"><strong>表 2</strong>　复合梯形公式计算 $\\int_{0}^{1} \\frac{4}{1 + x^{2}} \\, \\mathrm{d}x$ 的误差</p>

| $n$ | $T_{n}$ | $\\lvert E_{n} \\rvert$ |
| ---: | ---: | ---: |
| 8 | 3.138989 | 2.7041e-3 |
| 16 | 3.140942 | 6.5112e-4 |
| 32 | 3.141423 | 1.6996e-4 |
| 64 | 3.141593 | 3.5901e-6 |
""",
    expected="""**表 1　基本初等函数的导数公式**

| 函数 | 导数 $f'(x)$ | 成立条件 |
| --- | --- | --- |
| $x^{n}$ | $n x^{n-1}$ | $n \\in \\mathbb{R}$ |
| $a^{x}$ | $a^{x} \\ln a$ | $a > 0$，$a \\ne 1$ |
| $\\log_{a} x$ | $\\dfrac{1}{x \\ln a}$ | $x > 0$[^1] |
| $\\sin x$ | $\\cos x$ | |
| $\\arctan x$ | $\\dfrac{1}{1 + x^{2}}$ | |

注：对数函数的导数公式要求底数 $a > 0$ 且 $a \\ne 1$[^1]。

[^1]: 原图中带 [*] 标记；对应的附加条件是 $x > 0$。

**表 2　复合梯形公式计算 $\\int_{0}^{1} \\frac{4}{1 + x^{2}} \\, \\mathrm{d}x$ 的误差**

| $n$ | $T_{n}$ | $\\lvert E_{n} \\rvert$ |
| ---: | ---: | ---: |
| 8 | 3.138989 | 2.7041e-3 |
| 16 | 3.140942 | 6.5112e-4 |
| 32 | 3.141423 | 1.6996e-4 |
| 64 | 3.141593 | 3.5901e-6 |
""",
)


def sine_svg() -> str:
    x0, x1, y0, scale = 80, 720, 230, 170   # x 轴像素范围、y=0 的像素行、纵向比例
    k = (x1 - x0) / (2 * math.pi)
    pts = " ".join(f"{x0 + k * t:.1f},{y0 - scale * math.sin(t):.1f}"
                   for t in [i * math.pi / 48 for i in range(97)])
    ticks = "".join(
        f'<line x1="{x0 + k * v:.1f}" y1="{y0 - 5}" x2="{x0 + k * v:.1f}" y2="{y0 + 5}" stroke="#333"/>'
        f'<text x="{x0 + k * v:.1f}" y="{y0 + 26}" font-size="17" text-anchor="middle">{lab}</text>'
        for v, lab in ((math.pi / 2, "π/2"), (math.pi, "π"), (3 * math.pi / 2, "3π/2"), (2 * math.pi, "2π")))
    px, py = x0 + k * math.pi / 2, y0 - scale
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="760" height="446" viewBox="0 0 760 446"
     style="display:block;margin:12px auto" font-family="Times New Roman, SimSun, serif">
  <line x1="{x0 - 30}" y1="{y0}" x2="735" y2="{y0}" stroke="#333" stroke-width="1.6"/>
  <path d="M735 {y0} l-10 -4.5 v9 z" fill="#333"/>
  <line x1="{x0}" y1="{y0 + scale + 26}" x2="{x0}" y2="28" stroke="#333" stroke-width="1.6"/>
  <path d="M{x0} 28 l-4.5 10 h9 z" fill="#333"/>
  <text x="742" y="{y0 + 6}" font-size="20" font-style="italic">x</text>
  <text x="{x0}" y="20" font-size="20" font-style="italic" text-anchor="middle">y</text>
  <text x="{x0 - 14}" y="{y0 + 20}" font-size="17" text-anchor="end">O</text>
  {ticks}
  <line x1="{x0 - 7}" y1="{py}" x2="{x0 + 7}" y2="{py}" stroke="#333"/>
  <text x="{x0 - 14}" y="{py + 6}" font-size="17" text-anchor="end">1</text>
  <line x1="{x0 - 7}" y1="{y0 + scale}" x2="{x0 + 7}" y2="{y0 + scale}" stroke="#333"/>
  <text x="{x0 - 14}" y="{y0 + scale + 6}" font-size="17" text-anchor="end">-1</text>
  <polyline points="{pts}" fill="none" stroke="#1f7a3a" stroke-width="2.6"/>
  <line x1="{px:.1f}" y1="{y0}" x2="{px:.1f}" y2="{py}" stroke="#b03a2e" stroke-dasharray="7 5"/>
  <circle cx="{px:.1f}" cy="{py}" r="4.5" fill="#b03a2e"/>
  <text x="{px + 12:.1f}" y="{py - 10}" font-size="18" fill="#b03a2e">(π/2, 1)</text>
  <text x="{x0 + k * 4.0:.1f}" y="{y0 + scale * 0.62:.1f}" font-size="20" font-style="italic">y = sin x</text>
</svg>"""


SAMPLES["03-function-graph"] = dict(
    title="函数图像：坐标轴、刻度、曲线、虚线与标注",
    size=(1000, 760),
    md="""<p class="cap"><strong>图 3-1</strong>　$y = \\sin x$ 在 $[0, 2\\pi]$ 上的图像</p>

""" + sine_svg() + """

<p>函数 $y = \\sin x$ 在 $x = \\frac{\\pi}{2}$ 处取得最大值 $1$，在 $x = \\frac{3\\pi}{2}$ 处取得最小值 $-1$；图像关于点 $(\\pi, 0)$ 中心对称。</p>
""",
    expected="""**图 3-1　$y = \\sin x$ 在 $[0, 2\\pi]$ 上的图像**

![[正弦函数-a.svg]]

$y = \\sin x$ 在 $x = \\frac{\\pi}{2}$ 处取得最大值 $1$，在 $x = \\frac{3\\pi}{2}$ 处取得最小值 $-1$；图像关于点 $(\\pi, 0)$ 中心对称。

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="760" height="446" viewBox="0 0 760 446" role="img" aria-labelledby="t d">
  <title id="t">正弦函数 a：y = sin x 在 [0, 2π] 上的图像</title>
  <desc id="d">一条正弦曲线，在 π/2 处取得最大值 1（红色虚线标出），在 3π/2 处取得最小值 -1，关于 (π, 0) 中心对称。</desc>
  <g font-family="'Times New Roman', 'Noto Serif CJK SC', 'Songti SC', 'SimSun', serif">
    <!-- 坐标轴 -->
    <line x1="50" y1="230" x2="735" y2="230" stroke="#8C8C8C" stroke-width="1.8"/>
    <path d="M735 230 l-10 -4.5 v9 z" fill="#8C8C8C"/>
    <line x1="80" y1="300" x2="80" y2="28" stroke="#8C8C8C" stroke-width="1.8"/>
    <path d="M80 28 l-4.5 10 h9 z" fill="#8C8C8C"/>
    <text x="742" y="236" font-size="20" fill="#8C8C8C" font-style="italic">x</text>
    <text x="80" y="20" font-size="20" fill="#8C8C8C" font-style="italic" text-anchor="middle">y</text>
    <!-- 刻度、±1、虚线、最高点、曲线（由采样点连成的折线） -->
    <polyline points="…" fill="none" stroke="#3E9B4F" stroke-width="3.2"/>
    <text x="…" y="…" font-size="20" font-style="italic">y = sin x</text>
  </g>
</svg>
```

（SVG 存为 `附件/图/数学分析/正弦函数-a.svg`；上面只示意结构，实际文件的折线点由采样计算得出。）
""",
)


def flow_svg() -> str:
    def box(x, y, w, h, text, extra=""):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#eef4fb" stroke="#2f6db3" '
                f'stroke-width="1.6"{extra}/><text x="{x + w / 2}" y="{y + h / 2 + 6}" font-size="18" '
                f'text-anchor="middle">{text}</text>')

    def arrow(x1, y1, x2, y2, label=""):
        lab = (f'<text x="{(x1 + x2) / 2 + 10:.0f}" y="{(y1 + y2) / 2 + 5:.0f}" font-size="16">{label}</text>'
               if label else "")
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#333" stroke-width="1.6" marker-end="url(#arr)"/>{lab}'

    cx, w, h = 470, 190, 50
    ys = [30, 125, 220, 325, 440, 540]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="820" height="620" viewBox="0 0 820 620"
     style="display:block;margin:12px auto" font-family="Times New Roman, SimSun, serif">
  <defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
    <path d="M0 0 L10 5 L0 10 z" fill="#333"/></marker></defs>
  {box(cx - w / 2, ys[0], w, h, "观察客观现象", ' rx="25"')}
  {box(cx - w / 2, ys[1], w, h, "提出研究问题")}
  {box(cx - w / 2, ys[2], w, h, "建立数学模型")}
  <polygon points="{cx},{ys[3]} 720,{ys[3] + 50} {cx},{ys[3] + 100} 220,{ys[3] + 50}" fill="#fff8e1" stroke="#b8860b" stroke-width="1.6"/>
  <text x="{cx}" y="{ys[3] + 56}" font-size="18" text-anchor="middle">模型与数据吻合？</text>
  {box(40, ys[2], 150, h, "修正模型")}
  {box(cx - w / 2, ys[4], w, h, "证明与解释")}
  {box(cx - w / 2, ys[5], w, h, "得出结论", ' rx="25" fill="#eef8f1" stroke="#2e8b57"')}
  {arrow(cx, ys[0] + h, cx, ys[1])}
  {arrow(cx, ys[1] + h, cx, ys[2])}
  {arrow(cx, ys[2] + h, cx, ys[3])}
  {arrow(220, ys[3] + 50, 115, ys[2] + h, "否")}
  {arrow(190, ys[2] + h / 2, cx - w / 2, ys[2] + h / 2)}
  {arrow(cx, ys[3] + 100, cx, ys[4], "是")}
  {arrow(cx, ys[4] + h, cx, ys[5])}
</svg>"""


SAMPLES["04-flowchart"] = dict(
    title="流程图：分支判断、回路、起止框",
    size=(1000, 880),
    md="""<p class="cap"><strong>图 2-1</strong>　数学建模的基本流程</p>

""" + flow_svg(),
    expected="""**图 2-1　数学建模的基本流程**

```mermaid
flowchart TD
  A(["观察客观现象"]) --> B["提出研究问题"]
  B --> C["建立数学模型"]
  C --> D{"模型与数据吻合？"}
  D -->|"否"| E["修正模型"]
  E --> C
  D -->|"是"| F["证明与解释"]
  F --> G(["得出结论"])
```
""",
)

SAMPLES["05-mixed-layout"] = dict(
    title="多栏混合排版：双栏、脚注、代码块、列表、引用、照片",
    size=(1100, 1500),
    md="""# 数值积分

## 2.1　梯形公式

<div class="two-col">

定积分 $\\int_{a}^{b} f(x) \\, \\mathrm{d}x$ 的近似计算最常用的是梯形公式<sup class="fn">[1]</sup>。把 $[a, b]$ 分成 $n$ 等份，分点为

$$x_{k} = a + k h, \\quad h = \\frac{b - a}{n}, \\quad k = 0, 1, \\ldots, n$$

在每个小区间上用直线代替曲线，得到复合梯形公式

$$T_{n} = \\frac{h}{2}\\left[f(a) + 2\\sum_{k=1}^{n-1} f(x_{k}) + f(b)\\right]$$

它的误差为 $E_{n} = -\\dfrac{(b - a) h^{2}}{12} f''(\\xi)$，其中 $\\xi \\in (a, b)$<sup class="fn">[2]</sup>。

**实现要点：**

- 分点要等距，$h$ 的计算先于循环
- 累加时端点的权重是 $1$，内点的权重是 $2$
- 结果乘以 $\\dfrac{h}{2}$

> 梯形公式对一次多项式精确成立，对二次多项式已有误差。

<img class="photo" alt="示意图" src="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="/>

<pre><code>def trapezoid(f, a, b, n):
    h = (b - a) / n
    s = 0.5 * (f(a) + f(b))
    for k in range(1, n):
        s += f(a + k * h)
    return s * h</code></pre>

</div>

<div class="footnotes">

[1] 也叫梯形法则（trapezoidal rule）。　[2] 该式要求 $f''$ 在 $[a, b]$ 上连续。

</div>
""",
    expected="""## 梯形公式

定积分 $\\int_{a}^{b} f(x) \\, \\mathrm{d}x$ 的近似计算最常用的是梯形公式[^1]。把 $[a, b]$ 分成 $n$ 等份，分点为

$$
x_{k} = a + k h, \\quad h = \\frac{b - a}{n}, \\quad k = 0, 1, \\ldots, n
$$

在每个小区间上用直线代替曲线，得到复合梯形公式

$$
T_{n} = \\frac{h}{2}\\left[f(a) + 2\\sum_{k=1}^{n-1} f(x_{k}) + f(b)\\right]
$$

它的误差为 $E_{n} = -\\dfrac{(b - a) h^{2}}{12} f''(\\xi)$，其中 $\\xi \\in (a, b)$[^2]。

**实现要点：**

- 分点要等距，$h$ 的计算先于循环
- 累加时端点的权重是 $1$，内点的权重是 $2$
- 结果乘以 $\\dfrac{h}{2}$

> 梯形公式对一次多项式精确成立，对二次多项式已有误差。

![[Pasted image 20261221103000.png]]

```python
def trapezoid(f, a, b, n):
    h = (b - a) / n
    s = 0.5 * (f(a) + f(b))
    for k in range(1, n):
        s += f(a + k * h)
    return s * h
```

[^1]: 也叫梯形法则（trapezoidal rule）。
[^2]: 该式要求 $f''$ 在 $[a, b]$ 上连续。
""",
)

_limits = [
    ("$\\lim\\limits_{x \\to 0} \\dfrac{\\sin x}{x}$", "$1$", ""),
    ("$\\lim\\limits_{x \\to 0} \\dfrac{1 - \\cos x}{x^{2}}$", "$\\dfrac{1}{2}$", ""),
    ("$\\lim\\limits_{x \\to 0} \\dfrac{\\mathrm{e}^{x} - 1}{x}$", "$1$", ""),
    ("$\\lim\\limits_{x \\to 0} \\dfrac{\\ln(1 + x)}{x}$", "$1$", ""),
    ("$\\lim\\limits_{n \\to \\infty} \\left(1 + \\dfrac{1}{n}\\right)^{n}$", "$\\mathrm{e}$", "$\\mathrm{e}$ 的定义"),
    ("$\\lim\\limits_{x \\to 0} \\dfrac{(1 + x)^{\\alpha} - 1}{x}$", "$\\alpha$", ""),
    ("$\\lim\\limits_{x \\to 0^{+}} x^{x}$", "$1$", ""),
    ("$\\lim\\limits_{x \\to +\\infty} \\dfrac{\\ln x}{x}$", "$0$", ""),
    ("$\\lim\\limits_{x \\to 0} \\dfrac{\\tan x - \\sin x}{x^{3}}$", "$\\dfrac{1}{2}$", ""),
    ("$\\lim\\limits_{n \\to \\infty} \\sqrt[n]{n}$", "$1$", "$n$ 取正整数"),
    ("$\\lim\\limits_{x \\to 0} \\dfrac{a^{x} - 1}{x}$", "$\\ln a$", ""),
    ("$\\lim\\limits_{x \\to 0} \\dfrac{\\arcsin x}{x}$", "$1$", ""),
]
_rows = "\n".join(f"<tr><td style='text-align:right'>{i + 1}</td><td>{lhs}</td><td>{rhs}</td><td>{note}</td></tr>"
                  for i, (lhs, rhs, note) in enumerate(_limits))

SAMPLES["06-large-small"] = dict(
    title="大图小字：2560×1440、13px 字号、带上下标的公式（考验切图与放大）",
    size=(2560, 1440),
    md=f"""<style>main {{ max-width: 2440px; column-count: 2; column-gap: 60px; }}</style>

<div class="small">
<p><strong>附表 A　常用极限</strong>　下表给出微积分中最常用的一些极限，$a > 0$ 且 $a \\ne 1$，$\\alpha$ 为任意实数。</p>

<table>
<tr><th>序号</th><th>极限</th><th>结果</th><th>备注</th></tr>
{_rows}
</table>

<p>注：第 5 式是自然对数底 $\\mathrm{{e}}$ 的定义；第 10 式中 $n$ 取正整数；第 9 式展开到三阶：$\\tan x - \\sin x \\sim \\dfrac{{x^{{3}}}}{{2}}$（$x \\to 0$）。</p>
</div>
""",
    expected="""**附表 A　常用极限**

下表给出微积分中最常用的一些极限，$a > 0$ 且 $a \\ne 1$，$\\alpha$ 为任意实数。

| 序号 | 极限 | 结果 | 备注 |
| ---: | --- | --- | --- |
| 1 | $\\lim_{x \\to 0} \\frac{\\sin x}{x}$ | $1$ | |
| 2 | $\\lim_{x \\to 0} \\frac{1 - \\cos x}{x^{2}}$ | $\\frac{1}{2}$ | |
| 3 | $\\lim_{x \\to 0} \\frac{\\mathrm{e}^{x} - 1}{x}$ | $1$ | |
| 4 | $\\lim_{x \\to 0} \\frac{\\ln(1 + x)}{x}$ | $1$ | |
| 5 | $\\lim_{n \\to \\infty} \\left(1 + \\frac{1}{n}\\right)^{n}$ | $\\mathrm{e}$ | $\\mathrm{e}$ 的定义 |
| 6 | $\\lim_{x \\to 0} \\frac{(1 + x)^{\\alpha} - 1}{x}$ | $\\alpha$ | |
| 7 | $\\lim_{x \\to 0^{+}} x^{x}$ | $1$ | |
| 8 | $\\lim_{x \\to +\\infty} \\frac{\\ln x}{x}$ | $0$ | |
| 9 | $\\lim_{x \\to 0} \\frac{\\tan x - \\sin x}{x^{3}}$ | $\\frac{1}{2}$ | |
| 10 | $\\lim_{n \\to \\infty} \\sqrt[n]{n}$ | $1$ | $n$ 取正整数 |
| 11 | $\\lim_{x \\to 0} \\frac{a^{x} - 1}{x}$ | $\\ln a$ | |
| 12 | $\\lim_{x \\to 0} \\frac{\\arcsin x}{x}$ | $1$ | |

注：第 5 式是自然对数底 $\\mathrm{e}$ 的定义；第 10 式中 $n$ 取正整数；第 9 式展开到三阶：$\\tan x - \\sin x \\sim \\frac{x^{3}}{2}$（$x \\to 0$）。
""",
)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="生成合成测试样例（pandoc + 无头浏览器）。")
    p.add_argument("--only", default="", help="只生成名称包含该片段的样例")
    p.add_argument("--list", action="store_true", help="只列出样例")
    a = p.parse_args(argv)

    names = [n for n in SAMPLES if a.only in n]
    if a.list:
        for n in names:
            print(f"{n:<22} {SAMPLES[n]['title']}")
        return 0
    browser = find_browser()
    SRC.mkdir(parents=True, exist_ok=True)
    # 文本文件一律写 LF：仓库的 .gitattributes 规定了 eol=lf，Windows 上默认会写出 CRLF
    def write(path: Path, text: str) -> None:
        path.write_text(text, encoding="utf-8", newline="\n")

    for name in names:
        spec = SAMPLES[name]
        html = PAGE % (CSS, to_html_fragment(spec["md"]))
        write(SRC / f"{name}.html", html)
        png = OUT / f"{name}.png"
        screenshot(browser, SRC / f"{name}.html", png, spec["size"])
        write(OUT / f"{name}.expected.md", spec["expected"])
        print(f"{name:<22} {png.stat().st_size // 1024:>5} KB  {spec['title']}")
    write(SRC / "README.md",
          "# 合成样例的页面源文件\n\n由 `../../make_samples.py` 生成，供人眼核对；识别时的输入是上一级目录里的 PNG。\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
