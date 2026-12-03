---
type: moc
---

# Rust 索引

导读：[[Rust-概览]]

```dataview
TABLE WITHOUT ID
  code AS 标签, file.link AS 知识点,
  choice(type = "definition", "定义", choice(type = "theorem", "定理", choice(type = "lemma", "引理", choice(type = "proposition", "命题", choice(type = "corollary", "推论", choice(type = "example", "例子", choice(type = "counterexample", "反例", type))))))) AS 形态
FROM "单元"
WHERE contains(domain, "Rust") AND type != "example" AND type != "counterexample"
SORT code ASC
```
