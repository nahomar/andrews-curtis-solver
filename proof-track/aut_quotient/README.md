# Andrews–Curtis equivalence up to automorphisms: certificates

This folder contains the code and certificates for Theorem 1.3 of the paper draft *Short balanced presentations of the
trivial group* (Section 4, "Equivalence up to automorphisms"). **None of this proves or disproves the Andrews–Curtis
conjecture.** The certificates prove four specific statements about short presentations:

1. C6 = ⟨x,y | x²yx²y⁻², xyx⁻¹y⁻²x⁻¹y⟩ is AC-equivalent to Ψ(P1), P1 = ⟨x,y | x⁻¹y²xy⁻³, y⁻¹x²yx⁻³⟩,
   Ψ: x ↦ yx⁻²y⁻¹x⁸y⁻¹, y ↦ yx⁻⁸yx⁻⁶yx³y⁻¹. So C6 is AC-trivial if and only if P1 is.
2. 58 of the 838 residual classes of lengths 13–16 in the classification (`../proof_direction`) are AC-trivial:
   11 of length 15 and 47 of length 16, making up 40 whole components (`data/trivial58.txt`).
3. The other 780 residual classes fall into at most 145 classes under "P ~AC φ(Q) for some automorphism φ", a relation
   that preserves AC-triviality (`data/groups145.txt`).
4. ⟨x,y | x²yxyx⁻¹y⁻¹, x³y³x²y⁻¹⟩ is AC-equivalent to AK(3). `certs/groups/AK3/r654_plain.json` is a single sequence
   of 7,726 official moves from it to exactly AK(3) (peak total length 145), so no lemma about automorphisms is
   needed. (`certs/groups/AK3/r654.json` with Panteleev–Ushakov, arXiv:1609.00325, Corollary 3.8 gives a second proof.)

The negative results (no trivialisation found within a cap) depend on the search code and are not certified.

## Checking (also run by the GitHub Actions workflow `aut-quotient.yml` on every push)

    git clone https://github.com/SAIRcompetition/Andrews-Curtis && git -C Andrews-Curtis checkout a0fd6e6f52d82c93ccc06ab91d81e8fa3678256e
    export AC_VERIFIER=$PWD/Andrews-Curtis/competition/tools
    python3 check_coverage.py           # the certificates cover statements 2-4; inputs match the classification
    find certs -name '*.json' ! -name '*plain.json' | xargs python3 check_cert2.py   # 700 x "all checks passed"
    find certs -name '*plain.json' | xargs python3 check_cert.py        # the 6 plain certificates
    find certs -name '*plain.json' | xargs python3 official_verify.py  # official verify(), ~4 min

`check_cert2.py` checks a *segmented* certificate. Each segment has an exact presentation A, official ac-r2-v1 moves
from A to B (replayed with the SAIR verifier's `apply_move`), and an automorphism φ (checked by Nielsen reduction).
φ(B) must equal the next A up to cyclic reduction, rotation and inversion of relators and their order. A TRIVIAL
certificate ends with an automorphism θ sending one relator to x^±1 and the other to a word of y-exponent sum ±1, so
that deleting its x's leaves y^±1 (the checker rejects, for example, ⟨x,y | x, y³⟩). An EQUIV certificate ends with
ψ(target).

Six certificates are given as single plain move sequences that need no lemma about automorphisms. One takes the
length-15 class r020 = ⟨x,y | x²yxy⁻¹x⁻¹y⁻¹, x²y⁻³x⁻¹y²⟩ to exactly (x, y) in 694,692 official moves (peak total
length 16,192). One takes C6 to Ψ(P1) in 553 moves. One takes r654 to exactly AK(3) in 7,726 moves. The three in
`certs/ak3_generators/` take AK(3) to exactly g(AK(3)) for the generators g: x↔y, y→y⁻¹, y→yx of Aut(F2) used in
Panteleev–Ushakov's Lemmas 3.4–3.6 (84, 193 and 129 moves), an explicit check of those lemmas for AK(3).
`official_verify.py` replays all six with the official `verify()` function.

The checkers share no code with the search and certificate builders.

## Reproducing

    g++ -O3 -std=c++17 -pthread -o autbfs autbfs.cpp
    ./autbfs --start 'xxyxyxY|xyyXyxYYY' --cap 20 > out.txt        # BFS modulo Aut(F2); prints a CHAIN to a goal
    grep -A100 '^CHAIN' out.txt | grep '|' | sed 's/^ *//' > chain.txt
    python3 certify2.py 'xxyxyxY|xyyXyxYYY' TRIVIAL chain.txt cert.json && python3 check_cert2.py cert.json
    ./autbfs --starts data/starts16.txt --cap 26 --threads 8 > lab26.txt   # label mode: the groups (~25 min, 8 cores)
    python3 groupcerts.py lab26.txt 26 4                               # equivalence certificates for every group

`ak3/` rebuilds the r654 → AK(3) path: `plainbfs.cpp` is a plain search (no automorphisms) that finds the generator
paths, and `ak3path.py` composes them with an Aut-quotient chain r654 → Ψ(AK(3)) (Ψ(x) = x(yx²)⁵, Ψ(y) = yx²) by
writing Ψ as a product of generators. The exact commands are in the last step of the GitHub Actions workflow.

`autbfs.cpp` explains the method in its header. A state is the Aut(F2)-orbit of a pair of cyclic words, represented by
a Whitehead-minimal canonical pair. Edges replace a relator by the cyclic reduction of a product of rotations of the
two relators. The cap bounds the Whitehead-minimal total length.

## Data

`data/starts16.txt` lists the six presentations of Table 1 and the 838 residual classes, with their component labels
from the classification; `data/residual_classes16.txt` and `data/seeds.txt` are copies of the classification's own
output (`../proof_direction/check.py --resmap`), and `check_coverage.py` checks that `starts16.txt` agrees with them.
`data/lab26.txt` and `data/lab28.txt` are the label-mode runs at caps 26 and 28; they give
the same partition. `data/lab5_30.txt` is the cap-30 label run on the five remaining seeds. The cap-32 runs are in
`data/c4_cap32.log` (C4), `data/lab3_32.txt` (label run on P1, P2, C4), `data/c3_cap32.log` (C3) and `data/ak3_cap32.log` (AK3). No trivialisation
was found.
