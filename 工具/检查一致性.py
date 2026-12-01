# -*- coding: utf-8 -*-
"""规则 ↔ 实际一致性检查。

用法：python 工具/检查一致性.py
检查：单元字段白名单、面包屑与「关联」、模板占位、索引结构、工具齐备、过期词。
有问题打印并以退出码 1 结束。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
problems = []
ALLOWED_FM = {"type", "code", "domain", "requires", "depends", "generalizes",
              "example_of", "counterexample_of"}
FORBIDDEN = {"status", "understanding", "aliases", "relates", "variants", "topic", "source"}
STALE_TERMS = ["索引/全库", "知识点索引", "例子索引", "## 理解", "## 备注",
               "自动生成", "勿手改"]


def read(p):
    return open(p, encoding="utf-8").read()


def fm_of(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    d = {}
    if not m:
        return None
    lines = m.group(1).splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.split("#")[0].strip()
            if v == "" and i + 1 < len(lines) and lines[i + 1].strip().startswith("- "):
                i += 1
                while i < len(lines) and lines[i].strip().startswith("- "):
                    i += 1
                d[k] = "list"
                continue
            d[k] = v
        i += 1
    return d


md = []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in {".git", ".obsidian"}]
    for f in fn:
        if f.endswith(".md"):
            md.append(os.path.join(dp, f))

units = 0
for p in md:
    rel = os.path.relpath(p, ROOT)
    if not rel.startswith("单元" + os.sep):
        continue
    units += 1
    text = read(p)
    fm = fm_of(text)
    if fm is None:
        problems.append(f"[fm] {rel}: 无 frontmatter")
        continue
    for k in fm:
        if k not in ALLOWED_FM:
            problems.append(f"[fm-field] {rel}: 多余字段 {k}")
    body = text.split("---", 2)[2].lstrip()
    first = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
    if not first.startswith("↑ [["):
        problems.append(f"[crumb] {rel}: 首行不是面包屑")
    if fm.get("type") in {"example", "counterexample"}:
        base = os.path.splitext(os.path.basename(p))[0]
        if not re.match(r"^(例|反例)\d+$", base):
            problems.append(f"[ex-name] {rel}: 例子文件名应为 例N / 反例N")
    if "\n## 关联\n" not in text and fm.get("type") not in {"example", "counterexample"}:
        problems.append(f"[rel] {rel}: 概念节点缺「## 关联」")
    for bad in ["## 理解", "## 备注", "自动生成", "勿手改"]:
        if bad in text:
            problems.append(f"[forbidden] {rel}: 含 {bad!r}")

tpl_dir = os.path.join(ROOT, "模板")
for f in sorted(os.listdir(tpl_dir)):
    if not f.endswith(".md"):
        continue
    text = read(os.path.join(tpl_dir, f))
    for bad in FORBIDDEN:
        if re.search(rf"(?m)^{bad}:", text):
            problems.append(f"[tpl-field] 模板/{f}: 含 {bad}")
    if f == "单元-例子.md":
        if "所属概念" not in text:
            problems.append(f"[tpl-crumb] 模板/{f}: 缺所属概念占位")
    elif "↑ 学科索引" not in text:
        problems.append(f"[tpl-crumb] 模板/{f}: 缺面包屑占位")

for subj in ["概率论", "实分析", "线性代数"]:
    idx = os.path.join(ROOT, "索引", subj, f"{subj}-索引.md")
    if not os.path.exists(idx):
        problems.append(f"[idx] 缺 {subj}-索引.md")
    else:
        text = read(idx)
        if "## 例子" in text:
            problems.append(f"[idx] {subj}-索引.md 还含例子小节")
        if "choice(type" not in text:
            problems.append(f"[idx] {subj}-索引.md 缺中文形态映射")
for subj in ["概率论", "实分析"]:
    g = os.path.join(ROOT, "索引", subj, f"{subj}-关系图.md")
    if not os.path.exists(g):
        problems.append(f"[graph] 缺 {subj}-关系图.md")
    else:
        text = read(g)
        if "知识点关系" not in text or "例子归属" not in text:
            problems.append(f"[graph] {subj}-关系图.md 缺分表")
if not os.path.exists(os.path.join(ROOT, "索引", "标签总表.md")):
    problems.append("[idx] 缺 标签总表.md")

for tool in ["校验库.py", "生成关系图.py", "生成关联.py", "新建学科.py"]:
    if not os.path.exists(os.path.join(ROOT, "工具", tool)):
        problems.append(f"[tool] 缺 工具/{tool}")

for p in md:
    rel = os.path.relpath(p, ROOT)
    if rel.startswith("规则") or rel == "AGENTS.md":
        continue
    text = read(p)
    for t in STALE_TERMS:
        if t in text:
            problems.append(f"[stale] {rel}: 含 {t!r}")

print(f"检查 {len(md)} 篇 Markdown、{units} 个知识点；问题 {len(problems)} 条")
for x in problems:
    print(" -", x)
sys.exit(1 if problems else 0)
