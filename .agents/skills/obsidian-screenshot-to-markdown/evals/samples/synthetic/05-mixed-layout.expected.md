## 梯形公式

定积分 $\int_{a}^{b} f(x) \, \mathrm{d}x$ 的近似计算最常用的是梯形公式[^1]。把 $[a, b]$ 分成 $n$ 等份，分点为

$$
x_{k} = a + k h, \quad h = \frac{b - a}{n}, \quad k = 0, 1, \ldots, n
$$

在每个小区间上用直线代替曲线，得到复合梯形公式

$$
T_{n} = \frac{h}{2}\left[f(a) + 2\sum_{k=1}^{n-1} f(x_{k}) + f(b)\right]
$$

它的误差为 $E_{n} = -\dfrac{(b - a) h^{2}}{12} f''(\xi)$，其中 $\xi \in (a, b)$[^2]。

**实现要点：**

- 分点要等距，$h$ 的计算先于循环
- 累加时端点的权重是 $1$，内点的权重是 $2$
- 结果乘以 $\dfrac{h}{2}$

> 梯形公式对一次多项式精确成立，对二次多项式已有误差。

![[Pasted image 20261221103000.png]]

```python
def trapezoid(f, a, b, n):
    h = (b - a) / n
    s = 0.5 * (f(a) + f(b))
    for k in range(1, n):
        s += f(a + k * h)
    return s * h
```

[^1]: 也叫梯形法则（trapezoidal rule）。
[^2]: 该式要求 $f''$ 在 $[a, b]$ 上连续。
