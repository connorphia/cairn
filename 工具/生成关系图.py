# -*- coding: utf-8 -*-
"""从知识点节点的 frontmatter 生成关系图（Mermaid）与关系表。

用法（在库根）：
    python 工具/生成关系图.py

读取 单元/ 下所有 Markdown 的 frontmatter，生成 索引/全库/关系图.md：
- 图 1：学习先修（requires）
- 图 2：证明依赖（depends）
- 表：推广 / 对照 / 变体 / 例子归属
先修与证明依赖必须是 DAG；检测到环会打印警告并以退出码 1 结束。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIT_DIR = os.path.join(ROOT, "单元")
OUT = os.path.join(ROOT, "索引", "全库", "关系图.md")
REL_FIELDS = ["requires", "depends", "generalizes", "relates", "variants",
              "example_of", "counterexample_of"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    fm = {}
    for line in text[3:end].splitlines():
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm


def links(value):
    return re.findall(r"\[\[([^\]|#]+)", value or "")


nodes = []
for dirpath, dirnames, filenames in os.walk(UNIT_DIR):
    for fn in sorted(filenames):
        if not fn.endswith(".md"):
            continue
        path = os.path.join(dirpath, fn)
        fm = frontmatter(read(path))
        if not fm.get("type"):
            continue
        name = os.path.splitext(fn)[0]
        nodes.append({
            "name": name,
            "fm": fm,
            "rel": {k: links(fm.get(k, "")) for k in REL_FIELDS},
        })

nodes.sort(key=lambda n: n["name"])
known = {n["name"] for n in nodes}
warnings = []


def check_edges(field):
    edges = []
    for n in nodes:
        for target in n["rel"][field]:
            if target in known:
                edges.append((target, n["name"]))
            else:
                warnings.append(f"{n['name']} 的 {field} 指向不存在的节点：{target}")
    return edges


def find_cycle(edges):
    adj = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n["name"]: WHITE for n in nodes}
    stack = []

    def dfs(u):
        color[u] = GRAY
        stack.append(u)
        for v in adj.get(u, []):
            if color.get(v, WHITE) == GRAY:
                return stack[stack.index(v):] + [v]
            if color.get(v, WHITE) == WHITE:
                got = dfs(v)
                if got:
                    return got
        color[u] = BLACK
        stack.pop()
        return None

    for n in nodes:
        if color[n["name"]] == WHITE:
            got = dfs(n["name"])
            if got:
                return got
    return None


def mermaid(edges, title):
    if not edges:
        return f"```mermaid\ngraph TD\n  empty[\"{title}：暂无关系\"]\n```"
    ids = {}
    for n in nodes:
        ids[n["name"]] = f"n{len(ids)}"
    lines = ["```mermaid", "graph TD"]
    for a, b in edges:
        lines.append(f'  {ids.get(a, "nX")}["{a}"] --> {ids.get(b, "nY")}["{b}"]')
    lines.append("```")
    return "\n".join(lines)


req_edges = check_edges("requires")
dep_edges = check_edges("depends")
cycles = []
for field, edges in (("requires", req_edges), ("depends", dep_edges)):
    cyc = find_cycle(edges)
    if cyc:
        cycles.append(f"{field} 存在环：{' → '.join(cyc)}")

parts = ["---", "type: index", "---", "", "# 关系图", "",
         "> 由 `python 工具/生成关系图.py` 自动生成，**不要手改**。改知识点 frontmatter 后重跑。", "",
         f"共 {len(nodes)} 个知识点。", "",
         "## 学习先修（requires）", "", mermaid(req_edges, "requires"), "",
         "## 证明依赖（depends）", "", mermaid(dep_edges, "depends"), "",
         "## 推广 / 对照 / 变体 / 例子归属", "",
         "| 知识点 | " + " | ".join(REL_FIELDS[2:]) + " |",
         "|---|" + "---|" * len(REL_FIELDS[2:])]

for n in nodes:
    cells = []
    for f in REL_FIELDS[2:]:
        cells.append("、".join(n["rel"][f]) if n["rel"][f] else "")
    if any(cells):
        parts.append(f"| {n['name']} | " + " | ".join(cells) + " |")

parts += ["", "## 理解进度", "", "| 知识点 | understanding | status |", "|---|---|---|"]
for n in nodes:
    parts.append(f"| {n['name']} | {n['fm'].get('understanding', '')} | {n['fm'].get('status', '')} |")

if warnings or cycles:
    parts += ["", "## 警告", ""]
    parts += [f"- {w}" for w in warnings] + [f"- {c}" for c in cycles]

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(parts) + "\n")

print(f"生成 {OUT}：{len(nodes)} 个知识点，先修边 {len(req_edges)}，依赖边 {len(dep_edges)}")
for w in warnings:
    print("警告：", w)
for c in cycles:
    print("错误：", c)
sys.exit(1 if cycles else 0)
