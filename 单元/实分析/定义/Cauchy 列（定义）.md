---
type: definition
code: 00C4
domain: [分析, 实分析]
aliases: [Cauchy sequence, 柯西列]
depends: ["[[度量空间（定义）]]"]
requires: ["[[度量空间（定义）]]"]
---

↑ [[实分析-索引]]

> [!definition] Cauchy 列
> 设 $(X,d)$ 为度量空间，$(x_n)_{n\ge 1}$ 为 $X$ 中的点列。若
> $$\forall\,\varepsilon>0\ \ \exists\,N\ \ \forall\,m,n>N:\quad d(x_m,x_n)<\varepsilon,$$
> 则称 $(x_n)$ 为 **Cauchy 列**（柯西列）。

## 关联

- 先修：[[度量空间（定义）]]
- 后续：[[完备度量空间（定义）]]
- 证明依赖：[[度量空间（定义）]]
- 被依赖：[[完备度量空间（定义）]]

> 由 `python 工具/生成关联.py` 自动生成，勿手改。
