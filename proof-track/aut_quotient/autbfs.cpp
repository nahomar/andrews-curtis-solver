// autbfs: exhaustive BFS of the 2-generator AC graph MODULO Aut(F2), capped by Whitehead-minimal total length.
//
// State  = Aut(F2)-orbit of a pair of cyclic words {u, v} (also modulo inverting either word and swapping them),
//          represented by a canonical Whitehead-minimal representative (Whitehead / Higgins-Lyndon peak reduction:
//          greedy reduction by the 4 rank-2 Whitehead automorphisms x->xy^{+-1}, y->yx^{+-1} (enough up to inner
//          automorphisms, which act trivially on cyclic words), then the lexicographic minimum over the
//          length-preserving component and the 8 signed letter permutations).
// Edges  = "GS moves" on the canonical representative: u <- cycred(rot_i(u) rot_j(v^s)), s=+-1 (or the same for v),
//          i.e. bundles of elementary AC moves; the child is then canonicalised (an Aut(F2) step).
// Cap    = Whitehead-minimal total length of the child <= --cap.
// Goal   = a state with a primitive relator (then the presentation is AC-trivial: send it to x by an automorphism,
//          delete the x's of the other relator, the group is trivial so y^{+-1} is left), or a key from --goals.
//
// Soundness (Panteleev-Ushakov, arXiv 1609.00325, Lemma 3.2; standard): P ~AC Q implies phi(P) ~AC phi(Q) for phi in
// Aut(F2), since phi maps conjugation by a letter to conjugation by a word. So a chain of GS moves and automorphisms
// from P to a state with a primitive relator shows that P is AC-trivial, and a chain from P to Q shows P ~AC phi(Q)
// for some phi in Aut(F2). The search is NOT complete for the full Aut-quotient graph (edges are taken from one
// representative only, or from all minimal ones with --allreps), so a negative result proves nothing.
//
//   autbfs --start "u|v" --cap C [--max-states N] [--threads T] [--allreps] [--goals F] [--dump F] [--stop-on-goal 0|1]
//          [--allgoals]  (with --goals: do not stop at goal-set states, print a CHAIN for every one; used by groupcerts.py)
//   autbfs --starts FILE --cap C [--per-start N] ...   (label mode: one shared table over many starts, union-find groups)
// Letters: x X y Y (X = x^-1).
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <string>
#include <thread>
#include <unordered_set>
#include <vector>
using namespace std;
typedef uint64_t u64;

constexpr int BUF = 256;
struct W { int n = 0; uint8_t c[BUF]; };
static inline void push(W& w, uint8_t l) { if (w.n && (w.c[w.n - 1] ^ 1) == l) w.n--; else w.c[w.n++] = l; }
static inline void cycred(W& w) {
    int i = 0, j = w.n - 1;
    while (i < j && (w.c[i] ^ 1) == w.c[j]) i++, j--;
    if (i > 0) { int m = j - i + 1; memmove(w.c, w.c + i, m); w.n = m; } else w.n = j + 1;
    if (w.n < 0) w.n = 0;
}
static W parse(const string& s) {
    W w;
    for (char ch : s) { int l = ch == 'x' ? 0 : ch == 'X' ? 1 : ch == 'y' ? 2 : ch == 'Y' ? 3 : -1; if (l >= 0) push(w, l); }
    cycred(w); return w;
}
static string str(const W& w) { string s; for (int i = 0; i < w.n; i++) s += "xXyY"[w.c[i]]; return s; }

// Whitehead automorphisms: 0: x->xy  1: x->xY  2: y->yx  3: y->yX
static const uint8_t IMG[4][4][2] = {
    {{0, 2}, {3, 1}, {2, 255}, {3, 255}},
    {{0, 3}, {2, 1}, {2, 255}, {3, 255}},
    {{0, 255}, {1, 255}, {2, 0}, {1, 3}},
    {{0, 255}, {1, 255}, {2, 1}, {0, 3}},
};
static inline bool wh(const W& w, int k, W& o) {
    o.n = 0;
    for (int i = 0; i < w.n; i++) {
        const uint8_t* im = IMG[k][w.c[i]];
        push(o, im[0]);
        if (im[1] != 255) push(o, im[1]);
        if (o.n > BUF - 4) return false;
    }
    cycred(o); return true;
}
// length of wh(w,k) without building it twice: just build it
static inline int whlen(const W& w, int k) { W o; if (!wh(w, k, o)) return 1 << 20; return o.n; }

static uint8_t HM[8][4];
static void init_h() {
    for (int h = 0; h < 8; h++) for (int l = 0; l < 4; l++) {
        int g = l >> 1, iv = l & 1;
        if (h & 1) g ^= 1;
        int flip = g == 0 ? (h >> 1) & 1 : (h >> 2) & 1;
        HM[h][l] = (uint8_t)(g << 1 | (iv ^ flip));
    }
}
// canonical packed cyclic word (min over rotations of w and w^-1), sentinel packing; n <= 31
static inline u64 cw(const uint8_t* c, int n, const uint8_t* map) {
    u64 P = 0, Q = 0;
    for (int i = 0; i < n; i++) P = P << 2 | map[c[i]];
    for (int i = n - 1; i >= 0; i--) Q = Q << 2 | (map[c[i]] ^ 1);
    u64 mask = (n == 32) ? ~0ULL : ((1ULL << (2 * n)) - 1), best = ~0ULL;
    for (int r = 0; r < n; r++) {
        u64 a = r ? (((P << (2 * r)) | (P >> (2 * n - 2 * r))) & mask) : P;
        u64 b = r ? (((Q << (2 * r)) | (Q >> (2 * n - 2 * r))) & mask) : Q;
        a |= 1ULL << (2 * n); b |= 1ULL << (2 * n);
        if (a < best) best = a; if (b < best) best = b;
    }
    return best;
}
struct Key { u64 a, b; bool operator==(const Key& o) const { return a == o.a && b == o.b; } bool operator<(const Key& o) const { return a != o.a ? a < o.a : b < o.b; } };
struct KH { size_t operator()(const Key& k) const { u64 h = k.a * 0x9E3779B97F4A7C15ULL ^ (k.b + 0x632BE59BD9B4E019ULL) * 0xC2B2AE3D27D4EB4FULL; return h ^ (h >> 29); } };
static W unpack(u64 p) {
    W w; int n = 0; while ((p >> (2 * n + 2)) != 0) n++;  // sentinel at bit 2n
    w.n = n; for (int i = 0; i < n; i++) w.c[i] = (p >> (2 * (n - 1 - i))) & 3; return w;
}
static inline Key rawkey(const W& u, const W& v, int h) {
    u64 a = cw(u.c, u.n, HM[h]), b = cw(v.c, v.n, HM[h]);
    return a <= b ? Key{a, b} : Key{b, a};
}
static atomic<long long> COMP_OVF{0};
// Whitehead-reduce the pair; return false if minimal total > cap.
static bool wreduce(W& u, W& v, int cap) {
    W a, b, ba, bb;
    for (;;) {
        int bt = u.n + v.n, bk = -1;
        for (int k = 0; k < 4; k++) {
            if (!wh(u, k, a) || !wh(v, k, b)) continue;
            if (a.n + b.n < bt) { bt = a.n + b.n; bk = k; ba = a; bb = b; }
        }
        if (bk < 0) break;
        u = ba; v = bb;
    }
    return u.n + v.n <= cap && u.n <= 31 && v.n <= 31 && u.n > 0 && v.n > 0;
}
// minimal component (length-preserving Whitehead moves) of a minimal pair; returns members
static int COMPMAX = 512;
static void mincomp(const W& u0, const W& v0, vector<pair<W, W>>& comp) {
    comp.clear(); comp.push_back({u0, v0});
    vector<Key> seen; seen.push_back(rawkey(u0, v0, 0));
    int tot = u0.n + v0.n; W a, b;
    for (size_t q = 0; q < comp.size(); q++) {
        for (int k = 0; k < 4; k++) {
            if (!wh(comp[q].first, k, a) || !wh(comp[q].second, k, b)) continue;
            if (a.n + b.n != tot) continue;
            Key rk = rawkey(a, b, 0);
            bool f = false; for (auto& s : seen) if (s == rk) { f = true; break; }
            if (f) continue;
            if ((int)comp.size() >= COMPMAX) { COMP_OVF++; return; }
            seen.push_back(rk); comp.push_back({a, b});
        }
    }
}
static bool canon(W u, W v, int cap, Key& out) {
    if (!wreduce(u, v, cap)) return false;
    thread_local vector<pair<W, W>> comp;
    mincomp(u, v, comp);
    Key best{~0ULL, ~0ULL};
    for (auto& p : comp) for (int h = 0; h < 8; h++) { Key k = rawkey(p.first, p.second, h); if (k < best) best = k; }
    out = best; return true;
}
static bool primitive(W w) {
    W o;
    for (;;) {
        int bk = -1, bn = w.n; W bo;
        for (int k = 0; k < 4; k++) { if (!wh(w, k, o)) continue; if (o.n < bn) { bn = o.n; bk = k; bo = o; } }
        if (bk < 0) break;
        w = bo;
    }
    return w.n == 1;
}
// GS children of (u,v): replace u by cycred(rot_i(u) * rot_j(v^s)), and symmetrically.
template <class F> static void children(const W& u, const W& v, F f) {
    W ch;
    for (int side = 0; side < 2; side++) {
        const W& A = side ? v : u; const W& B = side ? u : v;
        for (int s = 0; s < 2; s++) {
            W Bs = B;
            if (s) { for (int i = 0; i < B.n; i++) Bs.c[i] = B.c[B.n - 1 - i] ^ 1; }
            for (int i = 0; i < A.n; i++) for (int j = 0; j < Bs.n; j++) {
                ch.n = 0;
                for (int t = 0; t < A.n; t++) push(ch, A.c[(i + t) % A.n]);
                for (int t = 0; t < Bs.n; t++) push(ch, Bs.c[(j + t) % Bs.n]);
                cycred(ch);
                if (ch.n == 0) continue;
                if (side == 0) f(ch, v); else f(u, ch);
            }
        }
    }
}

// global table
static vector<Key> K; static vector<uint32_t> PAR; static vector<uint8_t> DEP;
static vector<uint32_t> SLOT; static u64 SMASK = 0;
static inline u64 hk(const Key& k) { return KH()(k); }
static long long find(const Key& k) {
    u64 i = hk(k) & SMASK;
    for (;;) { uint32_t s = SLOT[i]; if (s == 0xFFFFFFFFu) return -1; if (K[s] == k) return s; i = (i + 1) & SMASK; }
}
static void rehash(u64 cap) {
    SLOT.assign(cap, 0xFFFFFFFFu); SMASK = cap - 1;
    for (uint32_t s = 0; s < K.size(); s++) { u64 i = hk(K[s]) & SMASK; while (SLOT[i] != 0xFFFFFFFFu) i = (i + 1) & SMASK; SLOT[i] = s; }
}
static uint32_t insert(const Key& k, uint32_t par, uint8_t dep) {
    if ((K.size() + 1) * 2 > SLOT.size()) rehash(SLOT.size() * 2);
    u64 i = hk(k) & SMASK; while (SLOT[i] != 0xFFFFFFFFu) i = (i + 1) & SMASK;
    uint32_t id = K.size(); SLOT[i] = id; K.push_back(k); PAR.push_back(par); DEP.push_back(dep); return id;
}
static string kstr(const Key& k) { return str(unpack(k.a)) + "|" + str(unpack(k.b)); }

// ---------------------------------------------------------------- label mode
// --starts FILE (lines: "name u|v [label]"): BFS from each start in turn in ONE shared table. A state reached that
// already belongs to an earlier start's component merges the two (union-find); states with a primitive relator mark
// their component trivial. Output: one line per start (merged group, trivial flag) and per group, plus, for each
// trivial group, the chain from its first start to a primitive state (for certify.py).
static vector<uint32_t> UF; static long long PER_START = 3000000;
static uint32_t ufind(uint32_t a) { while (UF[a] != a) a = UF[a] = UF[UF[a]]; return a; }
static void unite(uint32_t a, uint32_t b) { a = ufind(a); b = ufind(b); if (a != b) UF[max(a, b)] = min(a, b); }
static int label_mode(const string& f, int cap, int threads, bool allreps, long long maxs) {
    vector<string> names, pres, labs;
    { FILE* g = fopen(f.c_str(), "r"); char buf[512];
      while (g && fgets(buf, sizeof buf, g)) { char n[128], p[256], l[128] = ""; int r = sscanf(buf, "%127s %255s %127s", n, p, l); if (r >= 2) { names.push_back(n); pres.push_back(p); labs.push_back(r >= 3 ? l : "-"); } }
      if (g) fclose(g); }
    size_t ns = names.size(); UF.resize(ns); for (size_t i = 0; i < ns; i++) UF[i] = i;
    vector<uint32_t> COMP;            // start index of the BFS that discovered each state
    vector<long long> prim_state(ns, -1); vector<size_t> truncs; long long per_start = PER_START;
    SLOT.assign(1 << 22, 0xFFFFFFFFu); SMASK = (1 << 22) - 1;
    auto t0 = chrono::steady_clock::now();
    for (size_t si = 0; si < ns; si++) {
        size_t bar = pres[si].find('|'); Key k0;
        if (!canon(parse(pres[si].substr(0, bar)), parse(pres[si].substr(bar + 1)), 32, k0)) { printf("start %s over cap\n", names[si].c_str()); continue; }
        W cu = unpack(k0.a), cv = unpack(k0.b);
        if (cu.n + cv.n > cap) { printf("start %s canonical total %d > cap\n", names[si].c_str(), cu.n + cv.n); continue; }
        long long e = find(k0);
        if (e >= 0) { unite(si, COMP[e]); continue; }
        size_t lo = K.size(), first = lo; insert(k0, 0xFFFFFFFFu, 0); COMP.push_back(si);
        if (primitive(cu) || primitive(cv)) prim_state[si] = lo;
        int depth = 0;
        while (lo < K.size()) {
            size_t hi = K.size(); atomic<size_t> next{lo};
            vector<vector<pair<Key, uint32_t>>> found(threads); vector<vector<uint32_t>> hits(threads);
            vector<thread> th;
            for (int t = 0; t < threads; t++) th.emplace_back([&, t]() {
                unordered_set<Key, KH> local; vector<pair<W, W>> reps;
                for (;;) {
                    size_t s0 = next.fetch_add(64); if (s0 >= hi) break;
                    for (size_t s = s0; s < min(hi, s0 + 64); s++) {
                        W a = unpack(K[s].a), b = unpack(K[s].b);
                        if (allreps) mincomp(a, b, reps); else { reps.clear(); reps.push_back({a, b}); }
                        for (auto& r : reps) children(r.first, r.second, [&](const W& x, const W& y) {
                            Key k; if (!canon(x, y, cap, k)) return;
                            long long e2 = find(k);
                            if (e2 >= 0) { if (COMP[e2] != si) hits[t].push_back(COMP[e2]); return; }
                            if (local.insert(k).second) found[t].push_back({k, (uint32_t)s});
                        });
                    }
                }
            });
            for (auto& x : th) x.join();
            depth++;
            for (int t = 0; t < threads; t++) {
                for (auto c : hits[t]) unite(si, c);
                for (auto& pr : found[t]) {
                    if (find(pr.first) >= 0) continue;
                    uint32_t id = insert(pr.first, pr.second, (uint8_t)min(depth, 255)); COMP.push_back(si);
                    if (prim_state[si] < 0) { W a = unpack(pr.first.a), b = unpack(pr.first.b); if (primitive(a) || primitive(b)) prim_state[si] = id; }
                }
            }
            lo = hi;
            if (prim_state[si] >= 0) break;                       // proven trivial: stop (the trivial component is huge)
            if ((long long)(K.size() - first) >= per_start) { truncs.push_back(si); break; }
            if ((long long)K.size() >= maxs) { printf("TRUNCATED at %zu states during start %s\n", K.size(), names[si].c_str()); goto done; }
        }
        if (si % 50 == 0) { printf("[%zu/%zu] states %zu, %.0f s\n", si, ns, K.size(), chrono::duration<double>(chrono::steady_clock::now() - t0).count()); fflush(stdout); }
    }
done:
    {
        vector<long long> gsize(ns, 0); vector<char> gtriv(ns, 0);
        for (size_t s = 0; s < K.size(); s++) gsize[ufind(COMP[s])]++;
        for (size_t i = 0; i < ns; i++) if (prim_state[i] >= 0) gtriv[ufind(i)] = 1;
        for (size_t i = 0; i < ns; i++) printf("START %s %s %s group %s trivial %d\n", names[i].c_str(), pres[i].c_str(), labs[i].c_str(), names[ufind(i)].c_str(), (int)gtriv[ufind(i)]);
        int ng = 0, nt = 0;
        for (size_t i = 0; i < ns; i++) if (ufind(i) == i) {
            ng++; nt += gtriv[i];
            string mem; int cnt = 0; for (size_t j = 0; j < ns; j++) if (ufind(j) == i) { cnt++; if (cnt <= 12) mem += " " + names[j] + "(" + labs[j] + ")"; }
            printf("GROUP %s size %lld starts %d trivial %d:%s%s\n", names[i].c_str(), gsize[i], cnt, (int)gtriv[i], mem.c_str(), cnt > 12 ? " ..." : "");
        }
        for (size_t i = 0; i < ns; i++) if (prim_state[i] >= 0) {
            printf("PRIMCHAIN %s:", names[i].c_str());
            vector<uint32_t> ch; for (uint32_t s = prim_state[i]; s != 0xFFFFFFFFu; s = PAR[s]) ch.push_back(s);
            reverse(ch.begin(), ch.end()); for (auto s : ch) printf(" %s", kstr(K[s]).c_str()); printf("\n");
        }
        for (auto t : truncs) printf("START-TRUNCATED %s (per-start budget %lld)\n", names[t].c_str(), PER_START);
        printf("SUMMARY cap %d: %zu starts, %d groups, %d trivial groups, %zu states, %.0f s\n", cap, ns, ng, nt, K.size(), chrono::duration<double>(chrono::steady_clock::now() - t0).count());
    }
    return 0;
}

int main(int argc, char** argv) {
    init_h();
    string start, goalsf, dumpf, startsf; int cap = 20, threads = thread::hardware_concurrency(); long long maxs = 200000000; bool allreps = false, stop = true, allgoals = false;
    for (int i = 1; i < argc; i++) {
        string a = argv[i]; auto nx = [&]() { return string(argv[++i]); };
        if (a == "--start") start = nx(); else if (a == "--cap") cap = stoi(nx()); else if (a == "--threads") threads = stoi(nx());
        else if (a == "--max-states") maxs = stoll(nx()); else if (a == "--allreps") allreps = true; else if (a == "--goals") goalsf = nx();
        else if (a == "--dump") dumpf = nx(); else if (a == "--starts") startsf = nx(); else if (a == "--per-start") PER_START = stoll(nx()); else if (a == "--stop-on-goal") stop = stoi(nx()); else if (a == "--compmax") COMPMAX = stoi(nx()); else if (a == "--allgoals") allgoals = true;
        else { fprintf(stderr, "unknown arg %s\n", a.c_str()); return 1; }
    }
    if (cap > 32) { fprintf(stderr, "cap <= 32\n"); return 1; }
    if (!startsf.empty()) return label_mode(startsf, cap, threads, allreps, maxs);
    size_t bar = start.find('|'); W u = parse(start.substr(0, bar)), v = parse(start.substr(bar + 1));
    unordered_set<Key, KH> goals;
    if (!goalsf.empty()) {
        FILE* g = fopen(goalsf.c_str(), "r"); char buf[512]; long long n = 0, bad = 0;
        while (g && fgets(buf, sizeof buf, g)) { string s(buf); size_t b = s.find('|'); if (b == string::npos) continue; Key k;
            if (canon(parse(s.substr(0, b)), parse(s.substr(b + 1)), 32, k)) { goals.insert(k); n++; } else bad++; }
        if (g) fclose(g); fprintf(stderr, "goals: %zu keys (%lld lines, %lld over cap 32)\n", goals.size(), n, bad);
    }
    Key k0; if (!canon(u, v, 64, k0)) { fprintf(stderr, "start over cap\n"); return 1; }
    W cu = unpack(k0.a), cv = unpack(k0.b);
    printf("start %s|%s  canonical %s (total %d)  cap %d  allreps %d\n", str(u).c_str(), str(v).c_str(), kstr(k0).c_str(), cu.n + cv.n, cap, (int)allreps);
    if (cu.n + cv.n > cap) { printf("canonical start exceeds cap\n"); return 0; }
    SLOT.assign(1 << 20, 0xFFFFFFFFu); SMASK = (1 << 20) - 1;
    insert(k0, 0xFFFFFFFFu, 0);
    auto t0 = chrono::steady_clock::now();
    long long goal_id = -1; string goal_kind;
    auto check_goal = [&](uint32_t id) -> bool {
        W a = unpack(K[id].a), b = unpack(K[id].b);
        if (primitive(a) || primitive(b)) { goal_kind = "primitive"; return true; }
        if (!goals.empty() && goals.count(K[id])) { goal_kind = "goalset"; return true; }
        return false;
    };
    vector<uint32_t> hits; bool allfound = false;   // --allgoals: collect every goal-set state, report all chains
    if (check_goal(0)) { if (allgoals && goal_kind == "goalset") hits.push_back(0); else goal_id = 0; }
    size_t lo = 0; int depth = 0; bool truncated = false;
    while (lo < K.size() && goal_id < 0 && !allfound) {
        size_t hi = K.size();
        atomic<size_t> next{lo};
        vector<vector<pair<Key, uint32_t>>> found(threads);
        vector<thread> th;
        for (int t = 0; t < threads; t++) th.emplace_back([&, t]() {
            unordered_set<Key, KH> local; vector<pair<W, W>> reps;
            for (;;) {
                size_t s0 = next.fetch_add(64); if (s0 >= hi) break;
                for (size_t s = s0; s < min(hi, s0 + 64); s++) {
                    W a = unpack(K[s].a), b = unpack(K[s].b);
                    if (allreps) mincomp(a, b, reps); else { reps.clear(); reps.push_back({a, b}); }
                    for (auto& r : reps) children(r.first, r.second, [&](const W& x, const W& y) {
                        Key k; if (!canon(x, y, cap, k)) return;
                        if (find(k) >= 0) return;
                        if (local.insert(k).second) found[t].push_back({k, (uint32_t)s});
                    });
                }
            }
        });
        for (auto& x : th) x.join();
        depth++;
        size_t before = K.size();
        for (int t = 0; t < threads && goal_id < 0; t++) for (auto& pr : found[t]) {
            if (find(pr.first) >= 0) continue;
            uint32_t id = insert(pr.first, pr.second, (uint8_t)min(depth, 255));
            if (check_goal(id)) {
                if (allgoals && goal_kind == "goalset") { hits.push_back(id); if (hits.size() == goals.size()) { allfound = true; break; } }
                else { goal_id = id; if (stop) break; }
            }
            if ((long long)K.size() >= maxs) { truncated = true; break; }
        }
        double el = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
        printf("depth %d: +%zu new, total %zu, %.1f s, comp-overflow %lld\n", depth, K.size() - before, K.size(), el, COMP_OVF.load());
        fflush(stdout);
        lo = hi;
        if (truncated) break;
    }
    for (auto h : hits) {
        printf("HIT at depth %d: %s\nCHAIN (start -> goal):\n", (int)DEP[h], kstr(K[h]).c_str());
        vector<uint32_t> ch; for (uint32_t s = h; s != 0xFFFFFFFFu; s = PAR[s]) ch.push_back(s);
        reverse(ch.begin(), ch.end());
        for (auto s : ch) printf("  %s\n", kstr(K[s]).c_str());
        printf("END\n");
    }
    if (allgoals) printf("HITS %zu of %zu goal keys%s\n", hits.size(), goals.size(), allfound ? " (all found)" : "");
    if (goal_id >= 0) {
        printf("GOAL (%s) at depth %d: %s\nCHAIN (start -> goal):\n", goal_kind.c_str(), (int)DEP[goal_id], kstr(K[goal_id]).c_str());
        vector<uint32_t> ch; for (uint32_t s = goal_id; s != 0xFFFFFFFFu; s = PAR[s]) ch.push_back(s);
        reverse(ch.begin(), ch.end());
        for (auto s : ch) printf("  %s\n", kstr(K[s]).c_str());
    } else if (truncated) printf("TRUNCATED at %zu states (max-states), no goal\n", K.size());
    else printf("EXHAUSTED: component (mod Aut(F2), cap %d, GS edges%s) has %zu states, no goal\n", cap, allreps ? " from all minimal reps" : " from canonical reps", K.size());
    if (!dumpf.empty()) { FILE* d = fopen(dumpf.c_str(), "w"); for (size_t s = 0; s < K.size(); s++) fprintf(d, "%s %d\n", kstr(K[s]).c_str(), DEP[s]); fclose(d); }
    return 0;
}
