# Analysis artifacts

| Path | What it is |
|---|---|
| `PERFORMANCE-ANALYSIS.md` | **Start here.** Findings, ranked, with the recommended order of work. |
| `dataset-matrix.md` | Machine-extracted grain / filter / measure matrix for all 16 data queries. Evidence for the redundancy claim. |
| `dax-current/*.dax` | All 18 report queries with the SSRS VB expression resolved to literal, runnable DAX. Paste into DAX Studio to time them. |
| `dax-consolidated/*.dax` | Replacement queries that collapse 10 of the current datasets into 3, with no change to any displayed number. |

## Running the current queries

`dax-current/` files have the report parameters baked in as literals at the top:

```dax
VAR __ReportDate   = DATE(2026, 8, 12)   -- Parameters!DateDate
VAR __CalendarType = "Fiscal"            -- Parameters!Calendartype
```

Edit both to a realistic combination before timing. `DateDate.dax` and
`CalendartypeCalendartype.dax` are the parameter queries and were not
expression-based, so they are reproduced verbatim.
