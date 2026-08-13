# Which DAX to check, in order

Every file has these two lines at the top — **set them to a real combination
before running anything**:

```dax
VAR __ReportDate   = DATE(2026, 8, 12)
VAR __CalendarType = "Fiscal"
```

Run in DAX Studio against the **Global retail model** dataset.

| # | File | Pass condition | Why |
|---|---|---|---|
| 0 | `00-smoke-test.dax` | **8 rows** | Go/no-go. Proves the one assumption the whole merge rests on. |
| 1 | `01-reconcile-liquor-department.dax` | **0 rows** | Proves the 4→1 department merge changed nothing. |
| 2 | `02-reconcile-banner-department.dax` | **0 rows** | Proves the 4→1 banner×department merge changed nothing. |
| 3 | `03-impact-of-fixes.dax` | rows expected | Quantifies the three deliberate fixes before the business sees them. |

## Then time it

With **Server Timings** on, run the four queries in `../dax-optimized/` and
compare against the sixteen in `../dax-current/`.

* Sum of the old 16 ≈ your current report time → the query count was the
  problem and the consolidation is the win.
* One or two queries dominate → the cost is in the model (the `[Sales]` measure
  under the `'Time intelligence'` × `'Same-store basis'` calculation groups),
  and consolidation helps far less than it looks.
* High FE %, low SE % → formula-engine bound, which points at the
  calculation-group interaction rather than at data volume.

## If the smoke test fails

Eight rows means `'Same-store basis'` groups cleanly and `ROLLUPADDISSUBTOTAL`
adds the total row. Anything else and the consolidation as written will not
work:

* **Four rows / one basis** — `'Same-store basis'` is not returning both
  members as a grouping column. The merge needs to go back to a `UNION` of two
  filtered branches (the pattern `dsSegment` already uses for its base rows).
* **No total rows** — `ROLLUPADDISSUBTOTAL` is not producing subtotals with
  this grouping; the total datasets have to stay separate.
* **An error naming a calculation group** — `'Same-store basis'` cannot be a
  grouping column at all, and only the `UNION` approach will work.

In any of those cases, stop and tell me which — the fix is mechanical, but it
changes which of the four datasets can merge.
