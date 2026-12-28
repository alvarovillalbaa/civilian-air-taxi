# Fixed-mass battery and buffer allocation

This successor binds the [finite-buffer resource study](../cell-trace-buffer-resources-v1.0.1/README.md).
The two gain targets and all 253 mission windows stay fixed. A fraction
`x` of the archived battery allocation `M` goes to the installed buffer.
Battery source power and work scale by `1-x` at the inherited fixed C-rate.
This keeps total vehicle mass, demand, per-cell traces, contact gates,
and permitted mission orders fixed. Charge and discharge efficiencies
remain 95%. Recharge input is capped at the inherited 10% of peak
unscaled demand, rounded down to a whole watt.

The same continuous resource proof encloses the largest discharge,
maximum drawdown and any prefix shortfall at 0%, 1%, 2%, 3%, 4% and 5%.
The zero-mass knot imports the verified resource certificate before
adding a buffer mass budget. At each knot, feasibility at an installed
rating requires a certified nonnegative prefix from empty and usable
storage and discharge limits at least as large as the upper resource
bounds. Usable Wh/kg and output W/kg refer to total allocated buffer
mass, including any converter and support equipment. The ratings are
arithmetic sensitivity inputs. Charging at the specified input limit
is an assumed capability.

For a fixed load target, adding buffer mass removes source power at
every instant and decreases the net buffer flow. This can only increase
the prefix deficit, maximum drawdown and discharge requirement.
Meanwhile each installed rating gives linearly increasing capacity
and output power with allocated mass. A whole interval is excluded if
its left endpoint already fails the empty-prefix condition or its lower
resource bound at the left exceeds the available resource at the right.
An interval without either proof remains possible. A reported mass
bracket encloses the smallest feasible allocation when a certified
witness exists. Other cases either have a full exclusion or remain
indeterminate over the tested range.

The model reuses [measured fixed-current cell traces](https://doi.org/10.17632/kxsbr4x3j2.2).
Linear mass scaling abstracts the cell count and pack packaging.
Actual series/parallel topology, converter thermal behavior and
variable-current validation remain open.

```sh
python3.12 -B run_mass.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_mass.py --freeze-sha256 <freeze> --study-sha256 <study>
```
