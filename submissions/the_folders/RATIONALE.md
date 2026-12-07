<!-- ============================================================
     RATIONALE.md — team the-folders — Binder Challenge 2026
     Target: microcystin-LR

     FORMAT (submission spec):
       - The five "##" sections below are REQUIRED, with these exact names.
       - 500-800 words total.
       - "What would prove us wrong" is written BEFORE any data exists.

     v4 (2026-12-07): Filtering thresholds filled and dated; pilot runs
     disclosed; Target face and Approach shortened to fit the word cap.
     ============================================================ -->

# RATIONALE — the-folders — microcystin-LR

## Target face

**Decision (2026-11-02): target the conserved face of MC-LR, anchoring on Adda, with a complementary contact on the D-Glu carboxylate.**

Adda is the largest hydrophobic and aromatic surface on the toxin and is conserved across microcystin congeners, so it offers both binding energy and generality. The D-Glu carboxylate adds a charged, directional contact that hydrophobic packing alone cannot supply.

We deliberately avoid the variable positions 2 and 4: binding them would buy congener specificity at the cost of detecting other microcystins. With a binder of 70–100 aa, one contiguous interface along Adda is also more designable than several distant footprints.

Cross-reactivity with MC-RR, MC-YR and Adda-bearing nodularins is expected and will need experimental testing.

## Approach

Backbones come from **RFdiffusion3**, which models the ligand explicitly and conditions burial atom by atom. Our design variable is therefore not *which segment* to target but *which atoms to bury*: the three designs are three burial maps on one face.

MC-LR is placed in the PP1-bound conformation (1FJM, 2.1 Å): our binding mode mirrors PP1's — a hydrophobic groove along Adda with polar contacts on the conserved edge. 1LCM is an NMR minimized average whose single conformer may not be populated in the flexible distal segment. **No distal atom is fixed**, so RF3 samples the tail. One modelling caveat: `O12`, the second D-Glu carboxylate oxygen, is absent from the deposited structure and was placed by trigonal geometry, yet it is buried and declared an acceptor in d1.

Geometry follows the energy budget: ≈ −12.3 kcal/mol at 1 nM, which no single segment supplies. The distal segment carries the most apolar surface but also every rotatable bond; the diene and proximal segments are already ordered within the macrocycle, so extending the groove there adds surface at no conformational cost.

The device is **single-use**, allowing an extended groove but not full encapsulation: the competitive readout needs the tracer displaced, so one face stays exposed.

Sequences come from **LigandMPNN**, cysteine excluded globally to prevent Michael addition to Mdha and any disulfide. Designs are co-folded with and without ligand in **Boltz**, then re-predicted in **AlphaFold 3**, so two predictors must agree. Pseudocycle scaffolds (An et al. 2024) were tried and dropped: they need a resampling round we cannot test in one round.

## Filtering

Thresholds were fixed on 2026-12-07, before the production runs. Three pilot designs preceded them; the pilots established that per-atom conditioning works and that over-closure is a risk, but no threshold below is derived from their values. Anchors are PP1's own burial of MC-LR and the brief's constraints.

| Metric | Threshold | Date | Reason |
|---|---|---|---|
| Cysteine count | 0 | 2026-12-07 | Electrophilic Mdha; no covalent trap |
| Cys S → `DAM 7 CB` | subsumed | 2026-12-07 | No cysteine anywhere, so no sulfur to measure |
| Ligand SASA in complex | **> 200 Å²** | 2026-12-07 | Encapsulated ligand cannot be loaded |
| Buried-group burial | **≥ 90 %** | 2026-12-07 | PP1 reaches 94–96 % on the segments it engages |
| D-Glu carboxylate contact | **≥ 1 H-bond ≤ 3.5 Å** | 2026-12-07 | Sole directional filter vs hydrophobic false positives |
| ipTM | **≥ 0.8**, both predictors | 2026-12-07 | Interface confidence |
| Ligand RMSD, Boltz vs AF3 | **≤ 2.0 Å** | 2026-12-07 | Tail unfixed; predictors may diverge |
| Shape complementarity | **≥ 0.60** | 2026-12-07 | Required by the brief |
| Length | **70–100 aa** | 2026-12-07 | Below ~60 aa backbones get floppy |

Metrics that eliminated designs are reported in `metrics.csv`, unflattering ones included.

## The three

The three differ by burial map, not by target segment.

| Rank | design_id | Burial map | Hypothesis tested |
|---|---|---|---|
| 1 | `the-folders_d1` | Full Adda length buried on three faces, fourth exposed; one carboxylate contacted | Affinity from surface, specificity from one directional contact |
| 2 | `the-folders_d2` | Distal buried, C9 methoxy H-bonded, macrocycle exposed | Designability first — the fallback |
| 3 | `the-folders_d3` | Proximal and diene buried, distal partly exposed, both carboxylates contacted | Specificity first, with enough surface to stay viable |

## What would prove us wrong

**Micromolar affinity despite high computed burial** would mean our surface budget overestimated what buried area buys, or underestimated the cost of ordering the distal tail. **Equal binding to an Adda-free hydrophobic control** would mean we built a grease trap and the carboxylate discriminates nothing. **No tracer displacement despite measurable affinity** would mean the pocket is kinetically closed and one exposed face was not enough. **Affinity collapsing between buffer and lake water** would mean ionic strength screens the polar contact, and we should have rested on shape rather than charge.

---

<!-- Hard constraints from the brief — final check (internal, not prose)

- [ ] Buried pocket, shape complementarity and buried SASA reported
- [ ] No cysteine near the ligand
- [ ] Stable and soluble in *E. coli*, no disulfide bonds
- [ ] One free site for signal output / split
- [ ] Sequences with no tag, no `X`, no non-standard residue
- [ ] Exactly three designs, `design_id` consistent across all files
- [ ] 500–800 words
-->
