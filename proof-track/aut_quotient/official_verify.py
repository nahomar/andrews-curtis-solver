"""Replay the plain certificates with the OFFICIAL SAIR verifier's own verify() function (not just its move code).
r020_plain.json must end at exactly (x, y); C6_P1/plain.json must end at its stated `final` state, which
check_cert.py then compares with Psi(P1). Limits are set high because these paths are far longer than challenge paths.
usage: AC_VERIFIER=.../competition/tools python3 official_verify.py cert.json [...]"""
import sys, os, json
sys.path.insert(0, os.environ.get('AC_VERIFIER', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools')))
from verifier import core
L = {'x': 1, 'X': -1, 'y': 2, 'Y': -2}
def W(s): return [L[c] for c in s]
bad = 0
for f in sys.argv[1:]:
    c = json.load(open(f))
    target = [[1], [2]] if c['target'] == 'TRIVIAL' else [W(r) for r in c['final']]
    ch = {'challenge_id': os.path.basename(f), 'move_spec_version': 'ac-r2-v1',
          'initial_relators': [W(r) for r in c['start']], 'target_relators': target}
    lim = {'max_path_length': 10**8, 'max_total_relator_length': 10**8, 'max_work': 10**15}
    r = core.verify(ch, c['moves'], 'ac-r2-v1', lim)
    what = '(x, y)' if c['target'] == 'TRIVIAL' else 'its stated final state'
    print('%s: official verify() from %s to %s: ok=%s, %s moves, peak total length %s' % (
        f, '|'.join(c['start']), what, r['ok'], r.get('length'), r.get('peak_total_relator_length')))
    bad += not r['ok']
sys.exit(1 if bad else 0)
