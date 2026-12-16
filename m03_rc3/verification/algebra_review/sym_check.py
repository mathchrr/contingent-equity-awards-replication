import sympy as sp

# ---- Section 3 identity and Prop 1 slope ----
P, Nu, N18, uT, dS, n, s, o, W1, VT, VS, CS1, C180, C250, CS0, dB = sp.symbols(
    'P N_u N_18 u_T d_S n s o W_1 V_T V_S C_S1 C18_0 C25_0 C_S0 dB', real=True)
C181 = N18*P
C251 = n*s*(P - o)
X = W1 - Nu*P - C181 - C251 - CS1 - VS
g1 = (1-uT)*(Nu*P - VT)
g2 = (1-dS)*X
g3 = uT*(Nu*P - VT) + dS*X + (C181 - C180) + (C251 - C250) + (CS1 - CS0) + dB
W0 = VT + VS + C180 + C250 + CS0
G = W1 - W0
print('sum identity - (G+dB):', sp.simplify(g1+g2+g3 - (G+dB)))

Nf = Nu + N18
dT = (uT*Nu + N18)/Nf
slope = sp.diff(g3, P)/Nf
m_n = -(dS - dT) + (1-dS)*n*s/Nf
print('slope - m_n:', sp.simplify(slope - m_n))
nstar = (dS-dT)*Nf/((1-dS)*s)
print('m_n at n=nstar:', sp.simplify(m_n.subs(n, nstar)))

# ---- Prop 2 step ----
Pk = sp.symbols('P_k', positive=True)
k = sp.symbols('k', integer=True, positive=True)
J = (g3.subs(n, k) - g3.subs(n, k-1)).subs(P, Pk)
print('J_k - (1-dS)s(Pk-o):', sp.simplify(J - (1-dS)*s*(Pk-o)))

# ---- Corollary ----
Nf_, m_, Pv = sp.symbols('Nf m P', real=True)
# W affine on [l,Pk) with slope Nf*m, jump J at Pk
Wk = sp.Function('W')
# W(Pk) - W(P) = J + Nf*m*(Pk-P); with m<0 => J - Nf|m|(Pk-P)
expr = J + Nf_*m_*(Pk-Pv)
w = J/(Nf_*(-m_))
print('root of expr at Pk-P = w:', sp.simplify(expr.subs(Pv, Pk - w)))

# ---- Section 5: P(n), mediant, withholding ----
V, Sx, r, Nf2 = sp.symbols('V S_x r N_f', positive=True)
def A(n_): return V + n_*s*o
def B(n_): return Sx/r + Nf2 + n_*s
def Pn(n_): return A(n_)/B(n_)
print('parent-price form:', sp.simplify(r*(V+n*s*o)/(Sx + r*(Nf2+n*s)) - Pn(n)))
print('mediant identity:', sp.simplify((Pn(n+1)-o) - B(n)/(B(n)+s)*(Pn(n)-o)))
Pw = sp.symbols('Pw', positive=True)
sol = sp.solve(sp.Eq(Pw, V/(B(n) - n*s*o/Pw)), Pw)
print('withholding solutions:', [sp.simplify(x - Pn(n)) for x in sol])

# ---- Prop 4 band ----
lo = Pk*B(k-1) - (k-1)*s*o
hi = Pk*B(k) - k*s*o
print('band width - s(Pk-o):', sp.simplify(hi-lo - s*(Pk-o)))
print('P(k-1) at lo - Pk:', sp.simplify(Pn(k-1).subs(V, lo) - Pk))
print('P(k) at hi - Pk:', sp.simplify(Pn(k).subs(V, hi) - Pk))
Pk1 = sp.symbols('P_k1', positive=True)
lo_next = Pk1*B(k) - k*s*o
print('lo_{k+1} - hi_k:', sp.factor(sp.simplify(lo_next - hi)))

# ---- Prop 5(b) shortfall ----
print('Pk - P(k) at lo - s(Pk-o)/B_k:', sp.simplify(Pk - Pn(k).subs(V, lo) - s*(Pk-o)/B(k)))

# ---- SW mapping ----
nn, m, K, Cb, Ab, Bb = sp.symbols('n m K Cbar A Bbar', positive=True)
Su = (Ab - Bb - Cb)/nn
Sc = (Ab - Bb)/(nn+m)
subsmap = {nn: B(k-1), m: s, K: Pk*B(k-1), Cb: s*o}
Akm1 = A(k-1)
# A - Bbar - Cbar -> A_{k-1}  => A - Bbar = A_{k-1} + s o
Su_m = Akm1/B(k-1)
Sc_m = (Akm1 + s*o)/(B(k-1)+s)
print('S^u map:', sp.simplify(Su_m - Pn(k-1)), ' S^c map:', sp.simplify(Sc_m - Pn(k)))
print('mK/n - Cbar mapped:', sp.simplify((m*K/nn - Cb).subs(subsmap) - s*(Pk-o)))
# reversed-trigger none interval in A-Bbar: [K + Cbar, K + mK/n)
# A - Bbar = A_{k-1} + s o = V + k s o
lowV = sp.solve(sp.Eq(V + k*s*o, (K + Cb).subs(subsmap)), V)[0]
highV = sp.solve(sp.Eq(V + k*s*o, (K + m*K/nn).subs(subsmap)), V)[0]
print('SW reversed-none lower - band lo:', sp.simplify(lowV - lo), '; upper - band hi:', sp.simplify(highV - hi))
