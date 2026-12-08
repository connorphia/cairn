# -*- coding: utf-8 -*-
"""cairn 笔记库一致性校验。

用法（在库根）：
    python 工具/校验库.py

退出码 0 = 通过；1 = 有问题。检查项：
1. frontmatter 必填字段与 type 词表（归档页、模板、AGENTS.md 豁免）
2. wiki 链接（文件 / 块锚点 / 标题），忽略行内代码里的示例
3. Markdown 相对链接
4. 块锚点重复、编号重复、code 重复
5. Dataview FROM 与搜索 path 目标存在
6. 中文进入数学公式（KaTeX 兼容性）
7. 表格列数一致（忽略转义的 \\|）
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", ".obsidian"}
SKIP_FRONTMATTER = {"AGENTS.md"}

UNIT_TYPES = {"definition", "theorem", "lemma", "proposition", "corollary", "example",
              "counterexample", "conjecture", "construction", "question"}
REQUIRED = {
    "unit": ["type", "code", "domain"],
    "page": ["type", "book", "chapter", "source"],
    "literature": ["type", "citekey"],
    "moc": ["type"], "index": ["type"], "meta": ["type"],
    "dashboard": ["type"], "source": ["type"], "exercise": ["type"],
}
CJK = re.compile(r'[\u4e00-\u9fff]')
ENUM = re.compile(r'^>\s*\[!\w+\][-+]?\s*(定理|定义|命题|引理|推论|例|反例|注|问题|猜想|构造)\s(\d+\.\d+)')
ANCHOR_END = re.compile(r'\s\^([A-Za-z0-9][A-Za-z0-9-]*)\s*$')

problems = []


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _parse_fm_text(fm_text):
    d = {}
    lines = fm_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.split("#")[0].strip().strip('"')
            if v == "" and i + 1 < len(lines) and lines[i + 1].strip().startswith("- "):
                items = []
                j = i + 1
                while j < len(lines) and lines[j].strip().startswith("- "):
                    items.append(lines[j].strip()[2:].strip().strip('"'))
                    j += 1
                d[k] = ", ".join(items)
                i = j
                continue
            d[k] = v
        i += 1
    return d


def frontmatter(text):
    if not text.startswith("---"):
        return None, text
    end = text.find("\n---", 3)
    if end < 0:
        return None, text
    fm = _parse_fm_text(text[3:end])
    return fm, text[end + 4:]


def strip_code(text):
    """去掉围栏代码块与行内代码，留下真正需要检查的散文。"""
    out, fence = [], None
    for ln in text.splitlines():
        m = re.match(r'^\s*(`{3,})\s*([^\s`]*)', ln)
        if fence is None:
            if m:
                fence = m.group(1)
                continue
            out.append(re.sub(r'`[^`]*`', '', ln))
        else:
            if m and len(m.group(1)) >= len(fence) and not m.group(2):
                fence = None
    return "\n".join(out)


files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP]
    for fn in filenames:
        if fn.endswith(".md"):
            files.append(os.path.join(dirpath, fn))
files.sort()

# 附件（图片、PDF 等）：[[图.svg]] 这类链接按文件名放行
attachments = set()
for _dp, _dn, _fn in os.walk(ROOT):
    _dn[:] = [d for d in _dn if d not in SKIP]
    for _name in _fn:
        if not _name.endswith(".md"):
            attachments.add(_name.lower())

by_name, texts = {}, {}
for path in files:
    by_name.setdefault(os.path.splitext(os.path.basename(path))[0].lower(), path)
    texts[path] = read(path)

codes = {}
for path in files:
    rel = os.path.relpath(path, ROOT)
    is_template = rel.startswith("模板" + os.sep)
    text = texts[path]
    fm, body = frontmatter(text)

    if fm is None:
        if not is_template and os.path.basename(path) not in SKIP_FRONTMATTER:
            problems.append(f"[frontmatter] {rel}: 缺少 frontmatter")
        continue
    ftype = fm.get("type", "")
    kind = "unit" if ftype in UNIT_TYPES else ftype
    if rel.startswith("单元" + os.sep) and ftype not in UNIT_TYPES:
        problems.append(f"[type] {rel}: 未知类型 {ftype!r}")
    if kind == "unit" and rel.startswith("单元" + os.sep):
        code = fm.get("code", "")
        if not re.match(r"^[0-9A-F]{4}$", code):
            problems.append(f"[code-format] {rel}: code {code!r} 应为 4 位十六进制（如 00A4）")


    if kind in REQUIRED and not is_template:
        for key in REQUIRED[kind]:
            if not fm.get(key, "").strip():
                problems.append(f"[frontmatter] {rel}: 缺必填字段 {key}")
    if rel.startswith("单元" + os.sep):
        body_first = next((ln.strip() for ln in (body or "").splitlines() if ln.strip()), "")
        if ftype in {"example", "counterexample"}:
            parents = re.findall(r"\[\[([^\]|#]+)", fm.get("example_of", "") + ", " + fm.get("counterexample_of", ""))
            want = "↑ " + "、".join(f"[[{x}]]" for x in parents) if parents else ""
            if not want or body_first != want:
                problems.append(f"[breadcrumb] {rel}: 例子首行应为来源概念 {want!r}，实为 {body_first!r}")
            m = re.search(r"(?m)^> \[!(?:example|counterexample)\][ \t]*(.*)$", body or "")
            label = os.path.splitext(os.path.basename(path))[0]
            if m and m.group(1).strip() != label:
                problems.append(f"[ex-title] {rel}: 例子标题应为标号 {label!r}，实为 {m.group(1).strip()!r}")
        else:
            dom = fm.get("domain", "")
            tokens = [x.strip() for x in dom.strip("[] ").split(",") if x.strip()]
            mapping = {"概率论": "概率论", "实分析": "实分析", "分析": "实分析"}
            subj = None
            for tok in tokens:
                if tok in mapping:
                    subj = mapping[tok]
                    break
            if not subj:
                subj = tokens[0] if tokens else None
            if subj:
                want = f"↑ [[{subj}-索引]]"
                if body_first != want:
                    problems.append(f"[breadcrumb] {rel}: 正文第一行应为 {want!r}，实为 {body_first!r}")
            if "\n## 关联\n" not in (body or ""):
                problems.append(f"[rel-section] {rel}: 缺「## 关联」小节，跑 python 工具/生成关联.py")
    if rel.startswith("单元" + os.sep):
        callouts = re.findall(r"(?m)^> \[!(\w+)\]([^\n]*)\n((?:>.*\n?)*)", body or "")
        if not callouts:
            problems.append(f"[block-id] {rel}: 没有 callout 块")
        for ctype, title, content in callouts:
            last = [ln for ln in content.splitlines() if ln.startswith(">")]
            if not last or not re.match(r"^> \^[a-z]+-[0-9a-z]+$", last[-1].strip()):
                problems.append(f"[block-id] {rel}: callout 缺块锚点")
            if ftype in {"example", "counterexample"}:
                label = os.path.splitext(os.path.basename(path))[0]
                if title.strip() != label:
                    problems.append(f"[ex-title] {rel}: 例子标题应为标号 {label!r}，实为 {title.strip()!r}")
            else:
                code = fm.get("code", "")
                if not title.strip() or code not in title:
                    problems.append(f"[block-label] {rel}: 概念 callout 标题应含 code（如 定义 {code}）")
    if fm.get("code"):
        codes.setdefault(fm["code"], []).append(rel)

    prose = strip_code(text)
    prose_lines = prose.splitlines()
    nums = []
    for i, ln in enumerate(prose_lines):
        m = ENUM.match(ln)
        if not m:
            continue
        nums.append((m.group(1), m.group(2)))
        has_anchor = False
        for j in range(i, min(i + 30, len(prose_lines))):
            if ANCHOR_END.search(prose_lines[j]):
                has_anchor = True
                break
            if prose_lines[j].strip() and not prose_lines[j].lstrip().startswith(">"):
                break
        if not has_anchor:
            problems.append(f"[anchor] {rel}:{i+1}: {m.group(1)} {m.group(2)} 缺块锚点")
    for key in {n for n in nums if nums.count(n) > 1}:
        problems.append(f"[number-dup] {rel}: {key[0]} {key[1]} 重复")

    anchors = ANCHOR_END.findall(prose)
    for a in {x for x in anchors if anchors.count(x) > 1}:
        problems.append(f"[anchor-dup] {rel}: ^{a} 重复")

    for m in re.finditer(r'!?\[\[([^\]]+)\]\]', prose):
        raw = m.group(1).split("|")[0].rstrip("\\").strip()
        if not raw or "\u2026" in raw:
            continue
        if "#" in raw:
            target_file, frag = raw.split("#", 1)
        else:
            target_file, frag = raw, ""
        if target_file and target_file.lower() not in by_name:
            if target_file.lower() in attachments:
                continue
            problems.append(f"[link] {rel}: 找不到 [[{raw}]]")
            continue
        target = by_name[target_file.lower()] if target_file else path
        target_prose = strip_code(texts[target])
        if frag.startswith("^"):
            if not re.search(r'(?m)\s\^' + re.escape(frag[1:]) + r'\s*$', target_prose):
                problems.append(f"[link] {rel}: 找不到锚点 [[{raw}]]")
        elif frag:
            if not re.search(r'(?m)^#{1,6}\s+' + re.escape(frag.strip()) + r'\s*$', target_prose):
                problems.append(f"[link] {rel}: 找不到标题 [[{raw}]]")

    base_dir = os.path.dirname(path)
    for m in re.finditer(r'\]\((?:<)?([^)\s>]+)(?:>)?\)', prose):
        href = m.group(1)
        if re.match(r'^(https?:|mailto:|#)', href):
            continue
        if not os.path.exists(os.path.join(base_dir, href)):
            problems.append(f"[mdlink] {rel}: 相对链接失效 -> {href}")

    for i, ln in enumerate(prose_lines, 1):
        if ln.strip().startswith("$$"):
            continue
        for mm in re.finditer(r'\$([^$\n]+)\$', ln):
            if CJK.search(mm.group(1)):
                problems.append(f"[math-cjk] {rel}:{i}: $...$ 内含中文")
        for mm in re.finditer(r'\\text\{([^}]*)\}', ln):
            if CJK.search(mm.group(1)):
                problems.append(f"[math-cjk] {rel}:{i}: \\text 内含中文")

    block, start = [], 0
    for i, ln in enumerate(prose_lines, 1):
        if ln.strip().startswith("|"):
            if not block:
                start = i
            block.append(ln)
        else:
            if len(block) >= 2:
                counts = {len(re.findall(r'(?<!\\)\|', l)) for l in block}
                if len(counts) > 1:
                    problems.append(f"[table] {rel}: 表格 {start}-{i-1} 列数不一致 {sorted(counts)}")
            block = []
    if len(block) >= 2:
        counts = {len(re.findall(r'(?<!\\)\|', l)) for l in block}
        if len(counts) > 1:
            problems.append(f"[table] {rel}: 表格 {start}-{len(prose_lines)} 列数不一致 {sorted(counts)}")

for code, paths in codes.items():
    if len(paths) > 1:
        problems.append(f"[code-dup] {code}: {paths}")

for path in files:
    rel = os.path.relpath(path, ROOT)
    for m in re.finditer(r'FROM "([^"]+)"|path:"([^"]+)"', texts[path]):
        target = m.group(1) or m.group(2)
        if "\u2026" in target:
            continue
        if not os.path.exists(os.path.join(ROOT, target)):
            problems.append(f"[query] {rel}: 路径不存在 {target!r}")

# 页内目录与回链（范式「页面怎么写」）
for path in files:
    rel = os.path.relpath(path, ROOT)
    if not rel.replace("\\", "/").startswith("页/"):
        continue
    lines = texts[path].split("\n")
    heads = [l[3:].strip() for l in lines if l.startswith("## ")]
    body_heads = [h for h in heads
                  if not h.startswith(("小结", "缺口与下一步", "待办"))]
    need = len(lines) > 400 or len(heads) > 8
    has = "本页小节：" in texts[path]
    if need and not has:
        problems.append(f"[toc] {rel}: 达阈值（{len(lines)} 行 / {len(heads)} 个 ##）但缺本页小节")
    elif need and has:
        listed = re.findall(r"^-\s*\[\[#([^\]|]+)\|", texts[path], re.M)
        if listed != body_heads:
            problems.append(f"[toc] {rel}: 目录与标题不一致，重跑 工具/更新页目录.py")
    elif has:
        problems.append(f"[toc] {rel}: 未达阈值却有目录，建议删除")

    h1 = next((i for i, l in enumerate(lines) if l.startswith("# ")), None)
    after = [l for l in lines[h1 + 1:] if l.strip()] if h1 is not None else []
    if not after or not after[0].startswith("↑ [["):
        problems.append(f"[backlink] {rel}: 标题下缺「↑ [[XX 索引]]」")

# 文件名全库唯一（wiki 链接按 basename 解析）
base_seen = {}
for path in files:
    base = os.path.splitext(os.path.basename(path))[0]
    base_seen.setdefault(base, []).append(os.path.relpath(path, ROOT))
for base, paths in base_seen.items():
    if len(paths) > 1 and not base.startswith("_"):
        problems.append(f"[basename] 重名: {base} -> {paths}")

# 关系图：requires / depends 必须无环（知识点层，见 规则/知识点层.md）
def rel_links(value):
    return re.findall(r'\[\[([^\]|#]+)', value or "")

rel_edges = {"先修": [], "证明依赖": []}
for path in files:
    rel = os.path.relpath(path, ROOT)
    if not rel.startswith("单元" + os.sep):
        continue
    name = os.path.splitext(os.path.basename(path))[0]
    sec = re.search(r"(?ms)^## 关联\r?\n(.*?)(?=^## |\Z)", texts[path])
    if not sec:
        continue
    for line in sec.group(1).splitlines():
        m2 = re.match(r"^- (先修|证明依赖)：(.*)$", line.strip())
        if m2:
            for target in rel_links(m2.group(2)):
                rel_edges[m2.group(1)].append((target, name))

for field, edges in rel_edges.items():
    adj = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
    color = {}

    def dfs(u, stack):
        color[u] = 1
        stack.append(u)
        for v in adj.get(u, []):
            if color.get(v) == 1:
                cyc = stack[stack.index(v):] + [v]
                problems.append(f"[cycle] {field} 存在环：{' → '.join(cyc)}")
                return True
            if color.get(v, 0) == 0 and dfs(v, stack):
                return True
        color[u] = 2
        stack.pop()
        return False

    for node in {x for edge in edges for x in edge}:
        if color.get(node, 0) == 0:
            dfs(node, [])

print(f"检查 {len(files)} 篇 Markdown，问题 {len(problems)} 条")
for p in problems:
    print(" -", p)
sys.exit(1 if problems else 0)
