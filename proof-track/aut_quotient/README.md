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
4. ⟨x,y | x²yxyx⁻¹y⁻¹, x³y³x²y⁻¹⟩ is AC-equivalent to AK(3). This uses certificate `certs/groups/AK3/r654.json`
   together with Panteleev–Ushakov, arXiv:1609.00325, Corollary 3.8.

The negative results (no trivialisation found within a cap) depend on the search code and are not certified.

## Checking (also run by the GitHub Actions workflow `aut-quotient.yml` on every push)

    git clone https://github.com/SAIRcompetition/Andrews-Curtis && git -C Andrews-Curtis checkout a0fd6e6f52d82c93ccc06ab91d81e8fa3678256e
    export AC_VERIFIER=$PWD/Andrews-Curtis/competition/tools
    python3 check_coverage.py                                  # the certificates cover statements 2-4
    find certs -name '*.json' ! -name '*plain.json' | xargs python3 check_cert2.py   # 700 x "all checks passed"
    python3 check_cert.py certs/C6_P1/plain.json certs/trivial/r020_plain.json
    python3 official_verify.py certs/C6_P1/plain.json certs/trivial/r020_plain.json  # official verify(), ~4 min

`check_cert2.py` checks a *segmented* certificate. Each segment has an exact presentation A, official ac-r2-v1 moves
from A to B (replayed with the SAIR verifier's `apply_move`), and an automorphism φ (checked by Nielsen reduction).
φ(B) must equal the next A up to rotation and inversion of relators and their order. A TRIVIAL certificate ends with
an automorphism θ sending one relator to x^±1; an EQUIV certificate ends with ψ(target).

Two certificates are also given as single plain move sequences that need no lemma about automorphisms. One takes the
length-15 class r020 = ⟨x,y | x²yxy⁻¹x⁻¹y⁻¹, x²y⁻³x⁻¹y²⟩ to exactly (x, y) in 694,692 official moves (peak total
length 16,192). The other takes C6 to Ψ(P1) in 553 moves. `official_verify.py` replays both with the official
`verify()` function.

The checkers share no code with the search and certificate builders.

## Reproducing

    g++ -O3 -std=c++17 -pthread -o autbfs autbfs.cpp
    ./autbfs --start 'xxyxyxY|xyyXyxYYY' --cap 20 > out.txt        # BFS modulo Aut(F2); prints a CHAIN to a goal
    grep -A100 '^CHAIN' out.txt | grep '|' | sed 's/^ *//' > chain.txt
    python3 certify2.py 'xxyxyxY|xyyXyxYYY' TRIVIAL chain.txt cert.json && python3 check_cert2.py cert.json
    ./autbfs --starts data/starts16.txt --cap 26 --threads 8 > lab26.txt   # label mode: the groups (~25 min, 8 cores)
    python3 groupcerts.py lab26.txt 26 4                               # equivalence certificates for every group

`autbfs.cpp` explains the method in its header. A state is the Aut(F2)-orbit of a pair of cyclic words, represented by
a Whitehead-minimal canonical pair. Edges replace a relator by the cyclic reduction of a product of rotations of the
two relators. The cap bounds the Whitehead-minimal total length.

## Data

`data/starts16.txt` lists the six presentations of Table 1 and the 838 residual classes, with their component labels
from the classification. `data/lab26.txt` and `data/lab28.txt` are the label-mode runs at caps 26 and 28; they give
the same partition. `data/lab5_30.txt` and `data/c4_cap32.log` hold the cap-30 and cap-32 runs on the five remaining
seeds; no trivialisation was found.
