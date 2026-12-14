# Ordered-deficit independent audit

The [first independent audit rejection](../cell-trace-buffer-resources-v1.0.1/results/audit-failure.json)
stores the two reconstructed capacity values in flow order. An upper
flow minimizes required storage and a lower flow maximizes it. This
revision compares the values in requirement order and adds a regression
case in which the two endpoint requirements differ. The originally
captured result stays pinned. No data or calculation kernel is revised.

Run with the three pins in the owning verification receipt.

```sh
python3.12 -B audit_checked.py check --audit-sha256 <audit> --freeze-sha256 <freeze> --study-sha256 <study>
```
