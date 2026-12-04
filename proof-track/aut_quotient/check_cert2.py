"""Independent checker for segmented certificates (certify2.py); shares no code with the generator.
For each segment: the official ac-r2-v1 apply_move replays `moves` from A to exactly B; phi is an automorphism of F2
(Nielsen reduction to a basis of letters); phi(B) equals the next segment's A (or `end`) up to cyclic permutation and
inversion of each relator and the order of relators. TRIVIAL: theta is an automorphism, theta(end[j]) is
cyclically x or x^-1, and the other relator under theta has y-exponent sum +-1, so that deleting its x's leaves y^+-1
(this also forces the exponent-sum matrix of the start to have determinant +-1, i.e. trivial abelianisation). EQUIV: psi_target is an automorphism and psi_target(target) equals `end` up to the same.
usage: python3 -I check_cert2.py cert.json [...]"""
import sys, os, json
sys.path.insert(0, os.environ.get('AC_VERIFIER', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools')))  # SAIR verifier tools dir
from verifier import core

L = {'x': 1, 'X': -1, 'y': 2, 'Y': -2}
def W(s): return tuple(L[c] for c in s)
def red(w):
    st = []
    for c in w:
        if st and st[-1] == -c: st.pop()
        else: st.append(c)
    return tuple(st)
def iv(w): return tuple(-c for c in reversed(w))
def cred(w):
    w = red(w)
    while len(w) > 1 and w[0] == -w[-1]: w = w[1:-1]
    return w
def cyc_eq(a, b):
    a, b = cred(a), cred(b)
    return len(a) == len(b) and any(a[r:] + a[:r] == b for r in range(len(a) or 1))
def rel_eq(a, b): return cyc_eq(a, b) or cyc_eq(a, iv(b))
def pres_eq(P, Q): return (rel_eq(P[0], Q[0]) and rel_eq(P[1], Q[1])) or (rel_eq(P[0], Q[1]) and rel_eq(P[1], Q[0]))
def subst(img, w):
    out = []
    for c in w: out += list(img[abs(c)] if c > 0 else iv(img[abs(c)]))
    return red(out)
def expsum(w, g): return sum(1 if c == g else -1 if c == -g else 0 for c in w)
def det(P): return expsum(P[0], 1) * expsum(P[1], 2) - expsum(P[1], 1) * expsum(P[0], 2)
def aut(d):
    img = {1: W(d['x']), 2: W(d['y'])}
    a, b = img[1], img[2]
    for _ in range(100000):
        if len(a) == 1 and len(b) == 1:
            assert abs(a[0]) != abs(b[0]), 'not a basis'; return img
        best = None
        for na, nb in ((red(a + b), b), (red(a + iv(b)), b), (red(b + a), b), (red(iv(b) + a), b),
                       (a, red(b + a)), (a, red(b + iv(a))), (a, red(a + b)), (a, red(iv(a) + b))):
            if len(na) + len(nb) < len(a) + len(b) and (best is None or len(na) + len(nb) < len(best[0]) + len(best[1])): best = (na, nb)
        assert best, 'not an automorphism (Nielsen reduction stuck)'
        a, b = best
    raise AssertionError

def check(f):
    c = json.load(open(f))
    segs = c['segments']
    assert tuple(W(r) for r in segs[0]['A']) == tuple(W(r) for r in c['start']), 'first segment does not start at start'
    nmoves = 0
    for i, sg in enumerate(segs):
        st = tuple(red(W(r)) for r in sg['A'])
        for m in sg['moves']:
            assert isinstance(m, int) and 0 <= m < 14
            st = core.apply_move(st, m)
        nmoves += len(sg['moves'])
        assert st == tuple(W(r) for r in sg['B']), 'segment %d replay mismatch' % i
        img = aut(sg['phi'])
        nxt = segs[i + 1]['A'] if i + 1 < len(segs) else c['end']
        assert pres_eq(tuple(subst(img, r) for r in st), tuple(W(r) for r in nxt)), 'segment %d: phi(B) != next A' % i
    end = tuple(W(r) for r in c['end'])
    if c['kind'] == 'TRIVIAL':
        th = aut(c['theta'])
        r = cred(subst(th, end[c['primitive_relator']]))
        assert r in ((1,), (-1,)), 'theta(relator) is not x^{+-1}'
        k = expsum(subst(th, end[1 - c['primitive_relator']]), 2)
        assert k in (1, -1), 'theta(other relator) has y-exponent sum %d: <x,y | x, y^k> is not trivial' % k
        assert abs(det(tuple(W(r) for r in c['start']))) == 1, 'start does not have trivial abelianisation'
        concl = 'AC-trivial'
    else:
        ps = aut(c['psi_target'])
        assert pres_eq(tuple(subst(ps, W(r)) for r in c['target']), end), 'end != psi(target)'
        concl = 'AC-equivalent to an automorphic image of ' + '|'.join(c['target'])
    print('%s: %s is %s  [%d segments, %d official moves, all checks passed]' % (f, '|'.join(c['start']), concl, len(segs), nmoves))

for f in sys.argv[1:]:
    check(f)
