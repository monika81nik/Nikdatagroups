# Retail Performance Executive Report — why it takes minutes

Analysis of `Retail_Performance_Executive_Report.rdl` (Power BI paginated report,
`PBIDATASET` connection to the **Global retail model** semantic model).

---

## The headline

**The report renders 108 table cells. To fill them it fires 18 separate DAX
queries at the model, containing 24 `SUMMARIZECOLUMNS` calls.**

| | Count |
|---|---|
| Tablixes | 6 |
| Tablix cells (total, all 6) | 108 |
| Textboxes | 147 |
| Images / subreports / page breaks | 0 |
| **Datasets (DAX queries)** | **18** (16 data + 2 parameter) |
| `SUMMARIZECOLUMNS` calls across those queries | 24 |
| `Lookup()` calls in the layout | 42 |

Layout work is negligible — there is no image, no subreport, no pagination, and
barely a hundred cells. **Essentially 100% of the elapsed time is data
retrieval.** Any tuning of the layout is wasted effort; the fix is in the query
set and in the model.

---

## Finding 1 — The 16 data queries are ~60% redundant

Every data query carries the same core filter set (report date, calendar type,
`'Store'[Is warehouse] = FALSE`), and they differ from one another only along
two axes:

* **`'Same-store basis'`** — `"All stores"` vs `"Same-store"`
* **Grain** — with or without `Banner` / `Department` in the group-by

Both axes are things a *single* query can return in one pass — the first by
promoting `'Same-store basis'` to a grouping column, the second with
`ROLLUPADDISSUBTOTAL`. Instead each combination was given its own dataset, so
the model re-scans the same facts and re-evaluates the same calculation-group
measures four times over.

Full matrix (`analysis/dataset-matrix.md` has the machine-extracted detail):

| Dataset | Grain | Same-store basis | Used by |
|---|---|---|---|
| `dsSegmentTotal` | Segment × TI | *(unfiltered)* | Tablix4 |
| `dsTotalSegmentTotal` | TI | *(unfiltered)* | Lookup ×5 |
| `dsTotalSegmentComp` | Segment × TI | Same-store | Lookup ×1 |
| `dsTotalSegmentCompTotal` | TI | Same-store | Lookup ×1 |
| `dsLiquorBanner` | Banner × TI | All stores | Tablix5 |
| `dsTotalLiquorBanner` | TI | All stores | Lookup ×5 |
| `dsLiquorBannerComp` | Banner × TI | Same-store | Lookup ×1 |
| `dsTotalLiquorCompTotal` | TI | Same-store | Lookup ×1 |
| `dsLiquorDepartment` | Dept × TI | All stores | Tablix6 |
| `dsTotalLiquorDepartment` | TI | All stores | Lookup ×5 |
| `dsLiquorDepartmentComp` | Dept × TI | Same-store | Lookup ×4 |
| `dsTotalLiquorDepartmentComp` | TI | Same-store | Lookup ×1 |
| `dsBannersDepartment` | Banner × Dept × TI | All stores | Tablix7/8/9 |
| `dsBannerDepartmentTotal` | Banner × TI | All stores | Lookup ×15 |
| `dsBannerDepartmentCompTotal` | Banner × TI | Same-store | Lookup ×3 |
| `dsBannerDepartmentComp` | Banner × Dept × TI | Same-store | **never referenced** |

### Consolidation, with no change to any displayed number

Two families have *byte-identical* filter sets across all four of their
variants, so they merge with provably identical results:

* **`dsLiquorDepartmentAll`** replaces `dsLiquorDepartment` +
  `dsLiquorDepartmentComp` + `dsTotalLiquorDepartment` +
  `dsTotalLiquorDepartmentComp` — **4 → 1**
* **`dsBannerDepartmentAll`** replaces `dsBannersDepartment` +
  `dsBannerDepartmentTotal` + `dsBannerDepartmentCompTotal` +
  `dsBannerDepartmentComp` — **4 → 1**
* **`dsSegment`** replaces `dsSegmentTotal` + `dsTotalSegmentTotal` — **2 → 1**

That is **16 → 9 queries with zero semantic change**. Ready-to-run DAX for all
three is in `analysis/dax-consolidated/`.

The remaining seven cannot be merged *as written* — not because of the grain,
but because of the filter inconsistencies in Finding 3. Resolve those and the
same technique takes the report to **16 → 4**.

---

## Finding 2 — One query is dead

`dsBannerDepartmentComp` (banner × department × time, same-store — two
`SUMMARIZECOLUMNS`, eight `TREATAS` filters each) appears exactly **once** in
the entire 486 KB definition: its own `<DataSet>` element. No data region, no
`Lookup()`, no parameter references it. Paginated reports do not reliably prune
unreferenced datasets, so this is very likely a full round trip executed on
every run to produce nothing.

Delete it.

---

## Finding 3 — Filter inconsistencies (these change numbers, and block the merge)

These are correctness issues I found while proving which datasets were
mergeable. Flagging rather than fixing — they change what executives see, so
they are your call.

1. **Missing department exclusion on three comp queries.**
   `dsSegmentTotal`, `dsTotalSegmentTotal` and `dsTotalSegmentCompTotal` all
   exclude `'Product'[Department] <> "8 Service Items"`. But
   **`dsTotalSegmentComp` does not.** So on the segment block, the *Comp Δ%*
   column is computed over a different product scope than the *Sales* column
   next to it. Same pattern in `dsLiquorBannerComp` (vs `dsLiquorBanner`) and
   `dsTotalLiquorCompTotal` (vs `dsTotalLiquorBanner`).

2. **"Liquor" is filtered off three different tables.**
   * `'Store'[Retail segment]` — `dsLiquorBanner`, `dsLiquorBannerComp`
   * `'Company'[Retail segment]` — `dsTotalLiquorBanner`, `dsTotalLiquorCompTotal`
   * `'Product'[Retail segment]` — every department / banner-department query

   Store-based and product-based liquor filtering diverge as soon as a liquor
   store sells non-liquor product, or a non-liquor store sells liquor.

3. **Department rows won't sum to their banner total.**
   `dsLiquorBanner` includes *every* department except `"8 Service Items"`,
   while `dsLiquorDepartment` and `dsBannersDepartment` include only
   `1 Beer, Cooler & Cider`, `2 Wine`, `3 Spirits`.

4. **The banner × department "Comp Δ%" is wired to the wrong grain.**
   Tablix7 (Ace/DDL), Tablix8 (Liquor Depot) and Tablix9 (Wine & Beyond) all
   pull their *Comp Δ%* from **`dsLiquorDepartmentComp`** — which is
   department-level across *all* banners. All three banners therefore display
   the *same* comp figure for a given department. `dsBannerDepartmentComp` is
   the dataset that would give the correct per-banner number, and it is the
   dead one from Finding 2 — built, then never wired in.

---

## Finding 4 — Expression-based `CommandText` defeats plan reuse

All 16 data queries build their DAX by VB string concatenation, baking the date
in as a literal:

```vb
="DEFINE VAR __ReportDate = DATE(" &
    Year(Parameters!DateDate.Value) & "," & ... & ") " & ...
```

Consequences:

* The DAX text is **different every day and for every parameter combination**,
  so Analysis Services cannot reuse a cached query plan across runs or users.
* None of the 16 datasets declares a single `<QueryParameter>` — compare the
  auto-generated `CalendartypeCalendartype`, which correctly uses
  `RSCustomDaxFilter(@DateDate, EqualToCondition, [Date].[Date], DateTime)`.

Switching to real query parameters keeps the DAX text stable and lets the
engine cache plans.

---

## Finding 5 — Parameter cascade (minor, but it's the first thing users feel)

`DateDate` runs `FILTER(ALL('Date'[Date]), 'Date'[Date] <= TODAY() - 1)` and
applies `FORMAT()` per row — every historical date in the model, which for a
typical 20-year date table is several thousand dropdown entries.
`CalendartypeCalendartype` then depends on `@DateDate`, so the two parameter
queries run **serially** before any data query can start.

Bounding the date list (e.g. a rolling 24 months) shortens this and makes the
dropdown usable — but note it changes which dates a user can pick, so confirm
before applying.

---

## What I could not determine from the RDL

**How expensive one query actually is.** The `[Sales]`, `[Gross margin]` and
`[Gross margin %]` measures live in the *Global retail model*, and every query
evaluates them across a 10-member `'Time intelligence'` calculation group while
a second `'Same-store basis'` calculation group is also active. Two stacked
calculation groups over a non-additive same-store rule is the classic way for a
single DAX query to cost tens of seconds — but the measure definitions are not
in this file.

**This is the one measurement that decides where to spend effort**, so I
resolved all 18 queries to literal, runnable DAX in `analysis/dax-current/`.

### How to get the number

1. Open **DAX Studio**, connect to the *Global retail model* dataset.
2. Turn on **Server Timings** and **Query Plan**.
3. Edit the `__ReportDate` / `__CalendarType` literals at the top of each file
   to a realistic combination (they are currently `DATE(2026,8,12)` / `"Fiscal"`).
4. Run each `analysis/dax-current/*.dax` and record total ms, plus the
   SE / FE split.

Then:

* **Sum of the 16 ≈ your report time** → the query *count* is the problem;
  the consolidation in Finding 1 is the fix, and it is worth going all the way
  to 16 → 4.
* **One or two queries dominate** → it is the model. Look at the same-store
  rule and the `'Time intelligence'` calculation group; consolidating queries
  will help far less.
* **High FE %, low SE %** → formula-engine bound, which points squarely at the
  calculation-group interaction rather than at data volume.

---

## Recommended order of work

| # | Action | Queries saved | Risk | Changes numbers? |
|---|---|---|---|---|
| 1 | Time the 18 queries in DAX Studio | — | none | no |
| 2 | Delete dead `dsBannerDepartmentComp` | 1 | none | no |
| 3 | Merge to `dsLiquorDepartmentAll`, `dsBannerDepartmentAll`, `dsSegment` | 6 | medium — 42 `Lookup()` expressions need rewiring | no |
| 4 | Resolve Finding 3 inconsistencies, then merge the rest (16 → 4) | 5 more | medium | **yes** |
| 5 | Convert `CommandText` to real query parameters | 0 | low | no |
| 6 | Bound the `DateDate` parameter list | 0 | low | changes date choices |

Steps 3 and 4 require rewriting the `Lookup()` calls in the layout, because the
merged datasets need an extra key part (`Same_store_basis`,
`Is_department_total`). That is mechanical but touches 42 expressions in a live
executive report, and I have no way to execute the report here to verify it —
so it should be done against a copy and diffed cell-by-cell against today's
output before it replaces the current definition.
