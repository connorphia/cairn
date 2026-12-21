import json
import os
import tempfile
import unittest
from pathlib import Path

import _path  # noqa: F401
import lint_md

PROFILE_DIR = lint_md.PROFILE_DIR


def run(text, vault=None, profile=None):
    return lint_md.lint(text, lint_md.Options(lint_md.load_profile(profile)), vault)


def codes(text, **kw):
    return [(x["level"], x["code"]) for x in run(text, **kw)["issues"]]


CLEAN = r"""## 导数

> [!important] 导数的定义
> 函数 $f(x)$ 关于变量 $x$ 的导数是函数 $f'$，它在 $x$ 的值为
> $$
> f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h} \tag{1}
> $$
> 只要极限存在。

$$
\begin{aligned}
(a + b)^2 &= a^2 + 2ab + b^2 \\
&= (a - b)^2 + 4ab
\end{aligned}
$$

| 函数 | 导数 | 定义域 |
| --- | --- | :---: |
| $x^{n}$ | $n x^{n-1}$ | $n \in \mathbb{R}$ |
| $\lvert x \rvert$ | $\frac{x}{\lvert x \rvert}$ | $x \ne 0$ |

- 列表项里的公式块：
  $$
  \int_0^1 x \, \mathrm{d}x = \frac{1}{2}
  $$

```mermaid
flowchart TD
  A["观察"] --> B["抽象 (问题)"]
  S(["体育场形"])
```

```python
# 代码块里什么都能有：$(this)$ $$ |\begin{foo}
```

正文引用式 $(1)$，见 [[定积分]] 与 ![[罗尔定理-a.svg]]。
"""


class CleanDoc(unittest.TestCase):
    def test_clean_document_has_no_issues(self):
        result = run(CLEAN)
        self.assertEqual(result["issues"], [])
        self.assertEqual((result["errors"], result["warnings"]), (0, 0))

    def test_display_math_lines_starting_with_pipe_are_not_a_table(self):
        text = "$$\n|x_{n} - a| < \\varepsilon\n$$\n"
        self.assertEqual(codes(text), [])

    def test_code_fence_content_is_not_linted(self):
        self.assertEqual(run(CLEAN)["issues"], [])


class MathBlocks(unittest.TestCase):
    def test_blank_line_inside_block(self):
        text = "$$\nx = 1\n\ny = 2\n$$\n"
        self.assertIn(("error", "math-blank"), codes(text))

    def test_unclosed_block(self):
        self.assertIn(("error", "math-unclosed"), codes("$$\nx = 1\n"))

    def test_left_without_right(self):
        ok = "$$\n\\left( \\frac{a}{b} \\right.\n$$\n"  # left( 配 right.：不可见右定界符
        self.assertEqual(codes(ok), [])
        self.assertNotIn(("error", "math-left-right"),
                         codes("$$\n\\left( \\frac{a}{b} + c \\right)\n$$\n"))
        self.assertIn(("error", "math-left-right"), codes("$$\n\\left( \\frac{a}{b} + c\n$$\n"))

    def test_unbalanced_braces(self):
        self.assertIn(("error", "math-brace"), codes("$a^{2 + b$\n"))
        self.assertIn(("error", "math-brace"), codes("$$\n\\frac{1}{2\n$$\n"))

    def test_environment_mismatch(self):
        self.assertIn(("error", "math-env"), codes("$$\n\\begin{aligned}\na &= b\n$$\n"))
        self.assertIn(("error", "math-env"), codes("$$\n\\begin{aligned}\na &= b\n\\end{cases}\n$$\n"))

    def test_align_is_discouraged(self):
        self.assertIn(("warning", "math-env-obsidian"), codes("$$\n\\begin{align}\na &= b\n\\end{align}\n$$\n"))

    def test_line_break_without_environment(self):
        self.assertIn(("warning", "math-multiline"), codes("$$\na = b \\\\\nc = d\n$$\n"))

    def test_extra_closing_paren_is_a_warning(self):
        # 真实案例：cairn/导数.md 里多写了一个右括号
        text = "$$\n\\lim_{x \\to 0} \\left( \\frac{\\Delta y - f'(x) \\Delta x)}{\\Delta x} \\right) = 0\n$$\n"
        self.assertIn(("warning", "math-paren"), codes(text))

    def test_scripts_need_braces(self):
        self.assertIn(("warning", "math-script"), codes("$x^12$"))
        self.assertIn(("warning", "math-script"), codes("$x_max$"))
        self.assertNotIn(("warning", "math-script"), codes("$x^{12} + y_i + z^2$"))

    def test_unicode_symbols_and_cjk(self):
        self.assertIn(("warning", "math-unicode"), codes("$a × b ≤ c$"))
        self.assertIn(("warning", "math-cjk"), codes("$x > 0 时$"))
        self.assertIn(("warning", "math-cjk"), codes("$\\text{当} x > 0$"))

    def test_inline_math_rules_match_obsidian(self):
        # $ 后有空格不是公式开头；闭合的 $ 前不能有空格
        self.assertEqual(codes("价格是 $ 5，而 $x$ 是变量。"), [])
        self.assertIn(("error", "math-brace"), codes("$a^{1$"))

    def test_percent_needs_escape(self):
        self.assertIn(("warning", "math-percent"), codes("$50%$"))
        self.assertEqual(codes("$50\\%$"), [])

    def test_display_math_next_to_table(self):
        text = "| a | b |\n| --- | --- |\n| 1 | 2 |\n$$\nx = 1\n$$\n"
        self.assertIn(("warning", "math-next-to-table"), codes(text))

    def test_empty_and_nested(self):
        self.assertIn(("error", "math-empty"), codes("$$\n$$\n"))
        self.assertIn(("error", "math-nested-delim"), codes("$$\n$$x$$\n$$\n"))


class CalloutsAndLists(unittest.TestCase):
    def test_math_in_callout_needs_quote_prefix(self):
        text = "> [!important] 定义\n> $f$ 的导数为\n> $$\nf'(x) = 1\n> $$\n"
        self.assertIn(("error", "math-quote"), codes(text))

    def test_math_in_list_item_needs_indent(self):
        text = "- 项\n  $$\nx = 1\n$$\n"
        self.assertIn(("warning", "math-indent"), codes(text))
        self.assertEqual(codes("- 项\n  $$\n  x = 1\n  $$\n"), [])

    def test_unknown_callout_type(self):
        self.assertIn(("warning", "callout-type"), codes("> [!my-type] 标题\n> 内容\n"))
        self.assertEqual(codes("> [!tip]- 折叠\n> 内容\n> > [!note] 嵌套\n> > 内容\n"), [])

    def test_heading_skip_and_h1(self):
        self.assertIn(("warning", "heading-skip"), codes("## a\n\n#### b\n"))
        self.assertEqual(codes("# 标题\n"), [])  # 默认不检查 H1


class Tables(unittest.TestCase):
    def test_column_mismatch(self):
        text = "| a | b |\n| --- | --- |\n| 1 |\n"
        self.assertIn(("error", "table-columns"), codes(text))

    def test_missing_or_bad_separator(self):
        self.assertIn(("error", "table-sep"), codes("| a | b |\n| 1 | 2 |\n| 3 | 4 |\n"))
        self.assertIn(("error", "table-sep"), codes("| a | b |\n| -x- | --- |\n"))

    def test_pipe_inside_cell_math(self):
        text = "| 式子 |\n| --- |\n| $|x - a| < \\varepsilon$ |\n"
        self.assertIn(("error", "table-math-pipe"), codes(text))
        text = "| 式子 |\n| --- |\n| $\\lvert x - a \\rvert < \\varepsilon$ |\n"
        self.assertEqual(codes(text), [])

    def test_display_math_in_cell(self):
        text = "| a | b |\n| --- | --- |\n| $$x$$ | 2 |\n"
        self.assertIn(("error", "table-display-math"), codes(text))
        text = "| a | b |\n| --- | --- |\n| 写 `$$` | 2 |\n"
        self.assertEqual(codes(text), [])  # 行内代码里的 $$ 不算

    def test_escaped_pipe_and_code_in_cell(self):
        text = "| a | b |\n| --- | --- |\n| `x|y` | a \\| b |\n"
        self.assertEqual(codes(text), [])

    def test_math_lines_are_not_rows(self):
        text = "$$\n\\begin{vmatrix}\na & b \\\\\nc & d\n\\end{vmatrix}\n$$\n"
        self.assertEqual(codes(text), [])


class Mermaid(unittest.TestCase):
    def test_unquoted_parentheses_in_label(self):
        text = "```mermaid\nflowchart TD\n  A[文字 (x)] --> B\n```\n"
        self.assertIn(("error", "mermaid-paren"), codes(text))

    def test_stadium_shape_is_fine(self):
        text = "```mermaid\nflowchart LR\n  A([文字]) --> B[\"文字 (x)\"]\n```\n"
        self.assertEqual(codes(text), [])

    def test_bracket_and_quote_balance(self):
        self.assertIn(("error", "mermaid-bracket"), codes("```mermaid\nflowchart TD\n  A[文字 --> B\n```\n"))
        self.assertIn(("error", "mermaid-quote"), codes('```mermaid\nflowchart TD\n  A["文字] --> B\n```\n'))

    def test_empty_and_unknown_head(self):
        self.assertIn(("error", "mermaid-empty"), codes("```mermaid\n\n```\n"))
        self.assertIn(("warning", "mermaid-head"), codes("```mermaid\nbanana TD\n```\n"))

    def test_mermaid_in_callout(self):
        text = "> [!note] 图\n> ```mermaid\n> mindmap\n>   root((思维))\n>     观察现象\n> ```\n"
        self.assertEqual(codes(text), [])


class Structure(unittest.TestCase):
    def test_unclosed_fence(self):
        self.assertIn(("error", "fence"), codes("```python\nprint(1)\n"))

    def test_longer_fence_wrapping(self):
        text = "````md\n```python\nprint(1)\n```\n````\n"
        self.assertEqual(codes(text), [])

    def test_unclosed_frontmatter(self):
        self.assertIn(("error", "frontmatter"), codes("---\ntags:\n  - a\n"))

    def test_valid_frontmatter(self):
        self.assertEqual(codes("---\ntags:\n  - 微积分\n---\n\n正文 $x$\n"), [])

    def test_bold_parity(self):
        self.assertIn(("warning", "bold"), codes("这是 **未闭合\n"))

    def test_latex_delimiters(self):
        self.assertIn(("warning", "math-delims"), codes("\\[ x = 1 \\]\n"))

    def test_tab(self):
        self.assertIn(("warning", "tab"), codes("- a\n\t- b\n"))


class VaultLinks(unittest.TestCase):
    def test_embed_must_exist(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "附件").mkdir()
            (Path(d) / "附件" / "罗尔定理-a.svg").write_text("<svg/>", encoding="utf-8")
            self.assertEqual(codes("![[罗尔定理-a.svg]]\n", vault=d), [])
            self.assertIn(("error", "embed-missing"), codes("![[不存在.svg]]\n", vault=d))
            self.assertIn(("warning", "link-missing"), codes("[[不存在]]\n", vault=d))
            self.assertIn(("warning", "link-case"), codes("![[罗尔定理-A.svg]]\n", vault=d))
        self.assertEqual(codes("![[不存在.svg]]\n"), [])  # 没给 vault 就不查


class Profiles(unittest.TestCase):
    def test_shipped_profiles_load(self):
        for name in ("_default", "cairn"):
            opts = lint_md.Options(lint_md.load_profile(name))
            self.assertIn(opts.cjk_in_math, ("error", "warning", "off"))

    def test_cairn_rules(self):
        opts = lint_md.Options(lint_md.load_profile("cairn"))
        self.assertIn("theorem", opts.callouts)
        self.assertEqual(opts.cjk_in_math, "warning")
        self.assertEqual(opts.h1, "warning")
        self.assertEqual(opts.brace_scripts, "warning")
        issues = lint_md.Linter(opts).run("> [!theorem] 罗尔定理\n> $f 在 中文$\n")
        got = {(x["level"], x["code"]) for x in issues}
        self.assertIn(("warning", "math-cjk"), got)
        self.assertIn(("warning", "h1"), {(x["level"], x["code"]) for x in lint_md.Linter(opts).run("# 标题\n")})
        self.assertNotIn(("warning", "callout-type"), got)

    def test_brace_scripts_option(self):
        self.assertEqual(codes("$x_k + a^2$"), [])                       # 默认不检查
        opts = lint_md.Options({"brace-scripts": "warn"})
        got = [x["code"] for x in lint_md.Linter(opts).run("$x_k + a^2$\n")]
        self.assertEqual(got, ["math-script-brace"])                    # 每个公式只提醒一次
        self.assertEqual([x["code"] for x in lint_md.Linter(opts).run("$x_{k} + a^{2}$\n")], [])
        self.assertEqual([x["code"] for x in lint_md.Linter(opts).run("$x^\\prime$\n")], [])  # ^\prime 不算

    def test_invalid_option_value(self):
        with self.assertRaises(SystemExit):
            lint_md.Options({"cjk-in-math": "maybe"})

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.md"
            bad.write_text("$$\n\n$$\n", encoding="utf-8")
            self.assertEqual(lint_md.main([str(bad), "--json"]), 1)
            good = Path(d) / "good.md"
            good.write_text("正文 $x$\n", encoding="utf-8")
            self.assertEqual(lint_md.main([str(good)]), 0)

    def test_profile_auto_detected_from_vault_name(self):
        with tempfile.TemporaryDirectory() as d:
            vault = Path(d) / "cairn"
            vault.mkdir()
            f = Path(d) / "note.md"
            f.write_text("$x > 0 时$ 成立\n", encoding="utf-8")
            import io
            from contextlib import redirect_stdout
            import sys
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = lint_md.main([str(f), "--vault", str(vault), "--json"])
            out = json.loads(buf.getvalue())
            self.assertEqual(code, 0)  # cairn profile 对公式内中文只给 warning
            self.assertEqual((out["errors"], out["warnings"]), (0, 1))


class RealNotes(unittest.TestCase):
    CAIRN = Path(r"D:\AIWorkSpace\cairn")

    @unittest.skipUnless((CAIRN / "学科").is_dir(), "本机没有 cairn 库")
    def test_vault_notes_have_no_structural_errors(self):
        count = 0
        for note in (self.CAIRN / "学科").rglob("*.md"):
            if note.name.startswith("_"):
                continue
            result = run(note.read_text(encoding="utf-8"), vault=str(self.CAIRN), profile="cairn")
            for x in result["issues"]:
                if x["code"] == "math-cjk":
                    continue  # 现有笔记里可能有公式内中文，不属于本测试的关注点
            self.assertEqual(
                [x for x in result["issues"] if x["level"] == "error" and x["code"] != "math-cjk"],
                [], msg=f"{note.name} 出现结构性 error")
            count += 1
        self.assertGreater(count, 10)


if __name__ == "__main__":
    unittest.main()
