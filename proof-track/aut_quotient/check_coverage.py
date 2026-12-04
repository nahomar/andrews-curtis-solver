"""Check that the certificates cover the claims of Theorem 1.3 (paper draft, Section 4):
(2) every class in data/trivial58.txt has certs/trivial/<name>.json of kind TRIVIAL starting at it;
(3) for every non-trivial group of data/lab26.txt, every member other than the first has
    certs/groups/<first>/<member>.json of kind EQUIV from the first member to it; 145 groups cover 780 residual classes;
(4) certs/groups/AK3/r654.json exists, and certs/groups/AK3/r654_plain.json is a plain move sequence from r654 to exactly
    AK3 (its moves are replayed by check_cert.py and official_verify.py).
It also ties the inputs to the classification of ../proof_direction: data/starts16.txt must be exactly the six seeds
(data/seeds.txt) followed by the 838 residual classes of data/residual_classes16.txt, the file written by
../proof_direction/check.py --resmap (compared byte for byte with ../proof_direction/data when that folder is present).
It checks that every start has exponent-sum determinant +-1, that the 58 trivial classes are 11 of length 15 and 47 of
length 16 and make up 40 entire components, and that r654 is alone in its component R212 and is the only residual class
outside the AK3 component in the group of AK3.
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
c = json.load(open(D + '/certs/groups/AK3/r654_plain.json'))
assert '|'.join(c['start']) == pres['r654'] and c['final'] == c['target'] == ['xxxYYYY', 'xyxYXY'] and c['Psi'] == {'x': 'x', 'y': 'y'}
# --- ties to the classification (Section 3) ---
for f in ('residual_classes16.txt', 'seeds.txt'):
    other = os.path.join(D, '..', 'proof_direction', 'data', f)
    if os.path.exists(other):
        assert open(other, 'rb').read() == open(D + '/data/' + f, 'rb').read(), f + ' differs from ../proof_direction'
rescls = [l.split() for l in open(D + '/data/residual_classes16.txt') if l.strip()]
seeds = [l.split() for l in open(D + '/data/seeds.txt') if l.strip()]
starts = [l.split() for l in open(D + '/data/starts16.txt') if l.strip()]
assert len(rescls) == 838 and len(seeds) == 6 and len(starts) == 844
for (nm, pr, lab), (_, u, v, sn) in zip(starts[:6], seeds):
    assert nm == lab == sn and pr == u + '|' + v, nm
for i, ((nm, pr, lab), (ln, u, v, comp)) in enumerate(zip(starts[6:], rescls)):
    assert nm == 'r%03d' % (i + 1) and pr == u + '|' + v and lab == comp and int(ln) == len(u) + len(v), nm
assert {nm: pr for nm, pr, _ in starts} == pres, 'lab26 starts differ from starts16'
L = {'x': 1, 'X': -1, 'y': 2, 'Y': -2}
def es(w, g): return sum(1 if L[c] == g else -1 if L[c] == -g else 0 for c in w)
for nm, pr, _ in starts:
    a, b = pr.split('|')
    assert abs(es(a, 1) * es(b, 2) - es(b, 1) * es(a, 2)) == 1, nm + ': determinant not +-1'
comp_of = {nm: lab for nm, _, lab in starts}
members = collections.defaultdict(set)
for nm, _, lab in starts[6:]: members[lab].add(nm)
tn = set(n for n, _, _ in t58)
lens = collections.Counter(len(pres[n]) - 1 for n in tn)
assert lens == {15: 11, 16: 47}, lens
tcomps = set(comp_of[n] for n in tn)
assert len(tcomps) == 40 and all(members[cl] <= tn for cl in tcomps), 'trivial classes are not 40 entire components'
assert members['R212'] == {'r654'}
ak = [g for g in grp if 'AK3' in grp[g]][0]
assert [m for m in grp[ak] if m.startswith('r') and comp_of[m] != 'AK3'] == ['r654']
print('classification ties ok: starts16 = seeds + residual_classes16 (838); all 844 starts have determinant +-1; '
      '58 trivial = 11 of length 15 + 47 of length 16 = 40 entire components; r654 alone in R212')
print('coverage ok: 58 trivial classes; 145 groups covering 780 residual classes + 6 seeds; %d equivalence certificates; r654 in the AK3 group, plain path r654 -> AK3' % n)
