"""Equivalence certificates for the label-mode groups (Theorem aut(3)).
For each non-trivial group of LABFILE: BFS from the group's first start with goals = the other members (autbfs
--allgoals), then certify2 EQUIV (root -> psi(member)) for every member and check with check_cert2.
usage: python3 -I groupcerts.py LABFILE CAP THREADS [group ...]"""
import sys, os, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from certify import P, canon_track, pairkey
lab, cap, thr = sys.argv[1], sys.argv[2], sys.argv[3]
only = set(sys.argv[4:])
pres, grp, triv = {}, collections.OrderedDict(), {}
for l in open(lab):
    if l.startswith('START '):
        p = l.split(); n = p[1]; pres[n] = p[2]; g = p[p.index('group') + 1]
        grp.setdefault(g, []).append(n); triv[g] = p[-1] != '0'
def key(pr): return canon_track(*(P(x) for x in pr.split('|')))[0]
os.makedirs(HERE + '/gcert', exist_ok=True)
for g, mem in grp.items():
    if triv[g] or len(mem) < 2 or (only and g not in only): continue
    root = mem[0]; assert root == g, (g, mem[:3])
    d = HERE + '/gcert/' + g; os.makedirs(d, exist_ok=True)
    todo = [m for m in mem[1:] if not os.path.exists('%s/%s.json' % (d, m))]
    if not todo: print(g, 'done already'); continue
    open(d + '/goals.txt', 'w').write(''.join(pres[m] + '\n' for m in todo))
    out = subprocess.run([HERE + '/autbfs', '--start', pres[root], '--cap', cap, '--threads', thr, '--goals', d + '/goals.txt',
                          '--allgoals'], capture_output=True, text=True).stdout
    open(d + '/bfs.txt', 'w').write(out)
    chains, cur = {}, None
    for l in out.splitlines():
        if l.startswith('CHAIN'): cur = []
        elif l == 'END': chains[pairkey(*(P(x) for x in cur[-1].split('|')))] = cur; cur = None
        elif cur is not None and l.startswith('  '): cur.append(l.strip())
    ok = bad = 0
    for m in todo:
        k = key(pres[m])
        if k not in chains: print(g, m, 'NO CHAIN'); bad += 1; continue
        cf = '%s/%s.chain' % (d, m); open(cf, 'w').write('\n'.join(chains[k]) + '\n')
        r = subprocess.run(['python3', '-I', HERE + '/certify2.py', pres[root], pres[m], cf, '%s/%s.json' % (d, m)], capture_output=True, text=True)
        c = subprocess.run(['python3', '-I', HERE + '/check_cert2.py', '%s/%s.json' % (d, m)], capture_output=True, text=True)
        if r.returncode == 0 and c.returncode == 0 and 'all checks passed' in c.stdout: ok += 1
        else: bad += 1; print(g, m, 'FAIL', r.stdout[-200:], r.stderr[-300:], c.stdout[-200:], c.stderr[-300:])
    print('%s: %d members, %d certified, %d failed' % (g, len(mem), ok, bad), flush=True)
