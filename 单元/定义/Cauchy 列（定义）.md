---
type: definition
code: 00A2
domain: [分析, 实分析]
status: cited
source: "[[Rudin-PMA]] 第 3 章"
aliases: [Cauchy sequence, 柯西列]
depends: ["[[度量空间（定义）]]"]
understanding: explained
requires: ["[[度量空间（定义）]]"]
---

> [!definition] Cauchy 列
> 设 $(X,d)$ 为度量空间，$(x_n)_{n\ge 1}$ 为 $X$ 中的点列。若
> $$\forall\,\varepsilon>0\ \ \exists\,N\ \ \forall\,m,n>N:\quad d(x_m,x_n)<\varepsilon,$$
> 则称 $(x_n)$ 为 **Cauchy 列**（柯西列）。

## 理解

它把「收敛」里那个还不存在的极限点剥掉，只留下「项与项越来越近」这一可验证条件；完备性再把极限补回来。

## 备注

- Cauchy 是**内部**条件：只要求项与项彼此靠近，不要求靠近某个已存在的点；收敛是**外部**条件：要求 $X$ 中确有一点作为极限。
- 收敛 $\Rightarrow$ Cauchy，由三角不等式立得。反之一般不成立：在 $\mathbb{Q}$ 中取 $\sqrt{2}$ 的十进制截断列，它是 Cauchy 列但在 $\mathbb{Q}$ 中不收敛。
- 两者何时等价，正是 [[完备度量空间（定义）]] 要回答的问题。
- 常见误用：把"$d(x_{n+1},x_n)\to 0$"当作 Cauchy。这是逐差趋零，不是 Cauchy；交错调和级数的部分和即反例。
