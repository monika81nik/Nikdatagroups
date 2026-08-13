# Retail Performance Executive Report — what changed

Applied to `Retail_Performance_Executive_Report.rdl` by
`tools/build_optimized_rdl.py`. Rationale for each item is in
`analysis/PERFORMANCE-ANALYSIS.md`.

| | Before | After |
|---|---|---|
| DAX queries per run | **18** (16 data + 2 parameter) | **6** (4 data + 2 parameter) |
| `SUMMARIZECOLUMNS` calls | 24 | 9 |
| Datasets in definition | 18 | 6 |
| File size | 479 KB | 395 KB |

**A 108-cell report now issues 4 data queries instead of 16.**

---

## 1. Query consolidation (16 → 4)

| New dataset | Replaces | Result |
|---|---|---|
| `dsSegment` | `dsSegmentTotal`, `dsTotalSegmentTotal`, `dsTotalSegmentComp`, `dsTotalSegmentCompTotal` | 3 of 4 identical; comp branch gains the department exclusion (fix 5.1) |
| `dsLiquorBannerAll` | `dsLiquorBanner`, `dsLiquorBannerComp`, `dsTotalLiquorBanner`, `dsTotalLiquorCompTotal` | comp branches gain the department exclusion (5.1); total branch changes segment table (5.2) |
| `dsLiquorDepartmentAll` | `dsLiquorDepartment`, `dsLiquorDepartmentComp`, `dsTotalLiquorDepartment`, `dsTotalLiquorDepartmentComp` | **identical** — all four had the same filter set |
| `dsBannerDepartmentAll` | `dsBannersDepartment`, `dsBannerDepartmentTotal`, `dsBannerDepartmentCompTotal`, `dsBannerDepartmentComp` | **identical** — all four had the same filter set |

The technique: `'Same-store basis'` becomes a **grouping column** instead of a
filter, so one pass returns both bases; and `ROLLUPADDISSUBTOTAL` returns the
total row alongside the detail rows instead of it needing its own query.

Each consolidated dataset carries two discriminator columns:

* `Grain` — `"Detail"` or `"Total"`
* `Same_store_basis` — `"All stores"` / `"Same-store"` (`dsSegment` uses
  `"Base"` for its no-basis-filter branch, see caveat below)

Gross margin is computed **only** for the all-stores rows
(`IF ( SELECTEDVALUE ( 'Same-store basis'[...] ) = "All stores", [Gross margin], BLANK () )`),
so the merge does not add measure evaluations that the old query set never did.

### Layout wiring

* All 6 tablixes rebound to the consolidated datasets, each with
  `Grain = "Detail"` and its `Same_store_basis` filter added so only the
  intended rows render. The pre-existing `Banner` filters on Tablix7/8/9 and
  the time-intelligence `InStr` filters are untouched.
* All 42 `Lookup()` expressions rewired: the key gains `& "|<Grain>|<Basis>"`
  and the destination gains
  `& "|" & Fields!Grain.Value & "|" & Fields!Same_store_basis.Value`.

---

## 2. Dead query removed

`dsBannerDepartmentComp` was defined but never referenced by any data region,
`Lookup()`, or parameter. Its work is now part of `dsBannerDepartmentAll`.

---

## 3. Correctness fixes

**3.1 — Missing department exclusion on the comp queries.**
`dsTotalSegmentComp`, `dsLiquorBannerComp` and `dsTotalLiquorCompTotal` did not
exclude `"8 Service Items"`, while the all-stores queries beside them always
did. The *Comp Δ%* column was therefore computed over a different product scope
than the *Sales* column next to it. All comp branches now apply the same
exclusion.

**⚠ This changes the Comp Δ% figures on the Total Retail and Liquor By Banner
blocks.** The new values are consistent with the sales beside them; the old
ones were not.

**3.2 — Liquor By Banner total used a different table than its rows.**
The banner rows filtered `'Store'[Retail segment] = "Liquor"` while their Total
row filtered `'Company'[Retail segment] = "Liquor"`, so the total was not the
same population as the rows above it. The total branch now uses
`'Store'[Retail segment]`, matching the detail.

**⚠ This changes the Liquor By Banner Total row** wherever the two tables
disagree.

**3.3 — Banner × department Comp Δ% read the wrong grain.**
Tablix7 (Ace/DDL), Tablix8 (Liquor Depot) and Tablix9 (Wine & Beyond) all
pulled *Comp Δ%* from `dsLiquorDepartmentComp` — department-level across **all**
banners — so all three banners displayed the *same* comp number for a given
department. They now read banner × department same-store rows from
`dsBannerDepartmentAll`, keyed on `Banner | Department | Time intelligence`.

**⚠ This changes the Comp Δ% column on all three banner blocks.** This is the
fix `dsBannerDepartmentComp` appears to have been built for and never wired in.

---

## 4. Layout and page geometry

| Item | Before | After | Why |
|---|---|---|---|
| `ReportTitle` | `Top=0mm Left=0.22788cm W=90.59333mm H=9.73667mm` | `Top=0in Left=0.11653in W=8in H=0.38333in` | authored in cm/mm while the rest of the report is inches, and sat 0.027in left of the tables |
| `Textbox8` (Report Date) | `Left=3.92304in` → right edge **6.21in** | `Left=15.20320in` → right edge **17.49153in** | `TextAlign` was already `Right`, but the box floated mid-page on a 17.5in-wide report; its right edge now matches every table and section banner |
| `Textbox26` ("Liquor") | `Left=0.08971in` | `Left=0.11653in` | common left gutter |
| Section `Width` | `18.80805in` | `17.6in` | printable width is 18.6in (19in page − 0.2in margins); 18.80805in overflowed and pushed a blank second page sideways |

Content right edge is now **17.4915in** across the title, date, all six tablixes
and all six section banners, inside a 17.6in section.

---

## Not applied

* **Real query parameters** (Finding 4). Every `CommandText` is still a VB
  expression that bakes the date in as a literal, so Analysis Services still
  cannot reuse a query plan across days or users. Converting to
  `RSCustomDaxFilter(@DateDate, ...)` is worthwhile but rewrites all four
  queries again; better done once the consolidation is validated.
* **Bounding the `DateDate` parameter list** (Finding 5). It still returns every
  date ≤ yesterday. Limiting it changes which dates a user can pick, so that is
  your call.
* **The department-scope difference between blocks** (Finding 3.3 in the
  analysis). `Liquor By Banner` covers every department except Service Items;
  `Liquor By Department` covers only Beer/Wine/Spirits. Each block is internally
  consistent, so the totals add up within a block — but the two blocks are not
  measuring the same thing. Left as authored.

---

## Before you deploy

I have no way to execute this report here, so **nothing below has been run** —
the changes are verified structurally (XML well-formed, no dangling field or
dataset references, all 42 lookups rewired, DAX balanced) but not against data.

1. Run the four queries in `analysis/dax-optimized/` in DAX Studio. Edit
   `__ReportDate` / `__CalendarType` at the top first.
2. Confirm `ROLLUPADDISSUBTOTAL` returns the total rows you expect, and that
   `Grain` / `Same_store_basis` are populated on every row.
3. Render the report side by side with the current production version and diff
   cell by cell. Expect differences **only** in:
   * *Comp Δ%* on Total Retail and Liquor By Banner (fix 3.1)
   * the Liquor By Banner *Total* row (fix 3.2)
   * *Comp Δ%* on all three banner × department blocks (fix 3.3)

   Every other number should be identical. If anything else moves, that is a
   consolidation bug, not an intended fix.
4. `git diff HEAD~1 -- Retail_Performance_Executive_Report.rdl` shows the exact
   edit; `analysis/dax-current/` still holds the pre-change queries for
   comparison.
