#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Structural validator for paste-ready Obsidian Markdown.

Checks math delimiters, LaTeX structure, Chinese characters inside math,
TikZJax constraints, Mermaid basics, Markdown tables and code fences.
It does NOT replace a visual check in Obsidian; it catches the mistakes that
break rendering or silently change meaning.

Usage:
    python validate_obsidian_math.py NOTE.md
    python validate_obsidian_math.py NOTE.md --strict --json
    python validate_obsidian_math.py - < NOTE.md

Exit codes: 0 = pass, 1 = errors (or warnings with --strict), 2 = usage/IO.
Python 3.8+, standard library only.
"""
import argparse
import json
import re
import sys

CJK_RE = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]')
FENCE_OPEN_RE = re.compile(r'^\s{0,3}(\x60{3,}|~{3,})\s*([^\s\x60]*)?.*$')
SEP_CELL_RE = re.compile(r'^:?-{2,}:?$')
TIKZ_ALLOWED_PACKAGES = {
    'chemfig', 'tikz-cd', 'circuitikz', 'pgfplots', 'array', 'amsmath',
    'amstext', 'amsfonts', 'amssymb', 'tikz-3dplot',
}
MATH_ENVS = {
    'matrix', 'pmatrix', 'bmatrix', 'Bmatrix', 'vmatrix', 'Vmatrix',
    'smallmatrix', 'cases', 'dcases', 'aligned', 'alignedat', 'align',
    'align*', 'gather', 'gathered', 'split', 'multline', 'multline*',
    'eqnarray', 'eqnarray*', 'array', 'subarray', 'equation', 'equation*',
    'CD', 'tikzcd',
}
MERMAID_HEADS = {
    'flowchart', 'graph', 'sequenceDiagram', 'classDiagram', 'classDiagram-v2',
    'stateDiagram', 'stateDiagram-v2', 'erDiagram', 'journey', 'gantt', 'pie',
    'quadrantChart', 'requirementDiagram', 'gitGraph', 'mindmap', 'timeline',
    'xychart-beta', 'block-beta', 'sankey-beta', 'packet-beta',
    'architecture-beta', 'C4Context', 'C4Container', 'C4Component',
    'C4Dynamic', 'C4Deployment',
}
NUMBER_RE = re.compile(r'^[+-]?(?:\d+(?:\.\d+)?|\.\d+)$')


class Report:
    def __init__(self):
        self.findings = []

    def add(self, level, code, line, message):
        self.findings.append({'level': level, 'code': code, 'line': int(line), 'message': message})

    def fail(self, code, line, message):
        self.add('FAIL', code, line, message)

    def warn(self, code, line, message):
        self.add('WARN', code, line, message)


def unquote(line):
    """Strip leading Markdown blockquote markers (supports nested callouts)."""
    i = 0
    n = len(line)
    while i < n:
        j = i
        while j < n and line[j] in ' \t':
            j += 1
        if j < n and line[j] == '>':
            i = j + 1
            if i < n and line[i] == ' ':
                i += 1
        else:
            break
    return line[i:]


def unescaped_count(text, ch):
    count = 0
    i = 0
    while i < len(text):
        c = text[i]
        if c == '\\':
            i += 2
            continue
        if c == ch:
            count += 1
        i += 1
    return count


def check_braces(expr, report, code, line, label):
    depth = 0
    i = 0
    while i < len(expr):
        c = expr[i]
        if c == '\\':
            i += 2
            continue
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth < 0:
                report.fail(code, line, label + r'：多余的右花括号 }')
                return
        i += 1
    if depth > 0:
        report.fail(code, line, label + r'：有 %d 个左花括号 { 未闭合' % depth)


def validate_math(expr, display, line, report, label):
    if not expr.strip():
        report.fail('math-empty', line, label + '：公式为空')
        return
    if '$' in expr:
        report.fail('math-dollar', line, label + '：公式内部出现未转义的 $，会提前截断')
    m = CJK_RE.search(expr)
    if m:
        report.fail('math-cjk', line, label + '：公式内含中文字符「%s」；本库规则禁止中文进入数学公式，请移到 $ 外（英文标签可用 \\text{if }）' % m.group(0))
    check_braces(expr, report, 'math-brace', line, label)
    lefts = len(re.findall(r'\\left(?![A-Za-z])', expr))
    rights = len(re.findall(r'\\right(?![A-Za-z])', expr))
    if lefts != rights:
        report.fail('math-left-right', line, label + '：\\left 与 \\right 数量不一致（%d vs %d）' % (lefts, rights))
    stack = []
    for m in re.finditer(r'\\(begin|end)\s*\{([^{}]+)\}', expr):
        kind, env = m.group(1), m.group(2).strip()
        if kind == 'begin':
            stack.append(env)
            if env not in MATH_ENVS:
                report.warn('math-env-unknown', line, label + '：环境 %s 不在常用 MathJax 列表内，请确认 Obsidian 能渲染' % env)
        else:
            if not stack:
                report.fail('math-env', line, label + '：\\end{%s} 没有对应的 \\begin' % env)
            elif stack[-1] != env:
                report.fail('math-env', line, label + '：环境不匹配，期望 \\end{%s}，实际为 \\end{%s}' % (stack[-1], env))
                stack.pop()
            else:
                stack.pop()
    if stack:
        report.fail('math-env', line, label + '：环境未闭合：' + ', '.join(stack))
    if not display:
        if '\\\\' in expr:
            report.warn('math-inline-break', line, label + '：行内公式含换行符 \\\\，建议改成独立 $$ 块')
        if '\\begin{' in expr:
            report.warn('math-inline-env', line, label + '：行内公式带 \\begin 环境，Obsidian 可能渲染不稳定，建议改成独立 $$ 块')
        if '\\tag' in expr:
            report.warn('math-inline-tag', line, label + '：行内公式不应使用 \\tag')


def scan_inline_math(text, line, report):
    cleaned = re.sub(r'(\x60+)([^\x60]*?)\1', '', text)
    i = 0
    n = len(cleaned)
    while i < n:
        c = cleaned[i]
        if c == '\\':
            if i + 1 < n:
                nxt = cleaned[i + 1]
                if nxt == '$':
                    i += 2
                    continue
                if nxt in '([':
                    report.fail('math-delimiter', line, r'发现 \( 或 \[ 定界符；Obsidian 默认不解析它们，请改用 $...$ 或 $$...$$')
                i += 2
                continue
            i += 1
            continue
        if c != '$':
            i += 1
            continue
        if i + 1 < n and cleaned[i + 1] == '$':
            report.fail('math-stray-display', line, '行内出现 $$；独立公式建议把 $$ 单独放一行，或把行内公式改为 $...$')
            i += 2
            continue
        j = i + 1
        while j < n:
            if cleaned[j] == '\\':
                j += 2
                continue
            if cleaned[j] == '$':
                break
            j += 1
        if j >= n:
            report.fail('math-unmatched-inline', line, '行内 $ 未闭合（本行后续没有配对的 $）')
            return
        expr = cleaned[i + 1:j]
        if not expr.strip():
            report.fail('math-empty-inline', line, '空的 $ $ 不是有效公式')
        else:
            validate_math(expr, False, line, report, '行内公式')
        i = j + 1


def validate_prose_math(prose, report):
    in_display = False
    buf = []
    start_line = 0
    for ln, text in prose:
        s = text.strip()
        if in_display:
            if s.endswith('$$'):
                buf.append(s[:-2])
                validate_math('\n'.join(buf), True, start_line, report, '独立公式块')
                in_display = False
                buf = []
            else:
                buf.append(s)
            continue
        if s.startswith('$$'):
            rest = s[2:]
            idx = rest.find('$$')
            if idx >= 0:
                content = rest[:idx]
                tail = rest[idx + 2:].strip()
                validate_math(content, True, ln, report, '独立公式块')
                if tail:
                    report.warn('math-display-tail', ln, '同一行 $$ 结束后还有正文；建议把 $$ 独占行，正文另起一行')
            else:
                in_display = True
                start_line = ln
                buf = [rest] if rest.strip() else []
            continue
        scan_inline_math(text, ln, report)
    if in_display:
        report.fail('math-unclosed-display', start_line, '独立公式块 $$ 未闭合')


def split_table_row(text):
    s = text.strip()
    if s.startswith('|'):
        s = s[1:]
    # remove one trailing unescaped pipe
    if s.endswith('|'):
        bs = 0
        k = len(s) - 2
        while k >= 0 and s[k] == '\\':
            bs += 1
            k -= 1
        if bs % 2 == 0:
            s = s[:-1]
    return [c.strip() for c in re.split(r'(?<!\\)\|', s)]


def validate_tables(prose, report):
    blocks = []
    cur = []
    for ln, text in prose:
        if text.strip() and '|' in text:
            cur.append((ln, text))
        else:
            if cur:
                blocks.append(cur)
                cur = []
    if cur:
        blocks.append(cur)
    for block in blocks:
        sep_idx = None
        for idx, (ln, text) in enumerate(block):
            cells = split_table_row(text)
            if len(cells) >= 1 and all(SEP_CELL_RE.match(c) for c in cells) and '|' in text:
                sep_idx = idx
                break
        if sep_idx is None:
            continue
        sep_line = block[sep_idx][0]
        if sep_idx == 0:
            report.fail('table-no-header', sep_line, '表格分隔行上方没有表头')
            continue
        if sep_idx > 1:
            report.warn('table-multi-header', block[sep_idx - 1][0], '表格分隔行前有多个含 | 的行，只把紧邻的一行当表头；请检查是否漏了空行')
        header_line, header_text = block[sep_idx - 1]
        cols = len(split_table_row(header_text))
        sep_cells = split_table_row(block[sep_idx][1])
        if len(sep_cells) != cols:
            report.fail('table-columns', sep_line, '表格分隔行有 %d 列，表头有 %d 列' % (len(sep_cells), cols))
        for c in sep_cells:
            if not SEP_CELL_RE.match(c):
                report.fail('table-separator', sep_line, '表格分隔单元格「%s」不合法；每个单元格需为 ---、:---、---: 或 :---:' % c)
                break
        for ln, text in block[sep_idx + 1:]:
            cells = split_table_row(text)
            if len(cells) != cols:
                report.fail('table-columns', ln, '表格行列数不一致：表头 %d 列，本行 %d 列。单元格内的绝对值竖线请改用 \\lvert x \\rvert，或转义为 \\|' % (cols, len(cells)))
                break


def validate_tikz(content, start_line, report, allow_cjk):
    txt = content.strip('\n')
    if not txt.strip():
        report.fail('tikz-empty', start_line, 'tikz 代码块为空')
        return
    if '\\begin{document}' not in txt or '\\end{document}' not in txt:
        report.fail('tikz-document', start_line, r'TikZJax 要求出现 \begin{document} 与 \end{document}（包裹 tikzpicture）')
    if '\\documentclass' in txt:
        report.fail('tikz-documentclass', start_line, r'删除 \documentclass；TikZJax 自动使用 standalone 文档类')
    if CJK_RE.search(txt) and not allow_cjk:
        report.fail('tikz-cjk', start_line, r'TikZJax 0.5.2 的内核没有中文字体，中文标签会导致编译失败（input.dvi not found）；把中文注释移到图外的图题/图例，TikZ 内只保留公式与拉丁标签。若目标库确实使用支持 CJK 的 TikZJax Next，可加 --allow-tikz-cjk 跳过')
    for m in re.finditer(r'\\usepackage\s*(?:\[[^\]]*\])?\{([^}]*)\}', txt):
        for pkg in m.group(1).split(','):
            pkg = pkg.strip()
            if pkg and pkg not in TIKZ_ALLOWED_PACKAGES:
                report.fail('tikz-package', start_line, r'TikZJax 0.5.2 未承诺提供 \usepackage{%s}；只在允许列表内使用宏包：%s' % (pkg, ', '.join(sorted(TIKZ_ALLOWED_PACKAGES))))
    if '\\dfrac' in txt and not re.search(r'\\usepackage\s*\{[^}]*\bamsmath\b[^}]*\}', txt):
        report.fail('tikz-dfrac', start_line, r'TikZ 节点里的 \dfrac 未加载 amsmath 会编译失败；改用 \frac，或在导言区加 \usepackage{amsmath}')
    if '\\includegraphics' in txt:
        report.fail('tikz-includegraphics', start_line, r'TikZJax 不能读取本地图片；请用 TikZ 图元重画，或改为保存附件并用 ![[...]] 嵌入')
    stack = []
    for m in re.finditer(r'\\(begin|end)\s*\{([^{}]+)\}', txt):
        kind, env = m.group(1), m.group(2).strip()
        if kind == 'begin':
            stack.append(env)
        else:
            if not stack:
                report.fail('tikz-env', start_line, '\\end{%s} 没有对应的 \\begin' % env)
            elif stack[-1] != env:
                report.fail('tikz-env', start_line, 'TikZ 环境不匹配：期望 \\end{%s}，实际 \\end{%s}' % (stack[-1], env))
                stack.pop()
            else:
                stack.pop()
    if stack:
        report.fail('tikz-env', start_line, 'TikZ 环境未闭合：' + ', '.join(stack))
    check_braces(txt, report, 'tikz-brace', start_line, 'tikz 代码块')
    if unescaped_count(txt, '$') % 2:
        report.fail('tikz-math-dollar', start_line, 'tikz 代码块内公式的 $ 数量为奇数，节点数学公式未闭合')
    if len(txt) > 8000 or len(txt.splitlines()) > 100:
        report.warn('tikz-size', start_line, 'TikZ 块较大（%d 行 / %d 字符）；建议精简样式，只保留图中可见元素' % (len(txt.splitlines()), len(txt)))


def validate_mermaid(content, start_line, report):
    lines = content.splitlines()
    nonempty = [(i, ln.strip()) for i, ln in enumerate(lines) if ln.strip() and not ln.strip().startswith('%%')]
    if not nonempty:
        report.fail('mermaid-empty', start_line, 'mermaid 代码块为空')
        return
    head = nonempty[0][1].split()[0].strip(';')
    if head not in MERMAID_HEADS:
        report.fail('mermaid-type', start_line + 1 + nonempty[0][0], '无法识别的 Mermaid 图类型「%s」；用稳定语法（flowchart TD、pie、xychart-beta 等）' % head)
        return
    for off, ln in nonempty:
        if ln.count('"') % 2:
            report.warn('mermaid-quote', start_line + 1 + off, 'Mermaid 行内双引号数量为奇数，标签可能吞掉后续语法')
    if head == 'xychart-beta':
        cats = None
        xaxis = re.search(r'(?m)^\s*x-axis\b(.*)$', content)
        if xaxis and '[' in xaxis.group(1):
            arr = xaxis.group(1)
            a = arr.find('[')
            b = arr.rfind(']')
            if b > a:
                body = arr[a + 1:b]
                cats = [c.strip() for c in re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', body) if c.strip()]
            else:
                report.fail('mermaid-xychart', start_line, 'xychart 的 x-axis 方括号未闭合')
        series = list(re.finditer(r'(?m)^\s*(bar|line)\s*\[([^\]]*)\]\s*$', content))
        if not series:
            report.fail('mermaid-xychart', start_line, 'xychart-beta 至少需要一行 bar [...] 或 line [...]')
        for sm in series:
            kind, body = sm.group(1), sm.group(2)
            vals = [v.strip() for v in body.split(',') if v.strip()]
            if not vals:
                report.fail('mermaid-xychart', start_line, 'xychart 的 %s 数据为空' % kind)
                continue
            for v in vals:
                if not NUMBER_RE.match(v):
                    report.fail('mermaid-xychart', start_line, 'xychart 的 %s 含非数值「%s」' % (kind, v))
                    break
            if cats is not None and len(vals) != len(cats):
                report.fail('mermaid-xychart', start_line, 'xychart 的 %s 有 %d 个值，但 x-axis 有 %d 个类别' % (kind, len(vals), len(cats)))
    if head == 'pie':
        data = re.findall(r'(?m)^\s*"([^"]+)"\s*:\s*(\d+(?:\.\d+)?)\s*$', content)
        if not data:
            report.fail('mermaid-pie', start_line, 'pie 图没有找到 "标签" : 数值 数据行')


def parse_markdown(text, report, allow_tikz_cjk):
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    # frontmatter
    fm_end = -1
    if lines and lines[0].lstrip('\ufeff').strip() == '---':
        for j in range(1, len(lines)):
            if lines[j].strip() == '---':
                fm_end = j
                break
        if fm_end < 0:
            report.fail('frontmatter-unclosed', 1, 'frontmatter 以 --- 开头但没有闭合的 ---')
    prose = []
    fences = []
    in_fence = False
    info = ''
    fence_start = 0
    fence_char = ''
    fence_len = 0
    buf = []
    for i, raw in enumerate(lines):
        if i <= fm_end:
            continue
        content = unquote(raw)
        ln = i + 1
        if not in_fence:
            m = FENCE_OPEN_RE.match(content)
            if m:
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                info = (m.group(2) or '').strip().lower()
                fence_start = ln
                buf = []
            else:
                prose.append((ln, content))
        else:
            stripped = content.strip()
            if len(stripped) >= fence_len and stripped and set(stripped) == {fence_char}:
                fences.append((info, fence_start, '\n'.join(buf)))
                in_fence = False
            else:
                buf.append(content)
    if in_fence:
        report.fail('fence-unclosed', fence_start, '代码块围栏未闭合；内部内容已按未闭合块检查')
        fences.append((info, fence_start, '\n'.join(buf)))
    for lang, start, body in fences:
        if lang == 'tikz':
            validate_tikz(body, start, report, allow_tikz_cjk)
        elif lang == 'mermaid':
            validate_mermaid(body, start, report)
    validate_prose_math(prose, report)
    validate_tables(prose, report)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Validate Obsidian Markdown (LaTeX/TikZ/Mermaid/tables).')
    ap.add_argument('path', help='Markdown file path, or - for stdin')
    ap.add_argument('--strict', action='store_true', help='treat warnings as failure')
    ap.add_argument('--json', action='store_true', help='print machine-readable JSON')
    ap.add_argument('--allow-tikz-cjk', action='store_true', help='skip the TikZ CJK check (only for CJK-capable TikZJax Next)')
    args = ap.parse_args(argv)
    report = Report()
    try:
        if args.path == '-':
            data = sys.stdin.buffer.read()
        else:
            with open(args.path, 'rb') as f:
                data = f.read()
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError as e:
        report.fail('decode', 1, '文件不是有效 UTF-8：%s' % e)
        text = None
    except OSError as e:
        print('ERROR: cannot read %s: %s' % (args.path, e), file=sys.stderr)
        return 2
    if text is not None:
        parse_markdown(text, report, args.allow_tikz_cjk)
    fails = [f for f in report.findings if f['level'] == 'FAIL']
    warns = [f for f in report.findings if f['level'] == 'WARN']
    ok = not fails and not (args.strict and warns)
    if args.json:
        print(json.dumps({'path': args.path, 'ok': ok, 'errors': len(fails), 'warnings': len(warns), 'findings': report.findings}, ensure_ascii=False, indent=2))
    else:
        for f in report.findings:
            print('[%s] %-22s L%-4d %s' % (f['level'], f['code'], f['line'], f['message']))
        if not report.findings:
            print('No issues found.')
        print('')
        print('%d error(s), %d warning(s) -> %s' % (len(fails), len(warns), 'PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
