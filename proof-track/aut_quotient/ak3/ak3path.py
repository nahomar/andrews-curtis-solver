"""Build ONE plain sequence of official ac-r2-v1 moves from r654 = <x,y | x^2yxyx^-1y^-1, x^3y^3x^2y^-1> to exactly
AK(3) = <x,y | x^3y^-4, xyxy^-1x^-1y^-1>, with no lemma about automorphisms.

Ingredients
  * r654_to_psiak3.json: certify.py output, official moves from r654 to a state T equal to Psi(AK3) up to
    conjugation, inversion and order (Psi explicit).
  * out_swap.txt, out_yinv.txt, out_tr.txt: plainbfs chains (plain AC graph, no automorphisms) from AK3 to g(AK3)
    for the generators g of Aut(F2) used by Panteleev-Ushakov (Lemmas 3.4-3.6): sigma: x<->y, iota: y->y^-1,
    tau: y->yx.
Construction
  1. Realise each chain as exact official moves L_g: AK3 -> g(AK3) (exactly).
  2. Write Psi = g_1 o ... o g_m with g_i in {sigma, iota, tau, tau^-1} (Nielsen reduction).
  3. Psi(AK3) -> AK3: for i = m..1 apply h = g_1 o ... o g_(i-1) to a path g_i(AK3) -> AK3. Applying an automorphism h
     to a move sequence keeps products and inversions and turns conjugation by a letter l into conjugation by h(l),
     i.e. by the letters of h(l) one at a time; this is checked by replaying, not assumed.
  4. Output: r654 -> T -> Psi(AK3) (exact) -> AK3 (exact), replayed with the official apply_move.
usage (in this folder): AC_VERIFIER=.../competition/tools python3 -I ak3path.py .. r654_plain.json
  (also writes ak3_swap_plain.json, ak3_yinv_plain.json, ak3_tr_plain.json)
"""
import sys, os, json
ANC = os.path.abspath(sys.argv[1]); sys.path.insert(0, ANC)
import certify as C
core = C.core
P, S, fr, inv, cyc, rot, peel = C.P, C.S, C.fr, C.inv, C.cyc, C.rot, C.peel
AK3 = (P('xxxYYYY'), P('xyxYXY'))
R654 = (P('xxyxyXY'), P('xxxyyyxxY'))
INV_MOVE = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4, 6: 7, 7: 6, 8: 9, 9: 8, 10: 11, 11: 10, 12: 13, 13: 12}

def replay(T, ms):
    for m in ms: T = core.apply_move(T, m)
    return T
def ap(h, w): return C.ap(h, w)
def img(h, T): return (fr(ap(h, T[0])), fr(ap(h, T[1])))
def comp(a, b): return C.comp(a, b)   # a o b

def skey(w):
    s = S(w); i = S(inv(w))
    return min([s[r:] + s[:r] for r in range(len(s))] + [i[r:] + i[:r] for r in range(len(i))])
def pkey(u, v): a, b = sorted((skey(u), skey(v))); return a + '|' + b

def swap_moves(T):
    a = T[0]
    return [2, 5, 2] + C.conj_moves(0, inv(a)) + [1]          # (a,b)->(ab,b)->(ab,a^-1)->(aba^-1,a^-1)->(b,a^-1)->(b,a)

def to_exact(T, tgt):
    """official moves taking T to exactly tgt (T equal to tgt up to conjugation and inversion of relators and order)."""
    def m(a, b): return C.cyc_eq(cyc(a), cyc(b)) or C.cyc_eq(cyc(a), cyc(inv(b)))
    ms = []
    if not (m(T[0], tgt[0]) and m(T[1], tgt[1])):
        assert m(T[0], tgt[1]) and m(T[1], tgt[0]), 'not a match'
        s = swap_moves(T); ms += s; T = replay(T, s)
    for i in (0, 1):
        g, c = peel(tgt[i])
        if not C.cyc_eq(cyc(T[i]), c):
            ms.append(i); T = replay(T, [i])
        s = C.conj_moves(i, C.conj_to(T[i], c)) + C.conj_moves(i, g)
        ms += s; T = replay(T, s)
        assert T[i] == tgt[i]
    return ms, T

def gs_path(T, chain):
    """exact official moves realising a plainbfs chain; T exact with cyclically reduced relators."""
    assert pkey(*T) == chain[0]
    ms = []
    for nxt in chain[1:]:
        found = None
        for a in (0, 1):
            b = 1 - a
            for i in range(len(T[a])):
                for e in (1, -1):
                    Bs = T[b] if e == 1 else inv(T[b])
                    for j in range(len(Bs)):
                        w = cyc(rot(T[a], i) + rot(Bs, j))
                        if w and pkey(w, T[b]) == nxt: found = (a, i, e, j); break
                    if found: break
                if found: break
            if found: break
        assert found, 'no move to ' + nxt
        a, i, e, j = found
        Bs = T[1 - a] if e == 1 else inv(T[1 - a]); p = Bs[:j]
        s = C.conj_moves(a, C.conj_to(T[a], rot(T[a], i)))            # rotate r_a
        s += C.conj_moves(a, p) + [C.mul_move(a, e)] + C.conj_moves(a, inv(p))   # r_a <- r_a * p^-1 Bs p
        T2 = replay(T, s)
        g, c = peel(T2[a]); s2 = C.conj_moves(a, inv(g))               # cyclically reduce r_a
        T2 = replay(T2, s2); assert T2[a] == c and pkey(*T2) == nxt
        ms += s + s2; T = T2
    return ms, T

def map_path(h, ms):
    out = []
    for m in ms:
        if m < 6: out.append(m)
        else:
            rel = 0 if m < 10 else 1; l = core.GENS[m - (6 if m < 10 else 10)]
            out += C.conj_moves(rel, ap(h, (l,)))
    return out
def rev_path(ms): return [INV_MOVE[m] for m in reversed(ms)]

ID = {1: (1,), 2: (2,)}
G = {'s': {1: (2,), 2: (1,)}, 'i': {1: (1,), 2: (-2,)}, 't': {1: (1,), 2: (2, 1)}, 'T': {1: (1,), 2: (2, -1)}}

def gen_word(phi):
    """shortest word in s,i,t,T (composition left to right = a o b o ...) equal to phi; BFS up to length 9."""
    from collections import deque
    key = lambda f: (f[1], f[2])
    seen = {key(ID): ''}; dq = deque([ID])
    while dq:
        f = dq.popleft(); wd = seen[key(f)]
        if key(f) == key(phi): return wd
        if len(wd) >= 9: continue
        for k, g in G.items():
            nf = comp(f, g)
            if key(nf) not in seen: seen[key(nf)] = wd + k; dq.append(nf)
    raise RuntimeError('no word')

def decompose(Psi):
    """Psi = g_1 o ... o g_m, g in G, via Nielsen reduction of (Psi(x), Psi(y))."""
    NIEL = [{1: (1, 2), 2: (2,)}, {1: (1, -2), 2: (2,)}, {1: (2, 1), 2: (2,)}, {1: (-2, 1), 2: (2,)},
            {1: (1,), 2: (2, 1)}, {1: (1,), 2: (2, -1)}, {1: (1,), 2: (1, 2)}, {1: (1,), 2: (-1, 2)}]
    NINV = [1, 0, 3, 2, 5, 4, 7, 6]
    F = dict(Psi); used = []
    while len(F[1]) + len(F[2]) > 2:
        best = None
        for k, n in enumerate(NIEL):
            nf = comp(F, n); L = len(nf[1]) + len(nf[2])
            if L < len(F[1]) + len(F[2]) and (best is None or L < best[0]): best = (L, k, nf)
        assert best, 'Nielsen reduction stuck'
        _, k, F = best; used.append(k)
    # Psi o n_1 o ... o n_r = F (a signed permutation)  =>  Psi = F o n_r^-1 o ... o n_1^-1
    word = gen_word(F) + ''.join(gen_word(NIEL[NINV[k]]) for k in reversed(used))
    chk = dict(ID)
    for ch in word: chk = comp(chk, G[ch])
    assert (chk[1], chk[2]) == (Psi[1], Psi[2]), 'decomposition check failed'
    return word

def main():
    c = json.load(open('r654_to_psiak3.json'))
    assert tuple(P(r) for r in c['start']) == R654
    T = replay(R654, c['moves']); assert [S(r) for r in T] == c['final']
    Psi = {1: P(c['Psi']['x']), 2: P(c['Psi']['y'])}
    ms_all = list(c['moves'])
    s, T = to_exact(T, img(Psi, AK3)); ms_all += s
    # generator paths AK3 -> g(AK3), exact
    L = {}
    for k, f in (('s', 'out_swap.txt'), ('i', 'out_yinv.txt'), ('t', 'out_tr.txt')):
        chain = [l.strip() for l in open(f) if '|' in l]
        m1, E = gs_path(AK3, chain)
        m2, E = to_exact(E, img(G[k], AK3))
        L[k] = m1 + m2
        assert replay(AK3, L[k]) == img(G[k], AK3)
    # paths g(AK3) -> AK3, exact
    R = {k: rev_path(L[k]) for k in 'sit'}
    R['T'] = map_path(G['T'], L['t'])          # T(AK3) -> T(t(AK3)) = AK3
    for k in 'sitT': assert replay(img(G[k], AK3), R[k]) == AK3, k
    word = decompose(Psi)
    print('Psi = ' + ' o '.join(word) + '  (%d generators)' % len(word))
    for n in range(len(word), 0, -1):
        h = dict(ID)
        for ch in word[:n - 1]: h = comp(h, G[ch])
        s = map_path(h, R[word[n - 1]])
        T2 = replay(T, s); assert T2 == img(h, AK3), 'step %d' % n
        T = T2; ms_all += s
    assert T == AK3
    Tchk = replay(R654, ms_all); assert Tchk == AK3
    peak = 0; U = R654
    for m in ms_all: U = core.apply_move(U, m); peak = max(peak, len(U[0]) + len(U[1]))
    out = {'start': [S(r) for r in R654], 'target': [S(r) for r in AK3], 'moves': ms_all, 'final': [S(r) for r in AK3],
           'Psi': {'x': 'x', 'y': 'y'},
           'note': 'r654 to exactly AK(3) by official moves only; generator paths L_g from plainbfs, Psi = ' + ' o '.join(word)}
    json.dump(out, open(sys.argv[2], 'w'))
    print('ok: %d official moves from r654 to exactly AK(3), peak total length %d; |L_s|=%d |L_i|=%d |L_t|=%d'
          % (len(ms_all), peak, len(L['s']), len(L['i']), len(L['t'])))
    for k, nm in (('s', 'swap'), ('i', 'yinv'), ('t', 'tr')):
        json.dump({'start': [S(r) for r in AK3], 'target': [S(r) for r in img(G[k], AK3)], 'moves': L[k],
                   'final': [S(r) for r in img(G[k], AK3)], 'Psi': {'x': 'x', 'y': 'y'}}, open('ak3_%s_plain.json' % nm, 'w'))

main()
