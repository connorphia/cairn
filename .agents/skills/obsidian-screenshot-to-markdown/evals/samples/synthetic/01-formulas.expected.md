## 导数与微分

### 3.1 导数的定义

函数 $f(x)$ 关于变量 $x$ 的导数是函数 $f'$，它在 $x$ 的值为

$$
f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h} \tag{1}
$$

只要极限存在。记 $h = \Delta x$，由 $\Delta y = f(x + \Delta x) - f(x)$，上式也可以写成

$$
f'(x) = \lim_{\Delta x \to 0} \frac{\Delta y}{\Delta x} = \frac{\mathrm{d}y}{\mathrm{d}x} \tag{2}
$$

> [!info] **定义 3.1**
>　若 $f'(x_{0})$ 存在，则称 $f$ 在点 $x_{0}$ 处**可微**；若 $f'(x)$ 在区间 $I$ 上每一点都存在，则称 $f$ 在 $I$ 上可微。

> [!info] **定理 3.2（链式法则）**
>　设 $u = g(x)$ 在点 $x$ 可导，$y = f(u)$ 在对应点 $u$ 可导，则复合函数 $y = f(g(x))$ 在点 $x$ 可导，且
> $$
> \frac{\mathrm{d}y}{\mathrm{d}x} = \frac{\mathrm{d}y}{\mathrm{d}u} \cdot \frac{\mathrm{d}u}{\mathrm{d}x} \tag{3}
> $$

> [!proof] 证明
> 给 $x$ 以增量 $\Delta x$，则 $u$ 取得增量 $\Delta u$，从而 $y$ 取得增量 $\Delta y$。当 $\Delta u \ne 0$ 时，
> $$
> \begin{aligned}
> \frac{\Delta y}{\Delta x} &= \frac{\Delta y}{\Delta u} \cdot \frac{\Delta u}{\Delta x} \\
> &= f'(u) \, g'(x)
> \end{aligned}
> $$
> 令 $\Delta x \to 0$，即得所证。

> [!remark] 注意
> $\dfrac{\mathrm{d}y}{\mathrm{d}x}$ 是一个整体记号，不能理解为 $\mathrm{d}y$ 与 $\mathrm{d}x$ 之商。
