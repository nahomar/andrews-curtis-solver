// Plain breadth-first search of the 2-generator AC graph on exact cyclic words (NO automorphisms, NO letter
// permutations). A state is a pair of cyclically reduced words modulo rotation and inversion of each word and the
// order of the pair. An edge replaces one relator t by cycred(rot_i(t) * rot_j(o^{+-1})), o the other relator.
// Prints the chain of states from the start to the first goal state found.
//   plainbfs START GOALFILE CAP [MAXSTATES]     (START and goal lines are "u|v" in x X y Y)
#include <string>
#include <vector>
#include <unordered_map>
#include <unordered_set>
#include <fstream>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cctype>
using namespace std;
static string inv(const string& w) { string r(w.rbegin(), w.rend()); for (auto& c : r) c = isupper(c) ? tolower(c) : toupper(c); return r; }
static bool cancel(char a, char b) { return a != b && tolower(a) == tolower(b); }
static string fred(const string& w) { string s; for (char c : w) { if (!s.empty() && cancel(s.back(), c)) s.pop_back(); else s.push_back(c); } return s; }
static string cred(const string& w) { string s = fred(w); size_t i = 0, j = s.size(); while (j - i >= 2 && cancel(s[i], s[j - 1])) { i++; j--; } return s.substr(i, j - i); }
static string canon1(const string& w) {
    string best = w, iw = inv(w);
    for (size_t r = 0; r < w.size(); r++) { string a = w.substr(r) + w.substr(0, r), b = iw.substr(r) + iw.substr(0, r); if (a < best) best = a; if (b < best) best = b; }
    return best;
}
static string key(const string& u, const string& v) { string a = canon1(u), b = canon1(v); if (b < a) swap(a, b); return a + "|" + b; }
int main(int argc, char** argv) {
    if (argc < 4) { fprintf(stderr, "usage: plainbfs START GOALFILE CAP [MAXSTATES]\n"); return 2; }
    string st = argv[1]; size_t cap = atoi(argv[3]); size_t maxs = argc > 4 ? atoll(argv[4]) : 200000000;
    auto split = [](const string& s) { auto p = s.find('|'); return make_pair(s.substr(0, p), s.substr(p + 1)); };
    unordered_set<string> goals; { ifstream f(argv[2]); string l; while (getline(f, l)) if (l.find('|') != string::npos) { auto [a, b] = split(l); goals.insert(key(cred(a), cred(b))); } }
    auto [s0, s1] = split(st); string k0 = key(cred(s0), cred(s1));
    unordered_map<string, string> par; par.reserve(1 << 20); par[k0] = "";
    vector<string> cur{k0}; string hit = goals.count(k0) ? k0 : "";
    for (int d = 1; hit.empty() && !cur.empty() && par.size() < maxs; d++) {
        vector<string> nxt;
        for (auto& k : cur) {
            auto [u, v] = split(k);
            for (int a = 0; a < 2 && hit.empty(); a++) {
                const string& t = a ? v : u; const string& o = a ? u : v;
                string oi = inv(o);
                for (size_t i = 0; i < t.size() && hit.empty(); i++) {
                    string rt = t.substr(i) + t.substr(0, i);
                    for (int sgn = 0; sgn < 2 && hit.empty(); sgn++) {
                        const string& oo = sgn ? oi : o;
                        for (size_t j = 0; j < oo.size(); j++) {
                            string w = cred(rt + oo.substr(j) + oo.substr(0, j));
                            if (w.empty() || w.size() + o.size() > cap) continue;
                            string nk = key(w, o);
                            if (par.emplace(nk, k).second) { nxt.push_back(nk); if (goals.count(nk)) { hit = nk; break; } }
                        }
                    }
                }
            }
            if (!hit.empty()) break;
        }
        fprintf(stderr, "depth %d: +%zu, total %zu\n", d, nxt.size(), par.size());
        cur.swap(nxt);
    }
    if (hit.empty()) { printf("NOGOAL states %zu\n", par.size()); return 1; }
    vector<string> ch; for (string k = hit; !k.empty(); k = par[k]) ch.push_back(k);
    reverse(ch.begin(), ch.end());
    printf("CHAIN %zu\n", ch.size()); for (auto& k : ch) printf("%s\n", k.c_str());
    return 0;
}
