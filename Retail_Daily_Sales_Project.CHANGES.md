# Retail Daily Sales Project (PBIP) — rebuild, validation & optimization

Applies to the Power BI project in `Retail_Daily_Sales_Project.pbip` /
`.Report` / `.SemanticModel` (imported from
`Retail_Daily_Sales_Project_Screenshot_Layout_v3.zip`). Every change below is
verifiable with `python3 tools/validate_pbip.py`, which cross-checks all 134
report visuals and 189 field references against the semantic model.

---

## 1. Slicers un-synced across pages (the reported problem)

Every one of the **71 slicers** carried a report-wide sync group
(`DateSync`, `CalendarSync`, `BasisSync`, `ProvinceSync`, `BannerSync`,
`StoreNumberSync`, `StoreNameSync`, `SegmentSync`, `PeriodSync`) with
`filterChanges: true`. Because each banner page's own subtitle instructs the
viewer to pick that page's scope ("Select Wine & Beyond in Banner", "Select
Cannabis in Segment and Alberta in Province", …), the sync groups meant any
such selection immediately re-filtered **all nine pages** — the W & B page
selection wiped out the Liquor Depot, Ace and Cannabis pages, and vice versa.

**Fix:** removed `syncGroup` from all 71 slicers. Each page now holds its own
independent selections, so the per-banner pages can be set up once and keep
their scope. (If a shared *Report date* is wanted later, re-adding
`DateSync` to just the nine date slicers restores that without re-coupling
the banner/store slicers.)

## 2. Semantic model optimization

### Auto date/time removed (19 tables → model trimmed)

The model carried **17 hidden `LocalDateTable_…` calculated tables plus the
`DateTableTemplate`** — one auto date/time hierarchy for every date column of
`dim_date`, none of them used by any visual (verified: zero hierarchy
references in the report). Removed:

- the 18 table files and their `ref table` entries in `model.tmdl`
- the 17 `datePartOnly` relationships (23 → **6 real relationships**)
- the 17 `variation` blocks on `dim_date` columns
- `__PBI_TimeIntelligenceEnabled` set to `0` so Desktop doesn't regenerate them

`dim_date` is now formally **marked as the date table**
(`dataCategory: Time`, `isKey` on `[date]`), which the calculation-group time
intelligence (`DATESBETWEEN` over `dim_date[date]`) relies on.

### Storage modes fixed for the composite model

The facts (`v_fact_daily_product_reporting`, `snap_daily_store`) are
DirectQuery against the Fabric warehouse while the dimensions were pure
Import — putting them in different source groups, which made every
fact-to-dimension relationship a *limited* relationship (row-by-row transfer
instead of server-side joins).

| Table | Before | After |
|---|---|---|
| `dim_date`, `v_dim_store`, `dim_company` | import | **dual** |
| `fiscal_same_store_schedule`, `retail_same_store_schedule` | directQuery | **dual** |
| facts | directQuery | unchanged |
| `MeasureTable`, calc groups | import / calculated | unchanged |

Dual dimensions let DirectQuery fact queries fold joins to the warehouse
while slicers still answer from the in-memory cache. The two same-store
schedule tables are consumed by the `StoreBasis` calculation group
(`TREATAS`/`INTERSECT` per query) — as dual they now resolve from memory
instead of a warehouse round-trip on every measure evaluation.

## 3. Data validation — model drift fixed

The live model had drifted from the intent recorded in its own
`TMDLScripts/Script 1–6`:

- **Broken measure name** `StoreMetrics\MemberStoreMemberSales` (the display
  folder path was glued into the name) → renamed to **`StoreMemberSales`**
  as in Script 1, and the reference inside `StoreMemberSalesPct` updated.
  No visual referenced the broken name.
- **Format strings normalized** (8 measures): stray leading spaces
  (`" $#,##0…"`), missing negative/zero sections (`$#,##0;($#,##0)` on
  `StoreNonMemberSales`), and missing `;-` zero placeholders now match the
  script-intended `$#,##0;($#,##0);-` / `0.0%;(0.0%);-` patterns. The two
  `DataQuality` reconciliation measures keep blank-on-zero on purpose.
- **`StoreDiscounts`** was the only store metric without a display folder →
  now in `StoreMetrics`.
- **Calculation-group item order**: no ordinals were persisted, so slicers
  and matrix columns showed items alphabetically (`Actual, MTD_PTD, QTD,
  WTD, YTD`). Explicit ordinals added to all four groups —
  CalendarType (Fiscal, Retail), TimePeriod (Actual, WTD, MTD_PTD, QTD,
  YTD), Comparison (Actual, PY, DeltaPct), StoreBasis (AllStores,
  SameStore).
- **Sort orders wired up**: the model shipped `banner_sort`,
  `province_sort`, `department_sort`, `category_sort` columns but never used
  them — `banner_group`, `province_group`, `department_group`,
  `category_group` now sort by them, so matrix rows follow business order
  instead of alphabetical.
- **Hygiene**: sort-key and foreign-key/technical columns
  (`date`, `legal_entity`, `store_number` on the fact; `partition`, `date`,
  `legal_entity`, `store_number`, `date_store_key` on the snapshot;
  `banner_sort`, `province_sort` on the store dimension) are now hidden with
  `summarizeBy: none`. Verified no visual referenced any of them.

## 4. Theme validation

- Base theme `CY26SU07` is present in
  `StaticResources/SharedResources/BaseThemes/`, parses, and is correctly
  registered in `report.json` (`themeCollection` + `resourcePackages`).
- Visual-level styling is consistent across all nine pages: page titles
  `#123B5D` (summary `#0B2942`), subtitles `#49677E`, slicer/card panels
  `#F7FAFC`/`#F3F7FA`, one shared matrix palette (incl. `#107C10` good /
  `#C62828` bad) and card accent `#3998F5` — each used identically on every
  page; no stray one-off colors found.

## 5. Repo hygiene

- Standard PBIP `.gitignore` added; machine-local `.pbi/localSettings.json`
  (contains machine-bound security binding signatures) and the 520 KB
  `.pbi/cache.abf` data cache are not committed.
- `tools/validate_pbip.py` added — run it after any edit to the project.

## Known limitations / follow-ups

- The banner pages still rely on the viewer selecting their scope in the
  (now page-local) slicers, as the subtitles instruct. Hard page-level
  filters (e.g. `banner_group = "Wine & Beyond"`) would automate that, but
  the exact member values live in the warehouse and can't be verified from
  this environment — happy to add them if you confirm the exact
  `banner_group` / `retail_segment` / `province_group` values.
- The Summary page is 930×990 (portrait) while all banner pages are
  1280×720; left as designed, flag if it should be normalized.
- The Transactions card on banner pages intentionally reads
  `StoreTransactions` (store snapshot) alongside product-level Sales/Margin
  cards — transaction counts only exist at store grain.
