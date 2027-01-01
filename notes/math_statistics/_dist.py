"""그림용 분포 함수. SciPy 없이도 강의노트 그림이 그려지도록 scipy.stats와 같은 이름·인수를 쓴다."""
import math
import numpy as np

_v = lambda f: np.vectorize(f, otypes=[float])
_lg, _erf, _erfc = _v(math.lgamma), _v(math.erf), _v(math.erfc)



def _bisect(cdf, q, lo, hi):
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) < q else (lo, mid)
    return (lo + hi) / 2

class norm:
    pdf = staticmethod(lambda x, loc=0, scale=1: np.exp(-((np.asarray(x) - loc) / scale) ** 2 / 2) / (scale * math.sqrt(2 * math.pi)))
    cdf = staticmethod(lambda x, loc=0, scale=1: (1 + _erf((np.asarray(x) - loc) / scale / math.sqrt(2))) / 2)
    sf = staticmethod(lambda x: _erfc(np.asarray(x) / math.sqrt(2)) / 2)
    ppf = staticmethod(lambda q: _bisect(norm.cdf, q, -40., 40.) if np.ndim(q) == 0 else np.array([norm.ppf(u) for u in q]))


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
    sf = staticmethod(lambda k, n, p: binom.pmf(np.arange(k + 1, n + 1), n, p).sum())


class gamma:
    @staticmethod
    def pdf(x, a, scale=1):
        x = np.asarray(x, float) / scale
        if a < 30:
            with np.errstate(divide='ignore', invalid='ignore'):
                return np.where(x < 0, 0., np.abs(x) ** (a - 1) * np.exp(-x) / (math.gamma(a) * scale))
        y = np.where(x > 0, x, 1.)
        return np.where(x > 0, np.exp((a - 1) * np.log(y) - y - math.lgamma(a)) / scale, 0.)

    @staticmethod
    def _tails(x, a):
        """(왼쪽, 오른쪽) 확률. 불완전감마함수의 급수와 연분수를 구간에 따라 나누어 쓴다."""
        if x <= 0:
            return 0., 1.
        front = math.exp(a * math.log(x) - x - math.lgamma(a))
        if x < a + 1:
            term = total = 1 / a
            k = a
            while term > 1e-17 * total:
                k += 1
                term *= x / k
                total += term
            return front * total, 1 - front * total
        b = x + 1 - a
        c, d = 1e300, 1 / b
        h = d
        for i in range(1, 100000):
            e = -i * (i - a)
            b += 2
            d = 1 / (e * d + b)
            c = b + e / c
            h *= c * d
            if abs(c * d - 1) < 1e-15:
                break
        return 1 - front * h, front * h

    cdf = staticmethod(lambda x, a, scale=1: _v(lambda u, k: gamma._tails(u, k)[0])(np.asarray(x) / scale, a))
    sf = staticmethod(lambda x, a, scale=1: _v(lambda u, k: gamma._tails(u, k)[1])(np.asarray(x) / scale, a))


class chi2:
    pdf = staticmethod(lambda x, df: gamma.pdf(x, df / 2, scale=2))

    cdf = staticmethod(lambda x, df: gamma.cdf(x, df / 2, scale=2))

    @staticmethod
    def ppf(q, df):
        if np.ndim(q):
            return np.array([chi2.ppf(u, df) for u in q])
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


class t:
    pdf = staticmethod(lambda x, df: math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
                       * (1 + np.asarray(x, float) ** 2 / df) ** (-(df + 1) / 2))

    @staticmethod
    def sf(x, df):
        x = np.asarray(x, float)
        tail = beta.cdf(df / (df + x ** 2), df / 2, .5) / 2
        return np.where(x >= 0, tail, 1 - tail)

    cdf = staticmethod(lambda x, df: t.sf(-np.asarray(x, float), df))
    ppf = staticmethod(lambda q, df: _v(lambda k: _bisect(lambda x: float(t.cdf(x, k)), q, -1e4, 1e4))(df))


class f:
    @staticmethod
    def pdf(x, a, b):
        x = np.asarray(x, float)
        c = math.exp(math.lgamma((a + b) / 2) - math.lgamma(a / 2) - math.lgamma(b / 2)) * (a / b) ** (a / 2)
        return c * x ** (a / 2 - 1) * (1 + a * x / b) ** (-(a + b) / 2)

    sf = staticmethod(lambda x, a, b: beta.cdf(b / (b + a * np.asarray(x, float)), b / 2, a / 2))


def _binom_pmf(k, n, p):
    """이항 확률질량. p가 배열이거나 0, 1이어도 계산한다."""
    k, p = np.asarray(k), np.asarray(p, float)
    c = np.exp(_binom_logc(k, n))
    return c * p**k * (1 - p)**(n - k)


_binom_logc = np.vectorize(lambda k, n: math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1))
_binom_pmf_scalar = binom.pmf
binom.pmf = lambda k, n, p: _binom_pmf_scalar(k, n, p) if np.ndim(p) == 0 and 0 < p < 1 else _binom_pmf(k, n, p)


class poisson:
    pmf = staticmethod(lambda k, m: np.exp(-np.asarray(m, float)) * np.asarray(m, float)**np.asarray(k)
                       / np.exp(np.vectorize(math.lgamma)(np.asarray(k) + 1.)))


def _beta_ppf(q, a, b):
    """베타분포 분위수. 모수가 0이면 SciPy처럼 nan."""
    if a <= 0 or b <= 0:
        return float('nan')
    return _bisect(lambda x: float(beta.cdf(x, a, b)), q, 0., 1.)


beta.ppf = _v(_beta_ppf)


def _binom_ppf(q, n, p):
    """이항분포 분위수: 누적확률이 q 이상이 되는 가장 작은 값."""
    return int(np.argmax(np.cumsum(binom.pmf(np.arange(n + 1), n, p)) >= q - 1e-13))


def _binom_ppf_array(q, n, p):
    u, i = np.unique(np.asarray(p, float), return_inverse=True)
    return np.array([float(_binom_ppf(q, n, v)) for v in u])[i].reshape(np.shape(p))


binom.ppf = _binom_ppf_array


def expm(a):
    """행렬지수 (scipy.linalg.expm 대용): 축척 후 테일러 전개, 반복 제곱."""
    a = np.asarray(a, float)
    k = max(0, int(np.ceil(np.log2(max(np.abs(a).sum(1).max(), 1e-300)))) + 1)
    b = a / 2**k
    e = t = np.eye(len(a))
    for j in range(1, 20):
        t = t @ b / j
        e = e + t
    for _ in range(k):
        e = e @ e
    return e


def _binom_sf_array(k, n, p):
    """P(X > k). k나 p가 배열이어도 계산한다."""
    j = np.arange(n + 1)
    return _v(lambda a, b: float(binom.pmf(j, n, b)[j > a].sum()))(k, p)


_binom_sf_scalar = binom.sf
binom.sf = lambda k, n, p: _binom_sf_scalar(k, n, p) if np.ndim(k) == np.ndim(p) == 0 and 0 < p < 1 else _binom_sf_array(k, n, p)

_t_ppf_df = t.ppf
t.ppf = lambda q, df: _t_ppf_df(q, df) if np.ndim(q) == 0 else np.array([float(_t_ppf_df(u, df)) for u in q])


def xlogy(x, y):
    """x log y (scipy.special.xlogy 대용). x가 0이면 0."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return np.where(x == 0, 0., x * np.log(np.where(x == 0, 1., y)))


beta.median = staticmethod(lambda a, b: beta.ppf(.5, a, b))
beta.interval = staticmethod(lambda c, a, b: (float(beta.ppf((1 - c) / 2, a, b)), float(beta.ppf((1 + c) / 2, a, b))))
beta.sf = staticmethod(_v(lambda x, a, b: 1 - float(beta.cdf(x, a, b))))


class betabinom:
    pmf = staticmethod(_v(lambda k, n, a, b: math.comb(int(n), int(k)) * math.exp(
        math.lgamma(a + k) + math.lgamma(b + n - k) - math.lgamma(a + b + n)
        - math.lgamma(a) - math.lgamma(b) + math.lgamma(a + b))))
