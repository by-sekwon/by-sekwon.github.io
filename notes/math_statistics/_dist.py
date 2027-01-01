"""그림용 분포 함수. SciPy 없이도 강의노트 그림이 그려지도록 scipy.stats와 같은 이름·인수를 쓴다."""
import math
import numpy as np

_v = lambda f: np.vectorize(f, otypes=[float])
_lg, _erf, _erfc = _v(math.lgamma), _v(math.erf), _v(math.erfc)


class norm:
    pdf = staticmethod(lambda x, loc=0, scale=1: np.exp(-((np.asarray(x) - loc) / scale) ** 2 / 2) / (scale * math.sqrt(2 * math.pi)))
    cdf = staticmethod(lambda x, loc=0, scale=1: (1 + _erf((np.asarray(x) - loc) / scale / math.sqrt(2))) / 2)
    sf = staticmethod(lambda x: _erfc(np.asarray(x) / math.sqrt(2)) / 2)


class laplace:
    pdf = staticmethod(lambda x: np.exp(-np.abs(x)) / 2)
    sf = staticmethod(lambda x: np.where(np.asarray(x) >= 0, np.exp(-np.abs(x)) / 2, 1 - np.exp(-np.abs(x)) / 2))


class cauchy:
    pdf = staticmethod(lambda x: 1 / (math.pi * (1 + np.asarray(x) ** 2)))
    sf = staticmethod(lambda x: .5 - np.arctan(x) / math.pi)


class binom:
    pmf = staticmethod(lambda k, n, p: np.exp(math.lgamma(n + 1) - _lg(np.asarray(k) + 1) - _lg(n - np.asarray(k) + 1)
                                              + np.asarray(k) * math.log(p) + (n - np.asarray(k)) * math.log(1 - p)))
    cdf = staticmethod(lambda k, n, p: np.cumsum(binom.pmf(np.arange(n + 1), n, p))[k])


class gamma:
    @staticmethod
    def pdf(x, a, scale=1):
        x = np.asarray(x, float) / scale
        return x ** (a - 1) * np.exp(-x) / (math.gamma(a) * scale)


class chi2:
    pdf = staticmethod(lambda x, df: gamma.pdf(x, df / 2, scale=2))

    @staticmethod
    def cdf(x, df):
        a, u = df / 2, x / 2
        if u <= 0:
            return 0.
        term = total = math.exp(a * math.log(u) - u - math.lgamma(a + 1))
        n = 0
        while term > 1e-17 * total:
            n += 1
            term *= u / (a + n)
            total += term
        return total

    @staticmethod
    def ppf(q, df):
        lo, hi = 0., df + 40 * math.sqrt(2 * df)
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if chi2.cdf(mid, df) < q else (lo, mid)
        return (lo + hi) / 2


class lognorm:
    pdf = staticmethod(lambda x, s, scale=1: norm.pdf(np.log(np.asarray(x) / scale) / s) / (s * np.asarray(x)))


class beta:
    pdf = staticmethod(lambda x, a, b: np.asarray(x) ** (a - 1.) * (1 - np.asarray(x)) ** (b - 1.)
                       * math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)))
