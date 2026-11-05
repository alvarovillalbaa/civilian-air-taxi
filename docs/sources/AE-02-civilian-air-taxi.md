# AE-02 — Civilian air-taxi architecture and structural trade space

**Proposed repository:** `civilian-air-taxi`  
**Status:** Proposed research; no aircraft has been designed, tested, or certified by this package.  
**Intent source:** [eng-research, Aerospace → civilian air-taxi](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae). The page asks about structural composition and design, says “airships,” references civilian eVTOLs, and sets autonomy/electric propulsion as common themes.

## 1. Scope decision and thesis question

The term “airships” is unresolved. It may mean aircraft generally or a buoyant lighter-than-air vehicle. Treat battery-electric eVTOL as the proposed primary branch because the source explicitly references eVTOLs. Maintain a short, separate lighter-than-air feasibility screen; do not silently label an eVTOL an airship. The branch decision must be resolved before detailed structural sizing. Both alternatives can be screened against common transport outcomes, but hover mechanism, wind sensitivity, ground footprint, and mission duration must remain explicit.

The research question is: under a fixed civilian passenger mission and uncertainty model, which aircraft architecture and structural concept offers the best feasible trade among installed mass, mission energy, structural margin, maintainability, and operational footprint? There is no single “best” design without weights or requirements. Publish a Pareto frontier and show how stakeholder choices change the ranking.

The standalone product is a concept-comparison workbench and traceable requirement-to-model dossier for researchers and early aircraft designers. It accepts mission assumptions and candidate architectures, then returns a mass/energy breakdown, structural screening results, constraint violations, and sensitivity analysis. It is useful without an autonomous control system or commercial operator. Selling feasibility analysis or scenario software is a possible route, not verified demand.

## 2. Questions, hypotheses, and baseline missions

H1: a wing-supported cruise configuration reduces mission energy relative to a lift-only multicopter over a preregistered range interval, after including transition, structural, reserve, and thermal penalties. H2: an integrated structural–propulsion optimization changes the preferred architecture compared with optimizing each subsystem separately. H3: a lighter structural concept loses part of its nominal benefit when inspectability, repair provisions, and uncertainty allowances are included. Each hypothesis may be rejected.

Proposed study assumptions are a four-passenger cabin, a separately modeled pilot option, 20/50/100 km nominal routes, and common payload, weather, reserve, and alternate assumptions. These are configurable research points; no proposed passenger capacity or route has been validated. Use a baseline passenger-plus-baggage mass distribution with a cited source selected at preregistration, not a hidden constant. Compare at least a multicopter, a lift-plus-cruise aircraft, and a tilting-propulsor concept only where the model can represent the relevant physics.

The autonomy assumption changes avionics mass, fault management, operating concept, and assurance needs. Model those consequences as explicit scenarios. Do not simply subtract pilot mass and declare an autonomous aircraft feasible. Cabin comfort, acoustics, crashworthiness, and detailed aeroelastic design are reported as unresolved constraints until appropriate models or data exist.

## 3. Design and interface specification

Begin with force, mass, and mission-energy accounting. Add low-order aerodynamic models, rotor-performance maps, beam/shell structural models, and thermal system penalties in increasing fidelity. Represent joints, load paths, damage tolerance, and inspection access as constraints rather than assuming the lightest material is automatically the best structure. Numerical optimization must not exploit an unmodeled transition regime or impossible rotor arrangement.

| Artifact | Minimum fields |
|---|---|
| Transport mission | Payload in kg; distance in m; climb/hover/cruise segments in s; speeds in m/s; reserve scenario; weather and operational footprint assumptions |
| Architecture card | Lift and cruise mechanisms, propulsion count, redundancy assumptions, geometry reference, flight modes, applicability domain |
| Structure card | Material-property source/version, density in kg/m³, stiffness in Pa, strength allowable provenance, joints, manufacturing assumptions, uncertainty |
| Load case | Forces in N, moments in N·m, reference axes, load-factor convention, thermal conditions in K, fault configuration |
| Result | Installed mass in kg, energy in Wh, structural margins, violated constraints, sensitivity, confidence/evidence class, reproduction references |

A positive stress margin in a low-order model does not establish fatigue life, damage tolerance, or certification. If validated material allowables are unavailable, use clearly marked illustrative ranges and limit conclusions to sensitivity. [OpenVSP](https://www.nasa.gov/software/openvsp-ground-school/) and [OpenConcept](https://mdolab-openconcept.readthedocs-hosted.com/en/latest/) are candidate geometry and multidisciplinary analysis tools [AER-S01, AER-S02]; tool support does not imply coverage of every eVTOL configuration.

## 4. Experiment and analysis design

First reproduce a documented public example within a frozen toolchain; record deviations and whether a published value is measured or modeled. Compare architecture candidates with the same requirement set. Publish mass-only, energy-only, and joint optimization outcomes, followed by a robust optimization or uncertainty-propagation study. Separately ablate thermal mass, redundancy, structural coupling, and maintenance-access penalties to expose where optimistic conclusions arise.

Hold out complete mission/weather families from surrogate training. Use common uncertainty samples for paired comparisons. Report sensitivity to battery pack usable energy, installed propulsion power density, cooling penalty, material allowables, wind, payload, and reserve assumptions. Do not choose one optimistic value from each unrelated technology projection and present the combination as an existing design.

Use verified numerical cases for hover, cruise, beam deflection, and energy integration. Run mesh/time-step convergence for higher-fidelity models. Stress cases include a degraded pack, cooling limitation, shifted center of gravity, adverse wind, and a lost propulsion channel only where the faulted-flight model is credible. Otherwise mark that case as unsupported, with no extrapolated safety claim.

Results must distinguish nominal optimum, robustly feasible candidate, and insufficiently modeled candidate. Report total mission energy and energy per occupied passenger-km, stating occupancy and including repositioning only when the operational scenario defines it. A smaller modeled energy figure is not a full environmental lifecycle comparison.

## 5. Regulatory and evidence boundary

Use EASA material as a requirement-mapping input for a possible European path, not as a declaration that the concept complies. The [EASA SC-VTOL hub](https://www.easa.europa.eu/en/document-library/product-certification-consultations/special-condition-vtol) distinguishes the final MOC-4 Issue 2 from proposed MOC-5 Issue 1 on the retrieved page [AER-S03]. Freeze the exact applicable document set at implementation; do not treat every consultation document as a final requirement. The October 2024 consolidated material alone is not an exhaustive source for later publications.

The deliverable must record unresolved certification-basis, pilot/autonomy, and operating-concept questions. The lighter-than-air branch needs its own applicability assessment. No passenger demonstration, hardware manufacturing release, or certification submission is included.

## 6. Acceptance and decision gates

All numeric tolerances below are proposed research gates, not regulatory minima:

- **AE-02-R1:** A decision record resolves the eVTOL versus lighter-than-air branch, or the report explicitly remains a two-branch feasibility screen.
- **AE-02-R2:** At least three eVTOL architecture cards are either analyzed with declared fidelity or rejected with a documented modeling reason. Every candidate uses the same payload and mission assumptions.
- **AE-02-R3:** Independent mass and energy fixtures agree within 0.1%; structural benchmark differences remain within a preregistered tolerance justified by the model's intended decision. A provisional 5% threshold is a starting assumption, not universal accuracy.
- **AE-02-R4:** Every critical constraint is assessed, marked out of scope, or marked unknown. Unknown fatigue, transition, or fault behavior prevents a global feasibility claim.
- **AE-02-R5:** The final frontier includes uncertainty, maintenance/thermal ablations, and the negative cases. A reproducible finding that none of the candidates meets the mission is an acceptable thesis result.
- **AE-02-R6:** Every compliance-related statement links to a dated source and is labeled a mapping, requirement interpretation, or demonstrated evidence. This research release contains no certification claim.

## 7. Dependencies, outputs, and backlog

FND-01 `research-contracts` supplies versioned artifact envelopes. Optional artifacts from EN-02 `storage-density` constrain pack assumptions; AE-03 `propulsion-architectures` supplies powertrain envelopes; AE-05 `propulsion-durability` supplies conditional derating evidence; AE-06 `coupled-flight-validation` supplies model-domain assessments. Publish vehicle/load cards to AE-07 `reflight-inspection` and mission electricity profiles to EN-05 `demand-flexibility` for a distinct ground-charging study. No live import from these repositories is required for baseline execution.

AI-01 `evaluation-lab` can compare optimization methods, AI-02 `factuality-uncertainty` can audit source-supported engineering claims, and FND-02 `decision-runtime` can later support constrained design-assistance experiments. Generative output must be validated as a candidate input, never accepted as material evidence.

Proposed structure: `architectures/`, `missions/`, `src/sizing/`, `src/structures/`, `src/coupling/`, `materials/`, `regulatory_map/`, `experiments/`, `validation/`, and `thesis/`.

1. **AE-02-T1:** Resolve terminology, freeze the mission set, and map requirements with known/unknown status.
2. **AE-02-T2:** Implement a traceable mass/energy model and independent analytic fixtures.
3. **AE-02-T3:** Add candidate geometries, structural concepts, thermal penalties, and component maps.
4. **AE-02-T4:** Execute matched optimization, uncertainty, and maintenance-access ablations; classify unsupported regimes.
5. **AE-02-T5:** Publish the concept dossier, reproducible frontier, source register, and evidence needed for a next-fidelity study.

The next physical phase would require a separately scoped structural coupon or component test with calibrated instrumentation and valid material data. Full aircraft prototyping follows only after the study identifies a defensible architecture and the necessary engineering review.
