"""Independent checker for certificates written by certify.py (shares no code with it).
Checks: (1) the official ac-r2-v1 verifier's apply_move replays `moves` from `start` to exactly `final`;
(2) Psi = (x -> Psi_x, y -> Psi_y) is an automorphism of F(x,y) (Nielsen reduction of the pair to a basis of
letters); (3) each relator of `final` is a cyclic permutation of Psi(r) or Psi(r)^-1 for the relators r of `target`,
matched bijectively. Then start ~AC final ~AC Psi(target).
usage: python3 -I check_cert.py cert.json [...]"""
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
def same_cyclic(a, b):
    a, b = cred(a), cred(b)
    if len(a) != len(b): return False
    return any(a[r:] + a[:r] == b for r in range(len(a) or 1))
def subst(img, w):
    out = []
    for c in w: out += list(img[abs(c)] if c > 0 else iv(img[abs(c)]))
    return red(out)
def is_basis(a, b):
    """Nielsen reduction: (a, b) is a basis of F2 iff it reduces to two single letters on different generators."""
    a, b = red(a), red(b)
    for _ in range(100000):
        if len(a) == 1 and len(b) == 1: return abs(a[0]) != abs(b[0])
        best = None
        for na, nb in ((red(a + b), b), (red(a + iv(b)), b), (red(b + a), b), (red(iv(b) + a), b),
                       (a, red(b + a)), (a, red(b + iv(a))), (a, red(a + b)), (a, red(iv(a) + b))):
            if len(na) + len(nb) < len(a) + len(b) and (best is None or len(na) + len(nb) < len(best[0]) + len(best[1])): best = (na, nb)
        if best is None: return False
        a, b = best
    return False

for f in sys.argv[1:]:
    c = json.load(open(f))
    st = tuple(W(r) for r in c['start'])
    st = (red(st[0]), red(st[1]))
    for m in c['moves']:
        assert 0 <= m < 14
        st = core.apply_move(st, m)
    ok1 = st == tuple(W(r) for r in c['final'])
    if c['target'] == 'TRIVIAL':
        okT = ok1 and st == ((1,), (2,))
        print('%s: start %s -> (x, y) | replay %s, ends at exactly (x, y) %s | %d moves' % (f, '|'.join(c['start']), ok1, okT, len(c['moves'])))
        if not okT: sys.exit(1)
        continue
    img = {1: W(c['Psi']['x']), 2: W(c['Psi']['y'])}
    ok2 = is_basis(img[1], img[2])
    tgt = [subst(img, W(r)) for r in c['target']]
    fin = list(st)
    def match(i, j): return same_cyclic(fin[i], tgt[j]) or same_cyclic(fin[i], iv(tgt[j]))
    ok3 = (match(0, 0) and match(1, 1)) or (match(0, 1) and match(1, 0))
    print('%s: start %s -> target %s | replay %s, Psi automorphism %s, final = Psi(target) up to conj/inv/order %s | %d moves'
          % (f, '|'.join(c['start']), '|'.join(c['target']), ok1, ok2, ok3, len(c['moves'])))
    if not (ok1 and ok2 and ok3): sys.exit(1)
