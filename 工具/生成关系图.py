# -*- coding: utf-8 -*-
"""从知识点 frontmatter 生成按学科的 Mermaid 关系图与关系表。

用法：python 工具/生成关系图.py
输出：索引/<学科>/<学科>-关系图.md（每个学科一份，只含本学科节点与内部边）
同时做全库 requires/depends 环检测，发现环退出码 1。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIT = os.path.join(ROOT, "单元")
IDX = os.path.join(ROOT, "索引")
REL_FIELDS = ["requires", "depends", "generalizes",
              "example_of", "counterexample_of"]
SUBJECT_OF = {"概率论": "概率论", "实分析": "实分析", "分析": "实分析"}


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


def fm_of(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    return _parse_fm_text(m.group(1)) if m else {}


def links(value):
    return re.findall(r"\[\[([^\]|#]+)", value or "")


def subject(fm):
    dom = fm.get("domain", "")
    tokens = [x.strip() for x in dom.strip("[] ").split(",") if x.strip()]
    for tok in tokens:
        if tok in SUBJECT_OF:
            return SUBJECT_OF[tok]
    for key, name in SUBJECT_OF.items():
        if key in tokens:
            return name
    return tokens[0] if tokens else "其他"


nodes = []
for dp, dn, fn in os.walk(UNIT):
    for f in sorted(fn):
        if not f.endswith(".md"):
            continue
        p = os.path.join(dp, f)
        text = open(p, encoding="utf-8").read()
        fm = fm_of(text)
        if not fm.get("type"):
            continue
        rel = {k: links(fm.get(k, "")) for k in ("example_of", "counterexample_of")}
        rel.update({"requires": [], "depends": [], "generalizes": []})
        sec = re.search(r"(?ms)^## 关联\r?\n(.*?)(?=^## |\Z)", text)
        if sec:
            for line in sec.group(1).splitlines():
                m2 = re.match(r"^- (先修|证明依赖|推广)：(.*)$", line.strip())
                if m2:
                    key = {"先修": "requires", "证明依赖": "depends", "推广": "generalizes"}[m2.group(1)]
                    rel[key] = links(m2.group(2))
        nodes.append({
            "name": os.path.splitext(f)[0],
            "subject": subject(fm),
            "rel": rel,
            "fm": fm,
        })

known = {n["name"] for n in nodes}
warnings = []
for n in nodes:
    for k in REL_FIELDS:
        n["rel"][k] = [t for t in n["rel"][k] if t in known or warnings.append(
            f"{n['name']} 的 {k} 指向不存在的节点：{t}") is None and False]

# 全库环检测
def cycles(field):
    adj = {}
    for n in nodes:
        for t in n["rel"][field]:
            adj.setdefault(t, []).append(n["name"])
    color = {n["name"]: 0 for n in nodes}
    out = []

    def dfs(u, stack):
        color[u] = 1
        stack.append(u)
        for v in adj.get(u, []):
            if color.get(v) == 1:
                out.append(stack[stack.index(v):] + [v])
                return
            if color.get(v, 0) == 0:
                dfs(v, stack)
        color[u] = 2
        stack.pop()

    for n in nodes:
        if color[n["name"]] == 0:
            dfs(n["name"], [])
    return out


cyc = cycles("requires") + cycles("depends")

for subj in sorted({n["subject"] for n in nodes}):
    sub = [n for n in nodes if n["subject"] == subj]
    names = {n["name"] for n in sub}
    edges = {k: [(t, n["name"]) for n in sub for t in n["rel"][k] if t in names]
             for k in ("requires", "depends")}

    ids = {n["name"]: f"n{i}" for i, n in enumerate(sorted(sub, key=lambda x: x["name"]))}

    def mermaid(field):
        if not edges[field]:
            return "```mermaid\ngraph TD\n  empty[\"暂无关系\"]\n```"
        lines = ["```mermaid", "graph TD"]
        for a, b in edges[field]:
            lines.append(f'  {ids[a]}["{a}"] --> {ids[b]}["{b}"]')
        lines.append("```")
        return "\n".join(lines)

    parts = ["---", "type: index", "---", "", f"# {subj} 关系图", "",
             f"共 {len(sub)} 个知识点。", "",
             "## 学习先修（requires）", "", mermaid("requires"), "",
             "## 证明依赖（depends）", "", mermaid("depends"), "",
             "## 知识点关系", "",
             "| 知识点 | generalizes |",
             "|---|---|"]
    for n in sorted(sub, key=lambda x: x["name"]):
        if n["rel"]["generalizes"]:
            parts.append(f"| {n['name']} | " + "、".join(n["rel"]["generalizes"]) + " |")
    parts += ["", "## 例子归属", "", "| 例子 | example_of / counterexample_of |", "|---|---|"]
    for n in sorted(sub, key=lambda x: x["name"]):
        ex = n["rel"]["example_of"] + n["rel"]["counterexample_of"]
        if ex:
            parts.append(f"| {n['name']} | " + "、".join(ex) + " |")

    out_dir = os.path.join(IDX, subj)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{subj}-关系图.md")
    open(out, "w", encoding="utf-8").write("\n".join(parts) + "\n")
    print("wrote", out, f"({len(sub)} 节点, requires {len(edges['requires'])}, depends {len(edges['depends'])})")

for w in warnings:
    print("警告：", w)
for c in cyc:
    print("错误：环", " → ".join(c))
sys.exit(1 if cyc else 0)
