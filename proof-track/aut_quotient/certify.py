"""Turn an autbfs CHAIN (canonical keys K0 -> ... -> Kt) into an explicit certificate:
   official ac-r2-v1 moves from the exact start presentation S to a presentation T, and an explicit automorphism
   Psi of F(x,y) such that the relators of T are, up to cyclic permutation and inversion, Psi(r0), Psi(r1) of the
   target presentation Q (canonical key Kt). Hence S ~AC Psi(Q) (conjugation/inversion/swap are AC moves).

usage: python3 -I certify.py "start_u|start_v" "target_u|target_v" chain.txt out.json
chain.txt: the CHAIN lines printed by autbfs (one 'u|v' per line, start first).
"""
import sys, os, json
sys.path.insert(0, os.environ.get('AC_VERIFIER', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools')))  # SAIR verifier tools dir
from verifier import core

LET = {'x': 1, 'X': -1, 'y': 2, 'Y': -2}
STR = {1: 'x', -1: 'X', 2: 'y', -2: 'Y'}
def P(s): return core.free_reduce(tuple(LET[c] for c in s if c in LET))
def S(w): return ''.join(STR[c] for c in w)
def fr(w): return core.free_reduce(tuple(w))
def inv(w): return tuple(-c for c in reversed(w))
def peel(w):
    """w freely reduced -> (gamma, c) with w = gamma c gamma^-1, c cyclically reduced."""
    i, j = 0, len(w) - 1
    while i < j and w[i] == -w[j]: i += 1; j -= 1
    return tuple(w[:i]), tuple(w[i:j + 1])
def cyc(w): return peel(fr(w))[1]
def rot(w, r): return w[r:] + w[:r]
def cyc_eq(a, b): return len(a) == len(b) and any(rot(a, r) == b for r in range(max(1, len(a))))

ID = {1: (1,), 2: (2,)}
def ap(phi, w):
    out = []
    for c in w: out.extend(phi[c] if c > 0 else inv(phi[-c]))
    return fr(out)
def comp(a, b): return {g: ap(a, b[g]) for g in (1, 2)}   # a o b
WH = [{1: (1, 2), 2: (2,)}, {1: (1, -2), 2: (2,)}, {1: (1,), 2: (2, 1)}, {1: (1,), 2: (2, -1)}]
WHI = [1, 0, 3, 2]
LC = {1: 0, -1: 1, 2: 2, -2: 3}
def hperm(h):
    def img(code):
        g, iv = code >> 1, code & 1
        if h & 1: g ^= 1
        flip = (h >> 1) & 1 if g == 0 else (h >> 2) & 1
        l = g << 1 | (iv ^ flip); return (l >> 1) + 1 if not (l & 1) else -((l >> 1) + 1)
    return {1: (img(0),), 2: (img(2),)}
PERM = [hperm(h) for h in range(8)]
def pinv(p):
    for q in PERM:
        if comp(q, p) == ID: return q
    raise RuntimeError
def code(w): return (len(w), tuple(LC[c] for c in w))
def cyc_canon(w):
    n = len(w); return min((rot(v, r) for v in (w, inv(w)) for r in range(n)), key=code)
def pairkey(u, v):
    a, b = cyc_canon(u), cyc_canon(v)
    return (a, b) if code(a) <= code(b) else (b, a)
def tot(p): return len(p[0]) + len(p[1])

def canon_track(u, v):
    """-> (key, psi, psi_inv): key = canonical pair, psi in Aut(F2) with pairkey(cyc psi(u), cyc psi(v)) == key."""
    u, v = cyc(u), cyc(v); psi, psii = dict(ID), dict(ID)
    while True:
        best = None
        for k in range(4):
            a, b = cyc(ap(WH[k], u)), cyc(ap(WH[k], v))
            if len(a) + len(b) < len(u) + len(v) and (best is None or len(a) + len(b) < best[0]): best = (len(a) + len(b), k, a, b)
        if best is None: break
        _, k, u, v = best; psi = comp(WH[k], psi); psii = comp(psii, WH[WHI[k]])
    compo = [((u, v), psi, psii)]; seen = {pairkey(u, v)}; q = 0
    while q < len(compo):
        (a0, b0), f, fi = compo[q]; q += 1
        for k in range(4):
            a, b = cyc(ap(WH[k], a0)), cyc(ap(WH[k], b0))
            if len(a) + len(b) != len(a0) + len(b0): continue
            pk = pairkey(a, b)
            if pk in seen: continue
            seen.add(pk); compo.append(((a, b), comp(WH[k], f), comp(fi, WH[WHI[k]])))
    best = None
    for (a, b), f, fi in compo:
        for p in PERM:
            k = pairkey(ap(p, a), ap(p, b))
            if best is None or (code(k[0]), code(k[1])) < (code(best[0][0]), code(best[0][1])): best = (k, comp(p, f), comp(fi, pinv(p)))
    return best

def conj_moves(rel, g):
    """official moves conjugating relator rel by the word g (g r g^-1)."""
    base = 6 if rel == 0 else 10
    return [base + core.GENS.index(c) for c in reversed(g)]
def apply_all(T, ms):
    for m in ms: T = core.apply_move(T, m)
    return T
def conj_to(W, target):
    """alpha with alpha W alpha^-1 == target (W freely reduced, target cyclically reduced, cyc(W) a rotation of target)."""
    g, c = peel(W)
    for r in range(len(c)):
        if rot(c, r) == target:
            c1 = c[:r]; return fr(inv(c1) + inv(g))
    raise RuntimeError('not conjugate')

def prim_aut(t):
    """theta, theta^-1 in Aut(F2) with cyc(theta(t)) == x (t primitive)."""
    w = cyc(t); th, thi = dict(ID), dict(ID)
    while len(w) > 1:
        best = None
        for k in range(4):
            a = cyc(ap(WH[k], w))
            if len(a) < len(w) and (best is None or len(a) < best[0]): best = (len(a), k, a)
        if best is None: raise RuntimeError('not primitive')
        _, k, w = best; th = comp(WH[k], th); thi = comp(thi, WH[WHI[k]])
    for pm in PERM:
        if ap(pm, w) == (1,): return comp(pm, th), comp(thi, pinv(pm))
    raise RuntimeError

def mul_move(i, d):   # r_i <- r_i * r_j^d
    return (2 if d == 1 else 3) if i == 0 else (4 if d == 1 else 5)

def finish_trivial(T):
    """official moves from T (one relator primitive, trivial group) to exactly (x, y)."""
    ms = []
    p = next(j for j in (0, 1) if _isprim(T[j]))
    q = 1 - p
    th, thi = prim_aut(T[p])
    while True:
        B = ap(th, T[q])
        ks = [k for k, c in enumerate(B) if abs(c) == 1]
        if not ks: break
        k = ks[-1]; sgn = 1 if B[k] > 0 else -1; R = B[k + 1:]
        g, c = peel(ap(th, T[p])); assert c in ((1,), (-1,)); eps = c[0]
        h = ap(thi, fr(inv(R) + inv(g)))
        step = conj_moves(p, h) + [mul_move(q, -sgn * eps)] + conj_moves(p, inv(h))
        T2 = apply_all(T, step)
        assert T2[p] == T[p] and len(ap(th, T2[q])) < len(B)
        T = T2; ms += step
    B = ap(th, T[q]); assert len(B) == 1 and abs(B[0]) == 2, B
    g, c = peel(ap(th, T[p])); eps = c[0]
    step = conj_moves(p, inv(ap(thi, g)))
    if eps == -1: step.append(0 if p == 0 else 1)
    if B[0] == -2: step.append(0 if q == 0 else 1)
    T = apply_all(T, step); ms += step
    assert T[p] == ap(thi, (1,)) and T[q] == ap(thi, (2,))
    for _ in range(100000):                       # Nielsen reduction of the basis with official moves
        if len(T[0]) == 1 and len(T[1]) == 1: break
        best = None
        for i in (0, 1):
            for d in (1, -1):
                for st in ([mul_move(i, d)], [i, mul_move(i, -d), i]):   # right / left multiplication
                    T2 = apply_all(T, st)
                    if len(T2[0]) + len(T2[1]) < len(T[0]) + len(T[1]) and (best is None or len(T2[0]) + len(T2[1]) < best[0]):
                        best = (len(T2[0]) + len(T2[1]), st, T2)
        assert best, 'Nielsen reduction stuck'
        ms += best[1]; T = best[2]
    if abs(T[0][0]) == 2:                         # swap (a, b) -> (b, a)
        a = T[0][0]
        st = [2, 5, 2, 6 + core.GENS.index(-a), 1]
        T2 = apply_all(T, st); assert T2 == (T[1], T[0]), (T, T2); T = T2; ms += st
    if T[0] == (-1,): ms.append(0); T = apply_all(T, [0])
    if T[1] == (-2,): ms.append(1); T = apply_all(T, [1])
    assert T == ((1,), (2,)), T
    return T, ms

def _isprim(t):
    try: prim_aut(t); return True
    except RuntimeError: return False

def main():
    start = tuple(P(x) for x in sys.argv[1].split('|')); target = None if sys.argv[2] == 'TRIVIAL' else tuple(P(x) for x in sys.argv[2].split('|'))
    chain = [tuple(P(x) for x in l.strip().split('|')) for l in open(sys.argv[3]) if '|' in l]
    T = start; moves = []
    key, Phi, Phii = canon_track(*T)
    assert key == pairkey(*chain[0]), ('start key mismatch', S(key[0]), S(key[1]))
    for i in range(len(chain) - 1):
        u, v = chain[i]; nxt = pairkey(*chain[i + 1])
        cur = [cyc(ap(Phi, T[0])), cyc(ap(Phi, T[1]))]
        def match(w):
            for j in (0, 1):
                if cyc_eq(cur[j], w): return j, 1
                if cyc_eq(cur[j], cyc(inv(w))): return j, -1
            raise RuntimeError('no relator matches')
        found = None
        for side in (0, 1):
            A, B = (u, v) if side == 0 else (v, u)
            for s in (1, -1):
                Bs = B if s == 1 else inv(B)
                for a in range(len(A)):
                    for b in range(len(Bs)):
                        ch = cyc(rot(A, a) + rot(Bs, b))
                        if not ch: continue
                        Q = (ch, B)   # the replaced relator A becomes ch, B is kept
                        if canon_track(*Q)[0] == nxt: found = (A, B, s, a, b); break
                    if found: break
                if found: break
            if found: break
        assert found, 'no GS move reaches next key at step %d' % i
        A, B, s, a, b = found
        p, ep = match(A); q, eq = match(B)
        assert p != q
        alpha = conj_to(fr(ap(Phi, T[p]) if ep == 1 else inv(ap(Phi, T[p]))), rot(A, a))
        Bs = B if s == 1 else inv(B)
        delta = eq * s
        beta = conj_to(fr(ap(Phi, T[q]) if delta == 1 else inv(ap(Phi, T[q]))), rot(Bs, b))
        h, k = ap(Phii, alpha), ap(Phii, beta)
        ms = []
        if ep == -1: ms.append(0 if p == 0 else 1)
        ms += conj_moves(p, fr(inv(k) + h))
        ms.append((2 if delta == 1 else 3) if p == 0 else (4 if delta == 1 else 5))
        ms += conj_moves(p, k)
        T2 = apply_all(T, ms)
        Ap = T[p] if ep == 1 else inv(T[p]); Bq = T[q] if delta == 1 else inv(T[q])
        assert T2[p] == fr(h + Ap + inv(h) + k + Bq + inv(k)), 'move realisation mismatch'
        T = T2; moves += ms
        key, psi, psii = canon_track(ap(Phi, T[0]), ap(Phi, T[1]))
        assert key == nxt, ('key mismatch at step', i)
        Phi = comp(psi, Phi); Phii = comp(Phii, psii)
    if sys.argv[2] == 'TRIVIAL':
        T, ms = finish_trivial(T); moves += ms
        out = {'start': [S(r) for r in start], 'target': 'TRIVIAL', 'moves': moves, 'final': [S(r) for r in T], 'chain_steps': len(chain) - 1}
        json.dump(out, open(sys.argv[4], 'w'), indent=1)
        print('certificate ok: %d official moves from %s to (x, y)' % (len(moves), sys.argv[1])); return
    tkey, psiQ, psiQi = canon_track(*target)
    assert tkey == pairkey(*chain[-1]), 'target key mismatch'
    Psi = comp(Phii, psiQ)   # T ~ Psi(target)
    img = [cyc(ap(Psi, r)) for r in target]; Tc = [cyc(r) for r in T]
    ok = any(all(cyc_eq(Tc[j], img[pi[j]]) or cyc_eq(Tc[j], cyc(inv(img[pi[j]]))) for j in (0, 1)) for pi in ((0, 1), (1, 0)))
    assert ok, 'final presentation is not Psi(target) up to conjugacy/inversion/order'
    out = {'start': [S(r) for r in start], 'target': [S(r) for r in target], 'moves': moves, 'final': [S(r) for r in T],
           'Psi': {'x': S(Psi[1]), 'y': S(Psi[2])}, 'chain_steps': len(chain) - 1}
    json.dump(out, open(sys.argv[4], 'w'), indent=1)
    print('certificate ok: %d official moves, |Psi(x)|=%d |Psi(y)|=%d, final lengths %s' % (len(moves), len(Psi[1]), len(Psi[2]), [len(r) for r in T]))

if __name__ == '__main__':
    main()
