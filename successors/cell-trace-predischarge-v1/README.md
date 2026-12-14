# Fixed-rate discharge before the air-taxi load ledger

This study uses the [EN-02 cell traces and frozen 2C comparison](../cell-trace-mission-2c-v1/README.md)
to estimate how reserve erodes if a battery has already been
discharging before the modeled ledger starts. It uses all 108 traces
and the same 253 structural mass windows. The cell manufacturer,
specimen, chamber temperature and fixed current remain tied to each
measured record. [Experimental method](https://pangea.stanford.edu/ERE/pdf/OnoriPDF/Journals/57.pdf)

At each budget of 0, 60, 120 or 300 seconds, choose the rate and mass
once. They must serve the same fraction of every hold for every
prior discharge duration from zero through the budget. A hold can
sample every time in its original placement extended to the right
by that budget. Extending all possible placements and taking
their union therefore gives an exact time domain. It suffices to
check the ends of each linear sample interval for power minima.
Two positive affine channels moving in the same direction give a
monotone product. If they move in opposite directions, the product
is concave.

The electrical screen stops at the first voltage touch or the
record end. The joint screen also stops at the first 5 K surface
rise with the inherited uncertainty corner. The rise always
references the start of measured discharge. In the all-six arm,
one rate and mass must cover all six cells in a model and chamber
cohort. The best-cell arm can choose a single specimen at the
favorable corner. An endpoint touch serves the exact endpoint.

The model diverts excess power to preserve the measured current.
These are conditional screening bounds for a continuation of the
same discharge during earlier work. Rest, current changes, pack
cooling and physical flight require separate evidence.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_predischarge.py replay --producer-root /path/to/storage-density --freeze-sha256 <pin>
python3.12 -B audit_predischarge.py --producer-root /path/to/storage-density --freeze-sha256 <pin>
```
