# Retail Performance Rebuild Plan

*v2 — simplified and prioritized: semantic model first, then the report, then the lakehouse*

Prepared for Monica / Data Analytics · 17 August 2026
Stakeholders: Johan (liquor S&M), Karan Kalugade (cannabis S&M)

**Nothing in production changes until the decisions in section 7 are answered.**

---

## 1. The short version

The Daily Sales (RETAIL PERFORMANCE) paginated report takes minutes to render.
Measured against the actual RDL, essentially all of that time is data retrieval —
the layout is trivial (108 cells, no images, no subreports). So the fix is in the
queries and the model, not the layout.

Three layers contribute to the slowness, but not equally. Work in this order:

| Priority | Layer | Why it is slow | Effort | Payoff |
|---|---|---|---|---|
| **1** | Semantic model | A ~20-item time-intelligence calculation group is re-evaluated for every cell, with same-store logic inside each item. Calculated DATATABLE tables can knock Direct Lake into DirectQuery fallback, losing the fast engine entirely. | Days | Biggest speedup |
| **2** | Report (RDL) | The report fired 16 mostly-redundant data queries and glued results together with 42 `Lookup()` calls. Partly fixed already (section 2), but the real fix needs the Priority 1 measures first. | Days | Big; depends on 1 |
| **3** | Lakehouse | Gold tables sit on string keys with no aggregates and unconfirmed physical layout (V-Order, partitioning). Makes every query cheaper, for every report — but does not block v1. | Weeks | Lasting, not first |

Why this order: the report is slow because its queries are slow; the queries are
slow because of what the model makes them do. Fixing the model first means the
report rewrite lands on a fast foundation. The lakehouse rebuild is the long-term
win but nothing in v1 waits on it.

## 2. Where we are today

Baseline measured from the RDL itself (`analysis/PERFORMANCE-ANALYSIS.md` in the repo):

- 18 DAX queries per render (16 data + 2 parameter), 24 `SUMMARIZECOLUMNS` calls,
  42 `Lookup()` expressions, and two semantic models.
- Six cloned matrices, each 5 time buckets × 6 metrics (Sales, Δ%, Comp Δ%,
  Margin, Margin %, Margin Δ%).

**Already done (committed in this repo):**

- The 16 data queries are consolidated to 4, with no change to any displayed
  number (same-store basis became a grouping column; `ROLLUPADDISSUBTOTAL`
  returns totals in the same pass). A DAX validation suite
  (`analysis/dax-validation/`) proves the reconciliation.
- **Important: this is interim scaffolding, not the target.** The consolidated
  queries still return time-intelligence as rows and still use the 42
  `Lookup()`s. Priority 2 deletes all of that — do not let the interim win become
  the end state.

**Still broken:**

- The model stacks identity calculation groups that do nothing except add
  evaluation layers; all real logic sits in one heavy time-intelligence group.
- Calculated DATATABLE tables risk forcing DirectQuery fallback.
- The notebook deploys with `overwrite=True`, deleting and recreating the live
  dataset on every run.
- Likely bug: all-stores Δ% and Margin Δ% are probably blank in production,
  because the base queries never ask for YoY. Confirm before treating it as
  intended (decision 3).

## 3. Priority 1 — Fix the semantic model

Goal: the model exposes plain, explicit measures the paginated report can
reference once, and the dataset stays in Direct Lake.

### Step A — Unblock Direct Lake (low risk, do first, in Dev)

1. Capture a timing baseline now: per-query durations from workspace monitoring
   or DAX Studio, so every later change can prove its win.
2. Replace the calculated DATATABLE tables with a 1-row Delta table
   (`measures_host`) in the lakehouse.
3. Confirm in dataset settings that the model runs Direct Lake, not DirectQuery
   fallback.
4. Stop `overwrite=True` on the live dataset; one framing refresh; move
   deployment to source-controlled TMDL / CI.

### Step B — Explicit measures

1. Build ~30 explicit measures: Sales, Gross margin, GM %, their YoY %, and
   same-store (Comp) variants, for Day, WTD, MTD, QTD, YTD. Generate them from a
   small definition table in the notebook — do not hand-write 30 DAX expressions
   that will drift.
2. Apply same-store once, via a bridge / TREATAS helper — not inside 20
   calculation-group items.
3. Make Calendar type a real disconnected parameter table. A calculation group
   either changes filter context or it should not exist.
4. Set model default filters: exclude warehouses and service items, so the
   report stops re-implementing them.
5. **Gate:** measures must reconcile with legacy on one agreed as-of date, using
   the validation suite, before any report work starts.

*Decisions that block this: 3 (what Δ% means / blank bug), 4 (same-store rule),
5 (to-date vs full period).*

## 4. Priority 2 — Rewrite the report (RDL)

Goal: one semantic model, one fact dataset (at most four), measures as columns,
zero `Lookup()`, layout unchanged.

- Date parameter comes from the Retail performance model — drop the second model
  entirely.
- Bind parameters natively; delete all string-concatenated DAX.
- Bind the six matrices to measure columns. Native row groups replace the
  `Max(IIF)` pivot and every `Lookup()`.
- Ace Liquor + Deep Discount Liquor combine via a Banner group column on Store,
  not inside the query.
- Keep the visual design exactly as it is (colors, number formats, landscape).
  This is a query rebuild, not a redesign.
- **Exit test:** side-by-side reconcile against the current report on an agreed
  Report Date, within an agreed tolerance (propose 0.5% or $1k).

*Decisions that block this: 6 (banner groups), 7 (cannabis in v1).*

## 5. Priority 3 — Lakehouse gold star

Biggest effort, lasting payoff, does not block v1. This standardizes the layer
every current and future Sales & Margin report sits on.

- Integer surrogate keys on all facts; natural keys stay on the dimensions.
- Conformed dimensions: one Date (both fiscal and retail 4-5-4 calendars on it),
  one Store (with `banner_group`), one Product, one Company; Promotion at header
  grain with line attributes on the promo fact.
- A `bridge_same_store` table replaces the disconnected schedule tables and DAX
  copy-paste.
- A store-day aggregate fact if the SKU-day snapshot stays too wide for daily
  queries.
- V-Order on, facts partitioned/clustered by date; confirm actual file sizes.
- The model definition lives in source control (TMDL); the notebook applies it
  or is retired.

*Decisions that block this: 10 (key uniqueness across legal entities), 11
(promotion grain), 12 (RLS grain).*

## 6. Do not copy from legacy

| Leave behind | Why |
|---|---|
| CY / LY / Plan / PL as stored-proc columns | Forces a heavy proc per date range; time intelligence belongs in measures |
| ~20 near-duplicate S&M report files | One model, many thin reports |
| Same-store as sproc flags + hidden tablixes | Belongs on a bridge table + measures |
| Identity calculation groups | Evaluation layers that change nothing |
| Calculated dummy tables on Direct Lake | Cause DirectQuery fallback |
| `overwrite=True` on a live dataset | Breaks consumers on every deploy |
| Security SQL inside every proc | Fabric RLS with positive-list roles |

## 7. Decisions needed before work starts

Please answer each — do not let us invent answers. "Blocks" says which priority
waits on it.

| # | Decision | Blocks |
|---|---|---|
| 1 | Is Daily Sales a subset of Consolidated S&M (sales/margin/comps only), or is the Excel mock missing customers, basket, items, private label, plan? | Scope of v1 |
| 2 | Include the LE flash and Retail-vs-Fiscal MTD tables from the mock in v1? | Scope of v1 |
| 3 | Δ% = all-stores YoY and Comp Δ% = same-store? Are the Δ% columns blank in production today (bug vs feature)? | Priority 1 |
| 4 | Same-store rule: intersection of CY and PY schedules? Open-date based? Separate flags as in the old sproc? | Priority 1 |
| 5 | WTD / MTD / QTD: to-date, or the full current period of the as-of date? Header naming to match. | Priority 1 |
| 6 | Ace + DDL combined permanently? Any other banner groups? | Priority 2 |
| 7 | Cannabis in v1? AB/BC as in the mock, or brand-first as in current S&M? | Priority 2 |
| 8 | Where do Plan / budget and LE numbers live? | Later (phase 5) |
| 9 | Is Regional Manager required on v1? It is not in Fabric today. | Later |
| 10 | Is `store_number` unique across legal entities? Is `product_key` globally unique? | Priority 3 |
| 11 | Promotion dimension: one row per promotion, or per promo × store × product line? | Priority 3 |
| 12 | RLS: two segment roles, or store/user-level security like the legacy portal? | Priority 3 / ship |
| 13 | Acceptable render time (SLA)? Draft: under 15 seconds interactive. | Sign-off |
| 14 | Reconciliation as-of date and legal entities for sign-off. | Sign-off |

## 8. What "done" means for v1

1. One semantic model; date parameter from that model.
2. One fact dataset (at most four row-grain queries), zero `Lookup()`, zero
   string-built DAX.
3. Direct Lake active — no DirectQuery fallback — confirmed in dataset settings.
4. Δ% and Comp Δ% both populated, matching the definition from decision 3.
5. Retail and Fiscal calendars both return correct periods (decision 5) — no
   silent blanks.
6. Warehouses and service items excluded; Ace/DDL combined; Beer / Wine /
   Spirits sorted correctly.
7. Sales, Margin, Margin % reconcile to the current report within the agreed
   tolerance, proven by the validation suite.
8. Deployment no longer deletes the dataset; render meets the agreed SLA,
   measured against the Step A baseline.

## 9. Next step

Review this plan with Johan (and Karan if cannabis is in v1). Answer the table
in section 7. Then start Priority 1, Step A, in Dev: timing baseline,
`measures_host` table, remove calculated tables, confirm Direct Lake, stop
overwrite.
