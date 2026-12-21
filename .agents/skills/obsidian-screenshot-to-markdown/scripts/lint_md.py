#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lint_md.py —— 校验一份“准备粘贴进 Obsidian”的 Markdown 有没有结构性错误。

识别模型最常见的失误不是看错字，而是写出了 Obsidian 渲染不了的结构：
公式块里夹了空行、表格行里的公式带了 |、\\left 没有配对的 \\right、表格列数对不上……
这些都能用规则查出来，所以交付前跑一遍，有 error 就修到 0。

用法
    python lint_md.py FILE [--vault VAULT_DIR] [--profile NAME] [--json] [--strict] [--quiet]
    FILE 为 - 时从标准输入读取。

退出码
    0 = 没有 error；1 = 有 error（加了 --strict 时有 warning 也返回 1）

--vault   目标库路径。给出后会检查 ![[嵌入]] / [[链接]] 指向的文件是否存在，
          并自动套用与库目录同名的 profile（profiles/<目录名>.md 存在时）。
--profile 规则集名称，对应本技能目录下的 profiles/NAME.md。profile 文件里可以写
          <!-- lint: callouts=figures,multi-column; cjk-in-math=warn; h1=warn -->
          来追加自定义 Callout 类型，或把“公式内含中文”“出现 H1”“上下标没加花括号”设为 error / warn / off。

只依赖标准库。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ERROR, WARN = "error", "warning"
PROFILE_DIR = Path(__file__).resolve().parent.parent / "profiles"

CALLOUT_TYPES = {
    "note", "abstract", "summary", "tldr", "info", "todo", "tip", "hint", "important",
    "success", "check", "done", "question", "help", "faq", "warning", "caution", "attention",
    "failure", "fail", "missing", "danger", "error", "bug", "example", "quote", "cite",
}
MERMAID_HEADS = {
    "flowchart", "graph", "sequenceDiagram", "classDiagram", "stateDiagram", "stateDiagram-v2",
    "erDiagram", "journey", "gantt", "pie", "quadrantChart", "requirementDiagram", "gitGraph",
    "C4Context", "mindmap", "timeline", "zenuml", "sankey-beta", "xychart-beta", "block-beta",
    "packet-beta", "kanban", "architecture-beta", "treemap",
}
# 放进 $$…$$ 会出问题的“独立环境”，在 Obsidian 里应换成可嵌套的 aligned / cases / gathered
DISCOURAGED_ENVS = {"align", "align*", "alignat", "alignat*", "equation", "equation*",
                    "gather", "gather*", "eqnarray", "eqnarray*", "flalign", "flalign*", "split"}
CJK_RE = re.compile("[\u2e80-\u2eff\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
                    "\ufe30-\ufe4f\uff00-\uffef]")
UNICODE_MATH_RE = re.compile("[−×÷≤≥≠≈≡→⇒↔∈∉⊂⊆∪∩∞∑∏∫√∂∇"
                             "αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΦΨΩ±·]")
FENCE_RE = re.compile(r"^(`{3,}|~{3,})\s*([\w+-]*)\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s")
CALLOUT_RE = re.compile(r"^\[!([^\]\s]+?)([-+])?\]\s*(.*)$")
WIKILINK_RE = re.compile(r"(!?)\[\[([^\]|#^]+)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]")


# ---------------------------------------------------------------- profile

def load_profile(name, profile_dir=PROFILE_DIR) -> dict:
    if not name or name == "none":
        return {}
    path = Path(profile_dir) / f"{name}.md"
    if not path.is_file():
        raise SystemExit(f"找不到 profile：{path}")
    opts = {}
    for m in re.finditer(r"<!--\s*lint:\s*(.*?)-->", path.read_text(encoding="utf-8"), re.S):
        for part in m.group(1).split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                opts[k.strip()] = v.strip()
    return opts


LEVELS = {"error": ERROR, "warn": WARN, "off": "off"}


class Options:
    """profile 里可调的开关。默认：公式内含中文 → warning；H1 → 不检查。"""

    def __init__(self, profile: dict):
        for key, default in (("cjk-in-math", "warn"), ("h1", "off"), ("brace-scripts", "off")):
            if profile.get(key, default) not in LEVELS:
                raise SystemExit(f"profile 里 {key}={profile[key]} 无效，只能是 error / warn / off")
        self.callouts = CALLOUT_TYPES | {c.strip().lower()
                                         for c in profile.get("callouts", "").split(",") if c.strip()}
        self.cjk_in_math = LEVELS[profile.get("cjk-in-math", "warn")]
        self.h1 = LEVELS[profile.get("h1", "off")]
        self.brace_scripts = LEVELS[profile.get("brace-scripts", "off")]


# ---------------------------------------------------------------- 行级切分

def strip_quote(raw: str):
    """去掉引用（Callout）前缀和缩进。返回 (引用层数, 缩进列数, 内容)。"""
    m = re.match(r"^\s*((?:>\s?)+)(.*)$", raw)
    if m:
        return m.group(1).count(">"), 0, m.group(2).strip()
    return 0, len(raw) - len(raw.lstrip()), raw.strip()


def tokenize(content: str) -> list:
    """把一行切成片段 [(kind, text)]，kind ∈ text / esc / code / math。

    esc 是两字符的转义序列（如 \\|、\\$、\\*），不参与任何语法判断。
    行内公式的规则与 Obsidian 一致：$ 后不能紧跟空白，结束的 $ 前不能是空白、后不能是数字。
    """
    segs, i, n, start = [], 0, len(content), 0

    def flush(end):
        if end > start:
            segs.append(("text", content[start:end]))

    while i < n:
        ch = content[i]
        if ch == "\\" and i + 1 < n:
            flush(i)
            segs.append(("esc", content[i:i + 2]))
            i += 2
            start = i
        elif ch == "`":
            j = i
            while j < n and content[j] == "`":
                j += 1
            k, run = content.find("`" * (j - i), j), j - i
            if k != -1:
                flush(i)
                segs.append(("code", content[j:k]))
                i = k + run
                start = i
            else:
                i = j
        elif ch == "$" and not content.startswith("$$", i) and i + 1 < n and not content[i + 1].isspace():
            j, found = i + 1, False
            while j < n:
                if content[j] == "\\":
                    j += 2
                    continue
                if content[j] == "$" and not content[j - 1].isspace() \
                        and not (j + 1 < n and content[j + 1].isdigit()):
                    found = True
                    break
                j += 1
            if found:
                flush(i)
                segs.append(("math", content[i + 1:j]))
                i = j + 1
                start = i
            else:
                i += 1
        else:
            i += 1
    flush(n)
    return segs


def mask_code(content: str) -> str:
    """把行内代码的内容替换成空格，保留其余字符的原位置。"""
    out, i, n = list(content), 0, len(content)
    while i < n:
        if content[i] == "`":
            j = i
            while j < n and content[j] == "`":
                j += 1
            k = content.find("`" * (j - i), j)
            if k != -1:
                for m in range(i, k + (j - i)):
                    out[m] = " "
                i = k + (j - i)
                continue
            i = j
        else:
            i += 1
    return "".join(out)


def split_row(content: str):
    """表格行 → (单元格数, 公式里的裸 | 数量)。"""
    pipes = math_pipes = 0
    for kind, text in tokenize(content):
        if kind == "text":
            pipes += text.count("|")
        elif kind == "math":
            math_pipes += text.count("|")
    if pipes == 0:
        return 0, math_pipes
    cells = pipes + 1
    if content.startswith("|"):
        cells -= 1
    if content.endswith("|") and not content.endswith("\\|"):
        cells -= 1
    return cells, math_pipes


# ---------------------------------------------------------------- 公式

def check_math(src: str, line: int, add, opts: Options) -> None:
    """对一段 LaTeX（行内或整个行间块）做结构与习惯检查。"""
    if not src.strip():
        add(line, ERROR, "math-empty", "公式是空的")
        return
    opens, closes = len(re.findall(r"(?<!\\)\{", src)), len(re.findall(r"(?<!\\)\}", src))
    if opens != closes:
        add(line, ERROR, "math-brace", f"花括号不匹配：{{ 有 {opens} 个，}} 有 {closes} 个")
    lefts, rights = len(re.findall(r"\\left(?![a-zA-Z])", src)), len(re.findall(r"\\right(?![a-zA-Z])", src))
    if lefts != rights:
        add(line, ERROR, "math-left-right",
            f"\\left 与 \\right 必须成对：\\left {lefts} 个，\\right {rights} 个")

    stack = []
    for m in re.finditer(r"\\(begin|end)\{([^}]*)\}", src):
        kind, env = m.group(1), m.group(2).strip()
        if kind == "begin":
            stack.append(env)
        elif not stack or stack[-1] != env:
            add(line, ERROR, "math-env", f"环境不匹配：\\end{{{env}}} 前面是 {stack[-1] if stack else '空'}")
            if stack:
                stack.pop()
        else:
            stack.pop()
    if stack:
        add(line, ERROR, "math-env", f"环境没有闭合：缺少 \\end{{{stack[-1]}}}")

    # \left( \right) 这类定界符先整体拿掉再数括号：\left( … \right. 这种“不可见右定界符”是合法的
    bare = re.sub(r"\\(?:left|right)(?![a-zA-Z])(?:\\.|[()\[\]{}|.])", "", src)
    for a, b, name in (("(", ")", "圆括号"), ("[", "]", "方括号")):
        if bare.count(a) != bare.count(b):
            add(line, WARN, "math-paren", f"{name}数量不等：{a} {bare.count(a)} 个，{b} {bare.count(b)} 个（多写或漏写了右括号？）")

    for cmd in ("frac", "dfrac", "tfrac", "binom", "text", "mathrm", "mathbf", "boldsymbol",
                "operatorname", "underbrace", "overbrace"):
        if re.search(r"\\" + cmd + r"(?![a-zA-Z])(?!\{)", src):
            add(line, WARN, "math-arg", f"\\{cmd} 后面应紧跟 {{…}}")
    if re.search(r"\\sqrt(?![a-zA-Z])(?![\[{])", src):
        add(line, WARN, "math-arg", "\\sqrt 后面应紧跟 {…} 或 [n]{…}")

    if opts.brace_scripts != "off":
        m = re.search(r"[_^](?![{\\])", src)  # 紧跟 { 或命令（^\prime）的不算
        if m:
            add(line, opts.brace_scripts, "math-script-brace",
                f"上下标建议加花括号：{src[max(0, m.start()):m.start() + 4].strip()} → {m.group(0)}{{…}}")

    for m in re.finditer(r"[_^]([0-9][0-9]+|[a-zA-Z]{2,})", src):
        tok = m.group(0)
        add(line, WARN, "math-script", f"上下标只取第一个字符：{tok} 应写成 {tok[0]}{{{tok[1:]}}}")
    if re.search(r"[_^]\{\}", src):
        add(line, WARN, "math-script", "出现了空的上下标 _{{}} 或 ^{{}}")

    m = UNICODE_MATH_RE.search(src)
    if m:
        add(line, WARN, "math-unicode", f"公式里有 Unicode 符号 {m.group(0)!r}，请改成 LaTeX 命令（-、\\times、\\le、\\alpha …）")
    if opts.cjk_in_math != "off" and CJK_RE.search(src):
        add(line, opts.cjk_in_math, "math-cjk",
            "公式内出现中文；中文说明应写在公式外的正文里" + ("（\\text{} 里也不行）" if "\\text" in src else ""))
    if re.search(r"(?<!\\)%", src):
        add(line, WARN, "math-percent", "% 在 LaTeX 里是注释符，百分号请写 \\%")


# ---------------------------------------------------------------- 主检查

class Linter:
    def __init__(self, opts: Options, vault: str = None):
        self.opts, self.vault = opts, vault
        self.issues, self.lines = [], []
        self._vault_index = None

    def add(self, line: int, level: str, code: str, message: str) -> None:
        self.issues.append({"line": line, "level": level, "code": code, "message": message})

    # ---- vault 文件索引
    def vault_index(self) -> dict:
        if self._vault_index is None:
            index = {}
            if self.vault and Path(self.vault).is_dir():
                for root, dirs, files in os.walk(self.vault):
                    dirs[:] = [d for d in dirs if not d.startswith(".")]
                    for f in files:
                        index.setdefault(f.lower(), []).append(os.path.join(root, f))
            self._vault_index = index
        return self._vault_index

    # ---- 公式块
    def check_math_block(self, buf, start: int) -> None:
        src = "\n".join(c for _, c in buf)
        check_math(src, start, self.add, self.opts)
        envs = [e.strip() for e in re.findall(r"\\begin\{([^}]*)\}", src)]
        bad = [e for e in envs if e in DISCOURAGED_ENVS]
        if bad:
            self.add(start, WARN, "math-env-obsidian",
                     "Obsidian 的 $$ 块里请用 aligned / cases 代替 " + ", ".join(f"\\begin{{{e}}}" for e in bad))
        if not envs and "\\\\" in src:
            self.add(start, WARN, "math-multiline", "公式里有 \\\\ 换行却没有 aligned / cases 等环境，换行不会生效")

    # ---- 表格
    def check_table(self, rows) -> None:
        counts = []
        for ln, content in rows:
            cells, math_pipes = split_row(content)
            if math_pipes:
                self.add(ln, ERROR, "table-math-pipe",
                         "表格行里的公式含有 |，会切断单元格；请改用 \\vert 或 \\lvert … \\rvert")
            # 行间公式不能放进单元格；行内代码里的 $$（如文档示例）不算
            if "$$" in mask_code(content):
                self.add(ln, ERROR, "table-display-math", "表格单元格里不能放行间公式（$$），请改成行内 $…$")
            counts.append(cells)
        if len(rows) < 2:
            self.add(rows[0][0], ERROR, "table-sep", "表格缺少分隔行（第 2 行应为 | --- |）")
            return
        sep_cells = [c.strip() for c in re.split(r"(?<!\\)\|", rows[1][1].strip().strip("|"))]
        if not all(re.fullmatch(r":?-{3,}:?", c) for c in sep_cells):
            self.add(rows[1][0], ERROR, "table-sep", "第 2 行不是合法的分隔行（形如 | --- | :---: | ---: |）")
        for (ln, _), c in zip(rows, counts):
            if c != counts[0]:
                self.add(ln, ERROR, "table-columns", f"表格有 {c} 列，与表头（{counts[0]} 列）不一致")

    # ---- Mermaid
    def check_mermaid(self, buf, start: int) -> None:
        body = [l for l in buf if l.strip()]
        if not body:
            self.add(start, ERROR, "mermaid-empty", "Mermaid 代码块是空的")
            return
        head = re.match(r"^([A-Za-z][\w-]*)", body[0].strip())
        if not head or head.group(1) not in MERMAID_HEADS:
            self.add(start, WARN, "mermaid-head", f"Mermaid 首行不是已知的图类型：{body[0].strip()[:30]!r}")
        text = "\n".join(buf)
        for a, b in (("[", "]"), ("(", ")"), ("{", "}")):
            if text.count(a) != text.count(b):
                self.add(start, ERROR, "mermaid-bracket",
                         f"Mermaid 里 {a} 与 {b} 数量不等（{text.count(a)} 对 {text.count(b)}）")
        if text.count('"') % 2:
            self.add(start, ERROR, "mermaid-quote", "Mermaid 里的双引号没有成对")
        if head and head.group(1) in ("flowchart", "graph"):
            cleaned = text.replace("([", "[[").replace("])", "]]")  # 体育场形 A([文字]) 的括号是形状的一部分
            for m in re.finditer(r"([\w-]+)\[[^\]\"]*\(.*?\)[^\]\"]*\]", cleaned):
                self.add(start, ERROR, "mermaid-paren",
                         f'节点 {m.group(1)} 的文字里有括号，必须加双引号：{m.group(1)}["…"]')

    # ---- 一行里的行内内容
    def check_inline(self, ln: int, content: str) -> None:
        bold = 0
        for kind, text in tokenize(content):
            if kind == "esc":
                if text in ("\\[", "\\]", "\\(", "\\)"):
                    self.add(ln, WARN, "math-delims", "Obsidian 里请用 $…$ / $$…$$，不要用 \\( \\) 或 \\[ \\]")
            elif kind == "math":
                check_math(text, ln, self.add, self.opts)
            elif kind == "text":
                bold += text.count("**")
                for m in WIKILINK_RE.finditer(text):
                    self.check_wikilink(ln, m.group(1) == "!", m.group(2).strip())
        if bold % 2:
            self.add(ln, WARN, "bold", "** 的数量是奇数，可能有没闭合的粗体")

    def check_wikilink(self, ln: int, embed: bool, name: str) -> None:
        if not self.vault:
            return
        hits = self.vault_index().get(name.lower())
        code = "embed-missing" if embed else "link-missing"
        if not hits:
            self.add(ln, ERROR if embed else WARN, code,
                     ("嵌入" if embed else "链接") + f"的文件在 vault 里找不到：{name}")
        elif os.path.basename(hits[0]) != name:
            self.add(ln, WARN, "link-case", f"文件名大小写不一致：写作 {name}，实际是 {os.path.basename(hits[0])}")

    # ---- 主循环
    def run(self, text: str) -> list:
        self.lines = text.splitlines()
        n = len(self.lines)
        i = 0
        if n and self.lines[0].strip() == "---":
            close = next((k for k in range(1, min(n, 200)) if self.lines[k].strip() == "---"), None)
            if close is None:
                self.add(1, ERROR, "frontmatter", "frontmatter 没有闭合的 ---")
            i = close + 1 if close is not None else 1

        in_fence = fence_char = fence_lang = in_math = in_html = False
        fence_len = fence_start = 0
        fence_buf, math_buf = [], []
        math_start = math_indent = prev_level = 0
        math_quoted = False
        table = []

        while i < n:
            raw, ln = self.lines[i], i + 1
            if "\t" in raw:
                self.add(ln, WARN, "tab", "含 Tab；Obsidian 的列表与公式块缩进请用空格")
            quoted, indent, content = strip_quote(raw)

            # 1) 围栏代码块
            m = FENCE_RE.match(content)
            if not in_math and m:
                if not in_fence:
                    in_fence, fence_char, fence_len = True, m.group(1)[0], len(m.group(1))
                    fence_lang, fence_start, fence_buf = m.group(2).lower(), ln, []
                elif m.group(1)[0] == fence_char and len(m.group(1)) >= fence_len:
                    in_fence = False
                    if fence_lang == "mermaid":
                        self.check_mermaid(fence_buf, fence_start)
                i += 1
                continue
            if in_fence:
                if fence_lang == "mermaid":
                    fence_buf.append(content)
                i += 1
                continue

            # 2) 行间公式块内部
            if in_math:
                if not content:
                    self.add(ln, ERROR, "math-blank", f"公式块（第 {math_start} 行开始）内部不能有空行")
                elif content == "$$":
                    self.check_math_block(math_buf, math_start)
                    in_math = False
                    nxt = self.lines[i + 1] if i + 1 < n else ""
                    if not math_quoted and nxt.lstrip().startswith("|"):
                        self.add(ln, WARN, "math-next-to-table",
                                 "公式块后面紧挨着表格行，公式会被并入表格；中间留一个空行")
                else:
                    if math_quoted and not quoted:
                        self.add(ln, ERROR, "math-quote", "公式块在 Callout/引用内，这一行缺少 > 前缀，会打断公式块")
                    if not math_quoted and indent < math_indent:
                        self.add(ln, WARN, "math-indent", "公式块在列表项内，这一行缩进不足，会脱离列表项")
                    if content.startswith("$$"):
                        self.add(ln, ERROR, "math-nested-delim", "公式块内部又出现了 $$（单行 $$…$$ 请写在公式块之外）")
                    math_buf.append((ln, content))
                i += 1
                continue

            # 3) 表格行
            if content.startswith("|"):
                table.append((ln, content))
                i += 1
                continue
            if table:
                self.check_table(table)
                table = []

            # 4) HTML 表格（合并单元格时的替代方案）
            low = content.lower()
            if not in_html and low.startswith("<table"):
                in_html = True
            if in_html:
                if "$" in content:
                    self.add(ln, WARN, "html-math", "HTML 表格里的 $…$ 不会被渲染；请用 Unicode 写法或 <span class=\"math\">…</span>")
                if "</table>" in low:
                    in_html = False
                i += 1
                continue

            # 5) 行间公式块开头
            if content.startswith("$$"):
                inner = content[2:]
                if inner.strip() == "":
                    in_math, math_start, math_buf = True, ln, []
                    math_quoted, math_indent = quoted, indent
                    if not quoted and indent == 0 and i > 0 and self.lines[i - 1].lstrip().startswith("|"):
                        self.add(ln, WARN, "math-next-to-table",
                                 "公式块前面紧挨着表格行，公式会被并入表格；中间留一个空行")
                elif inner.rstrip().endswith("$$") and len(inner.rstrip()) > 2:
                    check_math(inner.rstrip()[:-2], ln, self.add, self.opts)  # 单行 $$…$$
                else:
                    in_math, math_start, math_buf = True, ln, [(ln, inner)]
                    math_quoted, math_indent = quoted, indent
                i += 1
                continue

            # 6) 标题
            m = HEADING_RE.match(content)
            if m:
                level = len(m.group(1))
                if level == 1 and self.opts.h1 != "off":
                    self.add(ln, self.opts.h1, "h1", "正文里出现 H1；标题即文件名的库约定从 ## 开始")
                if prev_level and level > prev_level + 1:
                    self.add(ln, WARN, "heading-skip", f"标题层级跳跃：{'#' * prev_level} → {'#' * level}")
                prev_level = level

            # 7) Callout
            if quoted:
                m = CALLOUT_RE.match(content)
                if m and m.group(1).lower() not in self.opts.callouts:
                    self.add(ln, WARN, "callout-type",
                             f"自定义 Callout 类型 [!{m.group(1)}] 需要有对应的 CSS 片段，否则没有样式")

            # 8) 行内公式、嵌入、链接、粗体
            self.check_inline(ln, content)
            i += 1

        if table:
            self.check_table(table)
        if in_fence:
            self.add(fence_start, ERROR, "fence", f"从第 {fence_start} 行开始的代码围栏没有闭合")
        if in_math:
            self.add(math_start, ERROR, "math-unclosed", f"从第 {math_start} 行开始的公式块没有闭合的 $$")
        return self.issues


# ---------------------------------------------------------------- 入口

def lint(text: str, opts: Options, vault: str = None) -> dict:
    issues = Linter(opts, vault).run(text)
    return {
        "errors": sum(1 for x in issues if x["level"] == ERROR),
        "warnings": sum(1 for x in issues if x["level"] == WARN),
        "issues": issues,
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="校验准备粘贴进 Obsidian 的 Markdown。")
    p.add_argument("file", help="Markdown 文件；- 表示标准输入")
    p.add_argument("--vault", help="目标库路径，用于检查嵌入 / 链接的文件是否存在")
    p.add_argument("--profile", help="规则集名称（profiles/NAME.md）；省略时按 --vault 的目录名自动匹配")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    p.add_argument("--strict", action="store_true", help="有 warning 也返回 1")
    p.add_argument("--quiet", action="store_true", help="只显示 error")
    a = p.parse_args(argv)

    text = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8")
    profile_name = a.profile
    if profile_name is None and a.vault:
        candidate = Path(a.vault).name
        profile_name = candidate if (PROFILE_DIR / f"{candidate}.md").is_file() else None
    result = lint(text, Options(load_profile(profile_name)), a.vault)

    if a.json:
        print(json.dumps({"file": a.file, **result}, ensure_ascii=False, indent=2))
    else:
        shown = [x for x in result["issues"] if not (a.quiet and x["level"] == WARN)]
        for x in shown:
            print(f"{a.file}:{x['line']}  {'E' if x['level'] == ERROR else 'W'}  [{x['code']}] {x['message']}")
        print(f"{a.file}: {result['errors']} error, {result['warnings']} warning"
              + ("" if result["errors"] else "  —— 没有结构性错误"))
    if result["errors"]:
        return 1
    return 1 if a.strict and result["warnings"] else 0


if __name__ == "__main__":
    sys.exit(main())
