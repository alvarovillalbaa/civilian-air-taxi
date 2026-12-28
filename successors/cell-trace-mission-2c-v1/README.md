# Measured 2C discharge against the air-taxi load ledger

Apply the [EN-02 2C extract](../../../storage-density/successors/stanford-intermediate-rate-v1/README.md)
to the unchanged AE-02 static-compliance mass windows and power
holds. The producer retains the per-workbook hashes, source license,
sample times, loaded voltage, current and surface temperature. This
repository owns the hypothetical mission and installed mass.
[Data article](https://pmc.ncbi.nlm.nih.gov/articles/PMC7941039/) ·
[Paired 1C and 3C comparison](../cell-trace-mission-v1/README.md)

Reproduce the original 1C and 3C electrical bounds, then admit
the new 2C rate. The optimistic arm chooses one specimen and
one fixed rate at the higher voltage offset. The all-six arm
shares one rate and one installed mass across all six specimens
at the lower offset. Retain both the listed ledger and all orders
of its nonempty holds. Assign 80% of each tested battery mass to
cells. Each trace runs from the start of its first loaded sample.

In a separate matched arm, require every trace to reach the end
of the ledger before its first 5 K surface rise relative to its
opening sample. Apply the producer's opposite ±0.25 K errors to
the opening and later readings, with the ±0.5 K rise perturbation
interpolated across the first sample interval. The worst corner in
the all-six arm adds 0.5 K to later samples. The best-specimen arm
uses the favorable subtraction. A first touch exactly at the
horizon serves the ledger through that endpoint.

The same exact fixed-rate power bounds apply after this eligibility
filter. The ideal excess-power sink can maintain the recorded
current even when the served fraction is small. The thermal screen
uses cell-surface measurements in the original chamber protocol.
Core temperature, pack cooling, flight-dependent discharge profiles,
certification and physical mission capability remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_rates.py replay --producer-root /path/to/storage-density --freeze-sha256 <pin>
python3.12 -B audit_rates.py --producer-root /path/to/storage-density --freeze-sha256 <pin>
```
