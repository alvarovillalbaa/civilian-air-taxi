# AE-02: conditional aircraft concept trade space

Last updated: 2026-11-05

This workbench answers a bounded question: how do three hypothetical eVTOL
architectures rank under matched transport assumptions and explicitly incomplete
models? It does not design or qualify an aircraft. The eVTOL branch is selected
for detailed screening; a separate buoyancy lower bound preserves the unresolved
lighter-than-air interpretation of the original intent.

The frozen study compares multicopter, lift-plus-cruise and tilting-propulsor
cards. Two illustrative structures, pack/power/geometry choices, pilot options,
four-passenger payloads, 20/50/100 km routes and common weather/parameter worlds
form a fully enumerated grid. Material allowables, rotor maps, cooling penalties,
maintenance provisions and component performance are hypothetical sensitivity
inputs. The baseline passenger mixture is anchored to a dated EASA table, with
explicitly authored mixture weights and checked-baggage assumptions. No empirical
payload distribution is claimed. See the [source registry](../docs/provenance/registry.json).

The pilot contains six missions and 4,320 candidate evaluations. It exposed many
infeasible long-route cases and could not estimate population variance. No model
or card was tuned after the pilot. Main uses eight disjoint synthetic parameter
worlds and three disjoint wind settings, 144 missions, 144 designs, five ablations
and 103,680 candidate evaluations. A synthetic world is the uncertainty cluster;
it is not an independently manufactured aircraft. Bootstrap bands describe the
authored parameter samples, not empirical confidence or flight safety.

Main retains 95,679 modeled-fail and 8,001 modeled-pass candidate evaluations,
including all ablations. Of 7,488 scheduled selected-design outcomes, 866 pass
the modeled checks, 1,384 fail, 675 are unsupported and 4,563 remain unattempted
because no nominal modeled-pass design exists for their arm/mission. There are
no silent exclusions, provider calls or purchased spend. Resource receipts record
elapsed time; electrical energy and embodied/lifecycle impacts were not measured.

For H1, the 48 matched 20 km pairs for each wing concept are available. Relative
required energy falls by 45.8% for lift-plus-cruise (world-bootstrap band 44.4–47.2%
reduction) and 44.6% for tilt (43.1–46.0%). These are conditional synthetic contrasts
under different joint-selected concepts with equal grid search budgets. No
complete modeled-pass pairs exist at 50 or 100 km; those scheduled pairs remain
visible. H1 therefore has only short-route conditional support, with insufficient
evidence over the full route interval. Six contrasts are descriptive screens,
not multiplicity-controlled confirmatory tests.

H2 does not demonstrate an architecture change: joint and sequential both select
a concept in 48 missions and agree on architecture in those cases. Joint has no
selection in 85/144 missions and sequential in 96/144. Missing cases prevent an
unqualified ranking. Mass-only, energy-only and joint selections and their full
candidate sets remain in the exported dossier. Joint's stated weights do not
define a universal optimum. The CSV and figure show nominal modeled frontiers;
the selected-design stress ledger supplies their uncertainty context.

For H3, 10,368 matched metal/composite contrasts hold geometry, architecture,
battery and power fixed. Mean nominal mass saving is 217.5 kg without inspection
access and 157.5 kg with access: 60 kg of nominal benefit disappears. This is a
direct consequence of the authored access provisions, not a discovered material
property. Joint mass and knockdowns remain included; uncertain strength is tested
separately. The thermal, redundancy and coupling ablations are reoptimized under
identical missions. Their aggregate means are explicitly conditional on feasible
membership; they cannot be read as paired causal effects.

No selected design passes all declared supported uncertainty corners. Wind above
the modeled domain, shifted CG and loss of propulsion channel return unsupported.
All results retain unknown fatigue, damage tolerance, aeroelasticity, acoustics,
crashworthiness, faulted-flight and certification constraints. Transition and
autonomy assurance add further unknowns where applicable. A local positive beam
margin cannot close these gaps; globally feasible aircraft count is zero.

The public OpenConcept motor numerical example is recomputed independently with
a frozen standard-library toolchain. Hover, cruise force/work, ideal cantilever,
inventory and energy integration have separate analytical/Decimal fixtures. Full
OpenConcept/OpenMDAO aircraft reproduction is not performed. The SDK performs no
mesh model or fitted surrogate, so mesh convergence and surrogate holdout claims
are inapplicable. Constant-power segment integration is analytic; the accounting
audit independently integrates every stored segment. There is no calibrated
aircraft model and no physical validation.

The dated [requirement map](../docs/references/requirements.md) records assessed,
unknown and unsupported constraints. EASA hub statuses distinguish final MOC-4
Issue 2 from proposed MOC-5 Issue 1; this is a source-status mapping and no technical
compliance finding. The applicable certification basis, pilot/autonomy operating
concept and lighter-than-air applicability remain unresolved for any real project.

The next evidence should be independently sourced component maps and material
allowables, a documented complete aircraft reference case, actual load paths,
transition/trim models and operator mission requirements. Those would support a
new versioned study with preregistered validation errors. Coupon/component tests,
aircraft prototyping, passenger demonstration and certification require separate
engineering scope and authority. Current delivery is reusable analysis software,
complete hypothetical ledgers and an evidence dossier; human scientific review
is deferred by the user and is not described as completed.

Reproduce with the README commands. Canonical numeric outputs are
`reports/main/analysis.json`, `reports/main/frontier.csv`,
`results/main/study.json.gz` and `examples/concept-dossier.json`; the acceptance
map links their verification evidence. Frozen outcomes are preserved across all
future model/protocol revisions.
