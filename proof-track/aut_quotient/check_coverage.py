"""Check that the certificates cover the claims of Theorem 1.3 (paper draft, Section 4):
(2) every class in data/trivial58.txt has certs/trivial/<name>.json of kind TRIVIAL starting at it;
(3) for every non-trivial group of data/lab26.txt, every member other than the first has
    certs/groups/<first>/<member>.json of kind EQUIV from the first member to it; 145 groups cover 780 residual classes;
(4) certs/groups/AK3/r654.json exists.
Validity of each certificate is checked separately by check_cert2.py."""
import json, os, collections, sys
D = os.path.dirname(os.path.abspath(__file__))
pres, grp, triv = {}, collections.OrderedDict(), {}
for l in open(D + '/data/lab26.txt'):
    if l.startswith('START '):
        p = l.split(); pres[p[1]] = p[2]; g = p[p.index('group') + 1]
        grp.setdefault(g, []).append(p[1]); triv[g] = p[-1] != '0'
t58 = [l.split() for l in open(D + '/data/trivial58.txt') if l.strip()]
assert len(t58) == 58
for n, pr, _ in t58:
    c = json.load(open('%s/certs/trivial/%s.json' % (D, n)))
    assert c['kind'] == 'TRIVIAL' and '|'.join(c['start']) == pr == pres[n], n
nt = [g for g in grp if not triv[g]]
res = [m for g in nt for m in grp[g] if m.startswith('r')]
assert len(nt) == 145 and len(res) == 780, (len(nt), len(res))
assert sorted(m for g in grp if triv[g] for m in grp[g]) == sorted(n for n, _, _ in t58)
n = 0
for g in nt:
    for m in grp[g][1:]:
        c = json.load(open('%s/certs/groups/%s/%s.json' % (D, g, m)))
        assert c['kind'] == 'EQUIV' and '|'.join(c['start']) == pres[g] and '|'.join(c['target']) == pres[m], (g, m)
        n += 1
assert os.path.exists(D + '/certs/groups/AK3/r654.json') and pres['r654'] == 'xxyxyXY|xxxyyyxxY'
print('coverage ok: 58 trivial classes; 145 groups covering 780 residual classes + 6 seeds; %d equivalence certificates; r654 in the AK3 group' % n)
