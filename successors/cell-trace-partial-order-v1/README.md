# Partial chronology for the measured-cell ledger screen

Use the frozen LG M50 voltage-cutoff comparison and all 253
modeled mass windows. The preceding study bounds the power
fraction when every permutation is allowed and when the listed
order is known. Compare three intermediate assumptions.

- Put both reserve holds after the nominal holds and leave their
  relative order free.
- Fix the nominal hover and climb first, in that order, and
  leave the other holds free.
- Apply both requirements.

Hold names come from the ledger. Omit the transition proxy when
its duration is zero. These order constraints are a sensitivity
study of the authored ledger.

For a given set of placed holds, the elapsed time is the sum of
their durations. Walk all reachable subsets in increasing mask
order. A hold can start when its predecessors are present. Record
its placement time and propagate the count of legal prefixes.
The union of each hold's placement intervals covers exactly
what that hold can encounter. Extend each interval for the
registered prior-discharge duration before taking the union.
The independent audit filters complete permutations and checks
the same domains, order counts and continuous mass certificates.

Preserve time to first voltage cutoff, measured surface-rise
support and the fixed current trace throughout. For each admitted
order family, keep one installed mass and choice of rate across
all orders. The all-six case also keeps them across specimens.
Chronology can change the power a hold sees. It preserves the
total duration, so it also preserves voltage and thermal
duration eligibility.

The data are laboratory discharge traces used inside a synthetic
load and structure ledger. Actual flight dynamics, variable-rate
discharge, converter response and installed cooling remain open.
[Stanford archive](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

Seal with `python3.12 -B run_partial_order.py seal` and use
`capture --freeze-sha256 PIN` once. For verification use
`replay --freeze-sha256 PIN --study-sha256 HASH` and
`audit_partial_order.py` with both pins. The producer defaults
to the sibling storage-density repository.
