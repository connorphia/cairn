---
type: theorem
code: 00A4
domain: [实分析, 泛函分析]
status: proven
source: "[[Rudin-PMA]] 9.23"
aliases: [contraction mapping principle, Banach fixed point theorem, 压缩映射原理, 不动点定理]
depends: ["[[完备度量空间（定义）]]"]
understanding: explained
requires: ["[[完备度量空间（定义）]]"]
---

> [!theorem] Banach 压缩映射原理
> 设 $(X,d)$ 为完备度量空间，$T\colon X\to X$ 满足：存在常数 $q\in[0,1)$，使得对任意 $x,y\in X$
> $$d(Tx,Ty)\le q\,d(x,y).$$
> 则：
> 1. $T$ 有唯一不动点 $x^\ast\in X$；
> 2. 对任意 $x_0\in X$，迭代 $x_{n+1}=Tx_n$ 收敛于 $x^\ast$；
> 3. 并且对一切 $n\ge 0$，
> $$d(x_n,x^\ast)\le\frac{q^n}{1-q}\,d(x_1,x_0).$$

## 理解

把「压缩」看成把差距按固定比例缩小的机器：误差每步乘 q，于是迭代列自动成为 Cauchy 列；完备性保证极限存在，而极限点因为连续只能是不动点。

## 证明

**存在性。** 由压缩性逐次递推，
$$d(x_{n+1},x_n)\le q\,d(x_n,x_{n-1})\le\cdots\le q^n d(x_1,x_0).$$
对 $m>n\ge 1$ 用三角不等式，
$$d(x_m,x_n)\le\sum_{k=n}^{m-1}d(x_{k+1},x_k)\le\sum_{k=n}^{m-1}q^k d(x_1,x_0)\le\frac{q^n}{1-q}\,d(x_1,x_0).$$
因 $0\le q<1$，右端随 $n\to\infty$ 趋于 $0$，故 $(x_n)$ 是 Cauchy 列。由 $(X,d)$ 完备，存在 $x^\ast\in X$ 使 $x_n\to x^\ast$。又因 $T$ 是 $q$-Lipschitz 的，从而连续，故
$$Tx^\ast=\lim_{n\to\infty}Tx_n=\lim_{n\to\infty}x_{n+1}=x^\ast.$$

**唯一性。** 若 $Tx=x$ 且 $Ty=y$，则
$$d(x,y)=d(Tx,Ty)\le q\,d(x,y),$$
即 $(1-q)\,d(x,y)\le 0$。因 $1-q>0$，得 $d(x,y)=0$，故 $x=y$。

**误差估计。** 在存在性的不等式里固定 $n$、令 $m\to\infty$。因 $d(\,\cdot\,,x^\ast)$ 连续，左端趋于 $d(x_n,x^\ast)$，右端不变，即得 (3)。

## 备注

- **完备性不可省。** $T(x)=x/2$ 在 $X=(0,1]$（通常度量）上是 $q=1/2$ 的压缩，但 $X$ 不完备，$T$ 在 $X$ 内无不动点。
- **$q<1$ 不可省。** $T(x)=x+1$ 在 $\mathbb{R}$ 上满足 $d(Tx,Ty)=d(x,y)$（$q=1$）却无不动点。更隐蔽的是 $T(x)=x+1/x$ 在 $[1,\infty)$ 上：对 $x\ne y$ 有 $d(Tx,Ty)=\lvert x-y\rvert\,(1-1/(xy))<\lvert x-y\rvert$，严格缩小却仍无不动点——说明"逐点严格缩小"推不出压缩。反例见 [[压缩映射练习]] 第 3 题。
- 该定理是**构造性**的，附带显式收敛率 $q^n$，这是它在 ODE 存在唯一性、隐函数定理、Bellman 算子与强化学习价值迭代中反复出现的原因。
- 一般化方向：把"$T$ 是压缩"换成"某个 $T^m$ 是压缩"，结论不变（见 [[压缩映射练习]] 第 2 题）。
