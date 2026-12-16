import random
from fractions import Fraction as F

random.seed(12345)
K = 12

def nu(x, c, a, Ps):
    t = max(c, x)
    return max(a, sum(1 for p in Ps if p <= t))

def live(k, c, a, Ps):
    return Ps[k-1] > c and k > a

def rand_params(allow_o_above=False):
    P1 = F(random.randint(50, 500))
    Ps = [P1]
    for _ in range(K-1):
        Ps.append(Ps[-1] + F(random.randint(1, 80)))
    if allow_o_above:
        o = F(random.randint(0, int(Ps[3])))
    else:
        o = F(random.randint(0, int(P1) - 1)) if random.random() < 0.8 else F(0)
    s = F(random.randint(1, 50))
    Sx = F(random.randint(100, 3000))
    Nf = F(random.randint(100, 3000))
    r = F(random.randint(1, 40), random.randint(1, 40))
    c = F(random.randint(0, int(Ps[-1]) + 50)) if random.random() < 0.6 else F(0)
    a = random.randint(0, K) if random.random() < 0.5 else 0
    return Ps, o, s, Sx, Nf, r, c, a

def Bn(n, s, Sx, Nf, r): return Sx/r + Nf + n*s
def An(n, V, s, o): return V + n*s*o
def Pn(n, V, s, o, Sx, Nf, r): return An(n, V, s, o)/Bn(n, s, Sx, Nf, r)

def bands(Ps, o, s, Sx, Nf, r, c, a):
    out = []
    for k in range(1, K+1):
        if live(k, c, a, Ps):
            lo = Ps[k-1]*Bn(k-1, s, Sx, Nf, r) - (k-1)*s*o
            hi = Ps[k-1]*Bn(k, s, Sx, Nf, r) - k*s*o
            out.append((k, lo, hi))
    return out

n_trials = 0
viol = {'nonincr': 0, 'multi': 0, 'band_iff': 0, 'disjoint': 0, 'width': 0,
        'conv_b': 0, 'conv_b_short': 0, 'withhold': 0, 'contig': 0}
for trial in range(6000):
    Ps, o, s, Sx, Nf, r, c, a = rand_params()
    bl = bands(Ps, o, s, Sx, Nf, r, c, a)
    # contiguity of live set
    L = [k for k in range(1, K+1) if live(k, c, a, Ps)]
    if L and L != list(range(L[0], K+1)):
        viol['contig'] += 1
    # widths and disjointness
    for (k, lo, hi) in bl:
        if hi - lo != s*(Ps[k-1]-o): viol['width'] += 1
    for i in range(len(bl)-1):
        if not bl[i][2] < bl[i+1][1]: viol['disjoint'] += 1
    # V candidates: band edges, +-eps, random
    Vs = []
    for (k, lo, hi) in bl:
        for d in (F(-1, 10**6), F(0), F(1, 10**6)):
            Vs += [lo + d, hi + d]
        Vs.append((lo+hi)/2)
    top = Ps[-1]*Bn(K, s, Sx, Nf, r)*F(11, 10)
    Vs += [F(random.randint(1, int(top)+2)) for _ in range(15)]
    for V in Vs:
        if V <= 0: continue
        n_trials += 1
        f = [nu(Pn(n, V, s, o, Sx, Nf, r), c, a, Ps) for n in range(K+1)]
        if any(f[n+1] > f[n] for n in range(K)): viol['nonincr'] += 1
        fps = [n for n in range(K+1) if f[n] == n]
        if len(fps) > 1: viol['multi'] += 1
        inband = any(lo <= V < hi for (k, lo, hi) in bl)
        if (len(fps) == 0) != inband: viol['band_iff'] += 1
        # withholding check: solve P = V/(B_n - n s o/P) => P = (V+nso)/B_n
        for n in range(K+1):
            p = Pn(n, V, s, o, Sx, Nf, r)
            if p != 0 and V/(Bn(n, s, Sx, Nf, r) - n*s*o/p) != p: viol['withhold'] += 1
    # Prop 5(b)
    for (k, lo, hi) in bl:
        V = lo
        pre = Pn(k-1, V, s, o, Sx, Nf, r)
        if nu(pre, c, a, Ps) != k: viol['conv_b'] += 1
        short = Ps[k-1] - Pn(k, V, s, o, Sx, Nf, r)
        if short != s*(Ps[k-1]-o)/Bn(k, s, Sx, Nf, r) or short <= 0: viol['conv_b_short'] += 1
print('Part B trials (V values):', n_trials)
print('violations:', viol)

# Without B(v): o >= P_1 allowed -> can uniqueness fail?
cnt_multi = 0; cnt_tot = 0; ex = None
for trial in range(4000):
    Ps, o, s, Sx, Nf, r, c, a = rand_params(allow_o_above=True)
    if o < Ps[0]: continue
    for _ in range(20):
        V = F(random.randint(1, int(Ps[-1]*Bn(K, s, Sx, Nf, r))+2))
        f = [nu(Pn(n, V, s, o, Sx, Nf, r), c, a, Ps) for n in range(K+1)]
        fps = [n for n in range(K+1) if f[n] == n]
        cnt_tot += 1
        if len(fps) > 1:
            cnt_multi += 1
            if ex is None: ex = (float(Ps[0]), float(o), fps)
print('o>=P1 cases:', cnt_tot, 'with >1 fixed point:', cnt_multi, 'example', ex)

# Withholding economic feasibility: P(n)<o with n>=1 counted?
cnt = 0
for trial in range(3000):
    Ps, o, s, Sx, Nf, r, c, a = rand_params()
    if o == 0: continue
    for _ in range(10):
        V = F(random.randint(1, int(Ps[-1]*Bn(K, s, Sx, Nf, r))+2))
        f = [nu(Pn(n, V, s, o, Sx, Nf, r), c, a, Ps) for n in range(K+1)]
        for n in range(1, K+1):
            if f[n] == n and Pn(n, V, s, o, Sx, Nf, r) < o:
                cnt += 1
print('consistent counts n>=1 with P(n)<o (withheld shares exceed vested):', cnt)
