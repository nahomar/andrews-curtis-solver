"""Compact ("segmented") certificates from an autbfs CHAIN.

A certificate is a list of segments. Segment i: exact presentation A_i, official ac-r2-v1 moves from A_i to an exact
presentation B_i, and an automorphism phi_i of F(x,y) (images of x and y) such that phi_i(B_i) equals A_{i+1} up to
cyclic permutation and inversion of relators and their order. Lemma (Panteleev-Ushakov, arXiv 1609.00325, Lemma 3.2;
standard): P ~AC Q implies phi(P) ~AC phi(Q). Hence A_0 ~AC Phi(A_t) for an explicit automorphism Phi.
  * TRIVIAL certificates end with A_t having a relator r and an automorphism theta with theta(r) cyclically equal to x;
    then A_t is AC-trivial (send r to x, delete the x's of the other relator by multiplying with conjugates of x^{+-1},
    the group is trivial so y^{+-1} remains), hence so is A_0.
  * EQUIV certificates end with A_t equal to phi(Q) up to cyclic permutation/inversion/order, Q the target.
usage: python3 -I certify2.py "u|v" (TRIVIAL | "tu|tv") chain.txt out.json
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from certify import P, S, fr, inv, peel, cyc, rot, ap, comp, ID, canon_track, pairkey, conj_moves, apply_all, prim_aut, core

def rot_to(w, target):
    """official-move conjugator g (word) with g w g^-1 == target, for w cyclically reduced and target a rotation of w."""
    for r in range(len(w)):
        if rot(w, r) == target: return inv(w[:r])
    raise RuntimeError

def main():
    start = tuple(P(x) for x in sys.argv[1].split('|'))
    trivial = sys.argv[2] == 'TRIVIAL'
    target = None if trivial else tuple(P(x) for x in sys.argv[2].split('|'))
    chain = [tuple(P(x) for x in l.strip().split('|')) for l in open(sys.argv[3]) if '|' in l]
    segs = []
    # segment 0: start -> (cyclic reductions) and phi_0 = canonicalising automorphism of the start
    A = start; ms = []
    for j in (0, 1):
        g, c = peel(A[j])
        ms += conj_moves(j, inv(g))
    B = apply_all(A, ms)
    key, psi, _ = canon_track(*B)
    assert key == pairkey(*chain[0])
    segs.append({'A': [S(r) for r in A], 'moves': ms, 'B': [S(r) for r in B], 'phi': {'x': S(psi[1]), 'y': S(psi[2])}})
    for i in range(len(chain) - 1):
        u, v = chain[i]; nxt = pairkey(*chain[i + 1])
        found = None
        for side in (0, 1):
            Aw, Bw = (u, v) if side == 0 else (v, u)
            for s in (1, -1):
                Bs = Bw if s == 1 else inv(Bw)
                for a in range(len(Aw)):
                    for b in range(len(Bs)):
                        ch = cyc(rot(Aw, a) + rot(Bs, b))
                        if ch and canon_track(ch, Bw)[0] == nxt: found = (side, s, a, b); break
                    if found: break
                if found: break
            if found: break
        assert found, 'step %d' % i
        side, s, a, b = found
        p, q = side, 1 - side                      # relator p (index in (u, v)) is replaced, q is kept
        A = (u, v); X = A[p]; Y = A[q]
        ms = conj_moves(p, inv(X[:a]))             # X -> rot(X, a)
        Ys = Y if s == 1 else inv(Y)
        gq = inv(Ys[:b]) if s == 1 else inv(Ys[:b])
        # conjugate relator q so that (relator q)^s == rot(Ys, b): conjugating Y by c conjugates Y^-1 by c too
        ms += conj_moves(q, inv(Ys[:b]))
        mul = (2 if s == 1 else 3) if p == 0 else (4 if s == 1 else 5)
        ms.append(mul)
        T = apply_all(A, ms)
        assert T[p] == fr(rot(X, a) + rot(Ys, b)) and (T[q] if s == 1 else inv(T[q])) == rot(Ys, b), 'realisation'
        g, c = peel(T[p]); ms2 = conj_moves(p, inv(g))
        ms2 += conj_moves(q, Ys[:b])                # undo the conjugation of relator q
        T = apply_all(T, ms2); ms += ms2
        assert T[q] == Y and T[p] == cyc(rot(X, a) + rot(Ys, b))
        key, psi, _ = canon_track(*T)
        assert key == nxt
        segs.append({'A': [S(r) for r in A], 'moves': ms, 'B': [S(r) for r in T], 'phi': {'x': S(psi[1]), 'y': S(psi[2])}})
    last = chain[-1]
    out = {'start': [S(r) for r in start], 'segments': segs, 'end': [S(r) for r in last]}
    if trivial:
        j = next(j for j in (0, 1) if _isprim(last[j]))
        th, _ = prim_aut(last[j])
        out['kind'] = 'TRIVIAL'; out['primitive_relator'] = j; out['theta'] = {'x': S(th[1]), 'y': S(th[2])}
    else:
        tkey, psiQ, psiQi = canon_track(*target)
        assert tkey == pairkey(*last)
        out['kind'] = 'EQUIV'; out['target'] = [S(r) for r in target]; out['psi_target'] = {'x': S(psiQ[1]), 'y': S(psiQ[2])}
    json.dump(out, open(sys.argv[4], 'w'), indent=0)
    print('ok: %s, %d segments, %d official moves in total' % (out['kind'], len(segs), sum(len(s['moves']) for s in segs)))

def _isprim(t):
    try: prim_aut(t); return True
    except RuntimeError: return False

if __name__ == '__main__':
    main()
