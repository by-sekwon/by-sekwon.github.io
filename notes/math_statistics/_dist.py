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

    @staticmethod
    def cdf(x, a, b):
        """불완전베타함수의 연분수 전개(Lentz 방법)."""
        def one(u):
            if u <= 0 or u >= 1:
                return float(u >= 1)
            if u > (a + 1) / (a + b + 2):
                return 1 - float(beta.cdf(1 - u, b, a))
            front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                             + a * math.log(u) + b * math.log(1 - u)) / a
            c, d = 1., 1 / (1 - (a + b) * u / (a + 1))
            h = d
            for m in range(1, 500):
                for e in (m * (b - m) * u / ((a + 2 * m - 1) * (a + 2 * m)),
                          -(a + m) * (a + b + m) * u / ((a + 2 * m) * (a + 2 * m + 1))):
                    d = 1 / (1 + e * d)
                    c = 1 + e / c
                    h *= c * d
                if abs(c * d - 1) < 1e-15:
                    break
            return front * h
        return _v(one)(x)


class hypergeom:
    pmf = staticmethod(lambda k, N, K, n: _v(lambda j: math.comb(K, int(j)) * math.comb(N - K, n - int(j)) / math.comb(N, n))(k))
