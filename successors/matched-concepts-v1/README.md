# Matched concept comparisons v1

Last updated: 2026-11-16

This successor checks two prerequisite boundaries for the unchanged AE-02
concept model: nonnegative installed mass and identical transport tasks before
ranking. It does not add aircraft physics or establish global feasibility.

The original material validator omits `joint_kg`. Setting it to -100 kg is
accepted for the existing d010 fixture, subtracting 145 kg from the inventory
and reducing required energy by 8,771.226 Wh. The modeled screen still passes.
The successor rejects that input before calling the calculation, then audits
every installed component and mass closure for all accepted inputs. A declared
zero component is kept explicit; it is not a verified massless physical part.

The original `select`/`pareto` helpers accept result rows without a common task.
For the same hardware, shortening the example route from 20 to 10 km while
retaining its mission label lets the shorter task dominate energy selection.
A mission ID alone therefore cannot establish comparability. The successor
binds the full supplied mission, ablation and exact model/source boundary.
Designs/materials may vary within that context; a changed payload, weather,
reserve, pack assumption or ablation requires a separate comparison.

From the repository root, without installation:

```sh
PYTHONPATH=src:successors/matched-concepts-v1 python3.12 -m unittest discover -s successors/matched-concepts-v1/tests
python3.12 successors/matched-concepts-v1/diagnose.py --check
```

The Python API is:

```python
from matched_concepts import evaluate, compare

rows = [evaluate(mission, architecture_by_id[design["architecture"]], design,
                 material_by_id[design["material"]]) for design in designs]
summary = compare(rows, objective="energy")
```

Each row retains the original numerical fields and modeled pass/fail/unsupported
status, plus source/input/context and result hashes. `compare` requires these
source-bound successor rows with unique design IDs. It rejects changed records,
different mission assumptions, mixed ablations and unsupported producer versions.
Legacy rows must be recomputed from their inputs; missing context is never
guessed. Raw mission metadata is included in the task identity, so callers must
resolve even apparently harmless differences explicitly rather than having them
silently normalized away. Unsigned hashes identify records, not their authentic
origin or proof that a third party executed the claimed code.

At comparison admission, component completeness, nonnegative mass, mass closure
and mission/reserve energy closure are rechecked even if someone recomputed an
unsigned result hash. Hash identity alone cannot replace these physical invariants.
Comparison summaries retain every submitted row and its screen-status count.
Only modeled-pass rows enter the unchanged objective and Pareto helpers. An
empty/no-pass set has no selected design. There is no new utility function,
reranking across unequal tasks, empirical material ranking or safety approval.

The [exploratory protocol](protocol.json) retains both counterexamples and a
compact [720-candidate diagnostic](results/diagnostic.json): five separate
ablation contexts over the existing 144-design grid. It checks every original
numerical field and within-context selection/Pareto result exactly, retaining
ordered result digests instead of duplicating old ledgers. These reuse authored
inputs already observed in the original study; they are not independent missions.

All new source/tests lie outside frozen discovery. Original pilot/main source,
outcomes and historical selections remain unchanged. Global feasibility remains
`insufficiently_modeled`; transition, fatigue, fault behavior, complete load
paths and physical evidence remain unresolved as stated by the original model.
