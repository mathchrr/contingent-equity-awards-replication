import random
from fractions import Fraction as F
random.seed(7)
K = 12

def nu(x, c, a, Ps):
    t = max(c, x)
    return max(a, sum(1 for p in Ps if p <= t))

def live(k, c, a, Ps): return Ps[k-1] > c and k > a

# ---- Part A: W(P), step, corollary ----
viol = {'step_live': 0, 'step_nonlive': 0, 'cor_formula': 0, 'count_const': 0, 'cor_iff': 0}
neg_m_needed = 0
for trial in range(3000):
    P1 = F(random.randint(50, 500)); Ps = [P1]
    for _ in range(K-1): Ps.append(Ps[-1] + F(random.randint(1, 80)))
    o = F(random.randint(0, int(P1)-1))
    s = F(random.randint(1, 50)); Nu = F(random.randint(500, 5000)); N18 = F(random.randint(0, 500))
    uT = F(random.randint(0, 100), 1000); dS = F(random.randint(0, 900), 1000)
    c = F(random.randint(0, int(Ps[-1]))) if random.random() < 0.5 else F(0)
    a = random.randint(0, K) if random.random() < 0.4 else 0
    W1, VT, VS, CS1 = F(10**6), F(1000), F(2000), F(50)
    Nf = Nu + N18
    def W(P):
        n = nu(P, c, a, Ps)
        X = W1 - Nu*P - N18*P - n*s*(P-o) - CS1 - VS
        return uT*(Nu*P - VT) + dS*X + N18*P + n*s*(P-o)
    dT = (uT*Nu + N18)/Nf
    def m(n): return -(dS-dT) + (1-dS)*n*s/Nf
    eps = F(1, 10**9)
    for k in range(1, K+1):
        Pk = Ps[k-1]
        jump = W(Pk) - W(Pk - eps)
        # remove slope part over eps
        nb = nu(Pk - eps, c, a, Ps)
        jump_net = jump - Nf*m(nb)*eps
        if live(k, c, a, Ps):
            if jump_net != (1-dS)*s*(Pk-o): viol['step_live'] += 1
            # corollary
            liv_below = [j for j in range(1, k) if live(j, c, a, Ps)]
            lk = Ps[liv_below[-1]-1] if liv_below else F(0)
            for _ in range(5):
                P = lk + (Pk-lk)*F(random.randint(0, 999), 1000)
                if nu(P, c, a, Ps) != k-1: viol['count_const'] += 1
                J = (1-dS)*s*(Pk-o)
                if W(Pk) - W(P) != J + Nf*m(k-1)*(Pk-P): viol['cor_formula'] += 1
                if m(k-1) < 0:
                    w = J/(Nf*(-m(k-1)))
                    if (W(Pk) - W(P) > 0) != (Pk - P < w): viol['cor_iff'] += 1
                else:
                    neg_m_needed += 1
        else:
            if jump_net != 0: viol['step_nonlive'] += 1
print('Part A violations:', viol, '; cases with m_{k-1}>=0 (corollary formula with |m| invalid):', neg_m_needed)

# ---- SW static model: lower vs reversed trigger, exact endpoints ----
def states(A, Bb, Cb, n, m, Kt, reversed_):
    Su = (A - Bb - Cb)/n; Sc = (A - Bb)/(n+m)
    if not reversed_:
        unconv = n*Su > Kt; conv = n*Sc <= Kt
    else:
        unconv = n*Su < Kt; conv = n*Sc >= Kt
    return unconv, conv
bad = 0
for trial in range(3000):
    n = F(random.randint(1, 100)); m = F(random.randint(1, 50)); Kt = F(random.randint(1, 1000))
    Cb = F(random.randint(0, 2000), random.randint(1, 5)); Bb = F(random.randint(0, 500))
    x = m*Kt/n
    for rev in (False, True):
        lo, hi = Bb + Kt + min(Cb, x), Bb + Kt + max(Cb, x)
        for A in [lo - F(1, 10**6), lo, (lo+hi)/2, hi, hi + F(1, 10**6)]:
            u, cv = states(A, Bb, Cb, n, m, Kt, rev)
            none_, two = (not u and not cv), (u and cv)
            if not rev:
                exp_none = Cb > x and (Bb+Kt+x < A <= Bb+Kt+Cb)
                exp_two = Cb < x and (Bb+Kt+Cb < A <= Bb+Kt+x)
            else:
                exp_none = x > Cb and (Bb+Kt+Cb <= A < Bb+Kt+x)
                exp_two = x < Cb and (Bb+Kt+x <= A < Bb+Kt+Cb)
            if none_ != exp_none or two != exp_two: bad += 1
print('SW interval/endpoint violations:', bad)
