#!/usr/bin/env python3
"""
Rebuild Retail_Performance_Executive_Report.rdl:

  1. Collapse the 16 data queries into 4 consolidated datasets.
  2. Apply the filter-consistency fixes (see analysis/PERFORMANCE-ANALYSIS.md, Finding 3).
  3. Rewire the 42 Lookup() expressions onto the consolidated datasets.
  4. Add the tablix filters the consolidated datasets require.
  5. Fix the report header alignment and the page-overflow width.

Byte-preserving where it can be: CRLF line endings are kept, and nothing
outside the elements listed above is touched.
"""
import re
import sys

SRC = 'Retail_Performance_Executive_Report.rdl'

# --------------------------------------------------------------------------
# DAX -> SSRS expression helpers
# --------------------------------------------------------------------------

PARAM_PREAMBLE = (
    '="DEFINE " &\n'
    '"VAR __ReportDate = DATE(" &\n'
    '    Year(Parameters!DateDate.Value) & "," &\n'
    '    Month(Parameters!DateDate.Value) & "," &\n'
    '    Day(Parameters!DateDate.Value) &\n'
    '") " &\n'
    '"VAR __CalendarType = """ &\n'
    '    CStr(Parameters!Calendartype.Value) &\n'
    '""" " &\n'
)


def to_expression(dax):
    """Turn a DAX body into the VB string-concatenation form SSRS expects."""
    lines = [ln.rstrip() for ln in dax.strip('\n').split('\n')]
    parts = []
    for ln in lines:
        if not ln.strip():
            continue
        parts.append('"%s " &' % ln.replace('"', '""'))
    parts[-1] = parts[-1][:-2].rstrip()          # drop the trailing ' &'
    return PARAM_PREAMBLE + '\n'.join(parts)


def xml_escape(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# --------------------------------------------------------------------------
# Shared DAX fragments
# --------------------------------------------------------------------------

TIME_ITEMS = (
    'VAR __TimeItems = { "Actual", "Vs. PY %", "WTD", "WTD vs. PY %", '
    '"PTD", "PTD vs. PY %", "QTD", "QTD vs. PY %", "YTD", "YTD vs. PY %" }'
)
BASE_ITEMS = 'VAR __BaseItems = { "Actual", "WTD", "PTD", "QTD", "YTD" }'
DEPARTMENTS = 'VAR __Departments = { "1 Beer, Cooler & Cider", "2 Wine", "3 Spirits" }'
BASES = 'VAR __Bases = { "All stores", "Same-store" }'
DEPT_EXCLUDE = (
    'FILTER ( VALUES ( \'Product\'[Department] ), '
    '\'Product\'[Department] <> "8 Service Items" ),'
)

# Gross margin is only ever displayed for the "All stores" basis, so keep the
# measure evaluations identical to the pre-consolidation query set instead of
# computing margin for same-store rows nobody reads.
GM_BY_BASIS = (
    '"Gross_margin_value", '
    'IF ( SELECTEDVALUE ( \'Same-store basis\'[Same-store basis] ) = "All stores", '
    '[Gross margin], BLANK () ),'
)
GMPCT_BY_BASIS = (
    '"Gross_margin_pct_value", '
    'IF ( SELECTEDVALUE ( \'Same-store basis\'[Same-store basis] ) = "All stores" '
    '&& SELECTEDVALUE ( \'Time intelligence\'[Time intelligence] ) IN __BaseItems, '
    '[Gross margin %], BLANK () )'
)

DEPT_NAME = (
    '"Department", SWITCH ( \'Product\'[Department], '
    '"1 Beer, Cooler & Cider", "Beer", "2 Wine", "Wine", "3 Spirits", "Spirits", '
    '\'Product\'[Department] ),'
)
DEPT_SORT = (
    '"Department_sort", SWITCH ( \'Product\'[Department], '
    '"1 Beer, Cooler & Cider", 1, "2 Wine", 2, "3 Spirits", 3, 99 ),'
)


# --------------------------------------------------------------------------
# 1. dsSegment   <- dsSegmentTotal + dsTotalSegmentTotal
#                   + dsTotalSegmentComp + dsTotalSegmentCompTotal
# --------------------------------------------------------------------------
# The base branch carries NO 'Same-store basis' filter, exactly as
# dsSegmentTotal / dsTotalSegmentTotal did, so those numbers are unchanged.
# The comp branch gains the "8 Service Items" exclusion its all-stores
# counterpart always had -- Finding 3.1.

DS_SEGMENT = """
%(base)s
VAR __Base =
SUMMARIZECOLUMNS (
ROLLUPADDISSUBTOTAL ( 'Company'[Retail segment], "IsSegmentTotal" ),
'Time intelligence'[Time intelligence],
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
%(dept)s
"Sales_value", [Sales],
"Gross_margin_value", [Gross margin],
"Gross_margin_pct_value", IF ( SELECTEDVALUE ( 'Time intelligence'[Time intelligence] ) IN __BaseItems, [Gross margin %%], BLANK () )
)
VAR __Comp =
SUMMARIZECOLUMNS (
ROLLUPADDISSUBTOTAL ( 'Company'[Retail segment], "IsSegmentTotal" ),
'Time intelligence'[Time intelligence],
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
TREATAS ( { "Same-store" }, 'Same-store basis'[Same-store basis] ),
%(dept)s
"Sales_value", [Sales]
)
VAR __Output =
UNION (
SELECTCOLUMNS ( __Base,
"Retail_segment", 'Company'[Retail segment],
"Grain", IF ( [IsSegmentTotal], "Total", "Detail" ),
"Same_store_basis", "Base",
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", [Gross_margin_value],
"Gross_margin_pct", [Gross_margin_pct_value] ),
SELECTCOLUMNS ( __Comp,
"Retail_segment", 'Company'[Retail segment],
"Grain", IF ( [IsSegmentTotal], "Total", "Detail" ),
"Same_store_basis", "Same-store",
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", BLANK (),
"Gross_margin_pct", BLANK () )
)
EVALUATE __Output
ORDER BY [Same_store_basis], [Grain], [Retail_segment], [Time_intelligence]
""" % {'base': BASE_ITEMS, 'dept': DEPT_EXCLUDE}


# --------------------------------------------------------------------------
# 2. dsLiquorBannerAll  <- dsLiquorBanner + dsLiquorBannerComp
#                          + dsTotalLiquorBanner + dsTotalLiquorCompTotal
# --------------------------------------------------------------------------
# Fixes applied:
#   3.1  the two comp queries gain the "8 Service Items" exclusion.
#   3.2  the total branch filters 'Store'[Retail segment] like the detail rows
#        do, instead of 'Company'[Retail segment] -- so the Total row is the
#        same population as the banner rows above it.

DS_LIQUOR_BANNER = """
%(time)s
%(base)s
%(bases)s
VAR __Other =
SUMMARIZECOLUMNS (
'Store'[Banner],
'Same-store basis'[Same-store basis],
'Time intelligence'[Time intelligence],
TREATAS ( { "Liquor Depot", "Wine & Beyond" }, 'Store'[Banner] ),
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( __Bases, 'Same-store basis'[Same-store basis] ),
TREATAS ( __TimeItems, 'Time intelligence'[Time intelligence] ),
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
TREATAS ( { "Liquor" }, 'Store'[Retail segment] ),
%(dept)s
"Sales_value", [Sales],
%(gm)s
%(gmpct)s
)
VAR __AceDDL =
SUMMARIZECOLUMNS (
'Same-store basis'[Same-store basis],
'Time intelligence'[Time intelligence],
TREATAS ( { "Ace Liquor", "Deep Discount Liquor" }, 'Store'[Banner] ),
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( __Bases, 'Same-store basis'[Same-store basis] ),
TREATAS ( __TimeItems, 'Time intelligence'[Time intelligence] ),
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
TREATAS ( { "Liquor" }, 'Store'[Retail segment] ),
%(dept)s
"Sales_value", [Sales],
%(gm)s
%(gmpct)s
)
VAR __Total =
SUMMARIZECOLUMNS (
'Same-store basis'[Same-store basis],
'Time intelligence'[Time intelligence],
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( __Bases, 'Same-store basis'[Same-store basis] ),
TREATAS ( __TimeItems, 'Time intelligence'[Time intelligence] ),
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
TREATAS ( { "Liquor" }, 'Store'[Retail segment] ),
%(dept)s
"Sales_value", [Sales],
%(gm)s
%(gmpct)s
)
VAR __Output =
UNION (
SELECTCOLUMNS ( __Other,
"Banner", 'Store'[Banner],
"Grain", "Detail",
"Same_store_basis", 'Same-store basis'[Same-store basis],
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", [Gross_margin_value],
"Gross_margin_pct", [Gross_margin_pct_value] ),
SELECTCOLUMNS ( __AceDDL,
"Banner", "Ace Liquor / DDL",
"Grain", "Detail",
"Same_store_basis", 'Same-store basis'[Same-store basis],
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", [Gross_margin_value],
"Gross_margin_pct", [Gross_margin_pct_value] ),
SELECTCOLUMNS ( __Total,
"Banner", "",
"Grain", "Total",
"Same_store_basis", 'Same-store basis'[Same-store basis],
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", [Gross_margin_value],
"Gross_margin_pct", [Gross_margin_pct_value] )
)
EVALUATE __Output
ORDER BY [Same_store_basis], [Grain], [Banner], [Time_intelligence]
""" % {'time': TIME_ITEMS, 'base': BASE_ITEMS, 'bases': BASES,
       'dept': DEPT_EXCLUDE, 'gm': GM_BY_BASIS, 'gmpct': GMPCT_BY_BASIS}


# --------------------------------------------------------------------------
# 3. dsLiquorDepartmentAll <- dsLiquorDepartment + dsLiquorDepartmentComp
#                             + dsTotalLiquorDepartment
#                             + dsTotalLiquorDepartmentComp
# --------------------------------------------------------------------------
# All four carried an identical filter set, so this merge changes nothing.

DS_LIQUOR_DEPT = """
%(time)s
%(base)s
%(bases)s
%(depts)s
VAR __Result =
SUMMARIZECOLUMNS (
ROLLUPADDISSUBTOTAL ( 'Product'[Department], "IsDepartmentTotal" ),
'Same-store basis'[Same-store basis],
'Time intelligence'[Time intelligence],
TREATAS ( __Departments, 'Product'[Department] ),
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( __Bases, 'Same-store basis'[Same-store basis] ),
TREATAS ( __TimeItems, 'Time intelligence'[Time intelligence] ),
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
TREATAS ( { "Liquor" }, 'Product'[Retail segment] ),
"Sales_value", [Sales],
%(gm)s
%(gmpct)s
)
EVALUATE
SELECTCOLUMNS ( __Result,
%(dname)s
%(dsort)s
"Grain", IF ( [IsDepartmentTotal], "Total", "Detail" ),
"Same_store_basis", 'Same-store basis'[Same-store basis],
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", [Gross_margin_value],
"Gross_margin_pct", [Gross_margin_pct_value]
)
ORDER BY [Same_store_basis], [Grain], [Department_sort], [Time_intelligence]
""" % {'time': TIME_ITEMS, 'base': BASE_ITEMS, 'bases': BASES,
       'depts': DEPARTMENTS, 'gm': GM_BY_BASIS, 'gmpct': GMPCT_BY_BASIS,
       'dname': DEPT_NAME, 'dsort': DEPT_SORT}


# --------------------------------------------------------------------------
# 4. dsBannerDepartmentAll <- dsBannersDepartment + dsBannerDepartmentTotal
#                             + dsBannerDepartmentCompTotal
#                             + dsBannerDepartmentComp (was dead)
# --------------------------------------------------------------------------
# All four carried an identical filter set, so this merge changes nothing.
# Reviving the same-store detail rows is what lets Finding 3.4 be fixed: the
# banner x department Comp delta% can finally be read at its own grain.

DS_BANNER_DEPT = """
%(time)s
%(base)s
%(bases)s
%(depts)s
VAR __Other =
SUMMARIZECOLUMNS (
'Store'[Banner],
ROLLUPADDISSUBTOTAL ( 'Product'[Department], "IsDepartmentTotal" ),
'Same-store basis'[Same-store basis],
'Time intelligence'[Time intelligence],
TREATAS ( { "Liquor Depot", "Wine & Beyond" }, 'Store'[Banner] ),
TREATAS ( __Departments, 'Product'[Department] ),
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( __Bases, 'Same-store basis'[Same-store basis] ),
TREATAS ( __TimeItems, 'Time intelligence'[Time intelligence] ),
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
TREATAS ( { "Liquor" }, 'Product'[Retail segment] ),
"Sales_value", [Sales],
%(gm)s
%(gmpct)s
)
VAR __AceDDL =
SUMMARIZECOLUMNS (
ROLLUPADDISSUBTOTAL ( 'Product'[Department], "IsDepartmentTotal" ),
'Same-store basis'[Same-store basis],
'Time intelligence'[Time intelligence],
TREATAS ( { "Ace Liquor", "Deep Discount Liquor" }, 'Store'[Banner] ),
TREATAS ( __Departments, 'Product'[Department] ),
TREATAS ( { __CalendarType }, 'Calendar type'[Calendar type] ),
TREATAS ( __Bases, 'Same-store basis'[Same-store basis] ),
TREATAS ( __TimeItems, 'Time intelligence'[Time intelligence] ),
TREATAS ( { __ReportDate }, 'Date'[Date] ),
TREATAS ( { FALSE () }, 'Store'[Is warehouse] ),
TREATAS ( { "Liquor" }, 'Product'[Retail segment] ),
"Sales_value", [Sales],
%(gm)s
%(gmpct)s
)
VAR __Output =
UNION (
SELECTCOLUMNS ( __Other,
"Banner", 'Store'[Banner],
%(dname)s
%(dsort)s
"Grain", IF ( [IsDepartmentTotal], "Total", "Detail" ),
"Same_store_basis", 'Same-store basis'[Same-store basis],
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", [Gross_margin_value],
"Gross_margin_pct", [Gross_margin_pct_value] ),
SELECTCOLUMNS ( __AceDDL,
"Banner", "Ace Liquor / DDL",
%(dname)s
%(dsort)s
"Grain", IF ( [IsDepartmentTotal], "Total", "Detail" ),
"Same_store_basis", 'Same-store basis'[Same-store basis],
"Time_intelligence", 'Time intelligence'[Time intelligence],
"Sales", [Sales_value],
"Gross_margin", [Gross_margin_value],
"Gross_margin_pct", [Gross_margin_pct_value] )
)
EVALUATE __Output
ORDER BY [Same_store_basis], [Banner], [Grain], [Department_sort], [Time_intelligence]
""" % {'time': TIME_ITEMS, 'base': BASE_ITEMS, 'bases': BASES,
       'depts': DEPARTMENTS, 'gm': GM_BY_BASIS, 'gmpct': GMPCT_BY_BASIS,
       'dname': DEPT_NAME, 'dsort': DEPT_SORT}


NEW_DATASETS = [
    ('dsSegment', DS_SEGMENT,
     ['Retail_segment', 'Grain', 'Same_store_basis', 'Time_intelligence',
      'Sales', 'Gross_margin', 'Gross_margin_pct']),
    ('dsLiquorBannerAll', DS_LIQUOR_BANNER,
     ['Banner', 'Grain', 'Same_store_basis', 'Time_intelligence',
      'Sales', 'Gross_margin', 'Gross_margin_pct']),
    ('dsLiquorDepartmentAll', DS_LIQUOR_DEPT,
     ['Department', 'Department_sort', 'Grain', 'Same_store_basis',
      'Time_intelligence', 'Sales', 'Gross_margin', 'Gross_margin_pct']),
    ('dsBannerDepartmentAll', DS_BANNER_DEPT,
     ['Banner', 'Department', 'Department_sort', 'Grain', 'Same_store_basis',
      'Time_intelligence', 'Sales', 'Gross_margin', 'Gross_margin_pct']),
]

# old dataset name -> (new dataset name, Grain literal, Same_store_basis literal)
LOOKUP_MAP = {
    'dsTotalSegmentComp':          ('dsSegment',             'Detail', 'Same-store'),
    'dsTotalSegmentTotal':         ('dsSegment',             'Total',  'Base'),
    'dsTotalSegmentCompTotal':     ('dsSegment',             'Total',  'Same-store'),
    'dsLiquorBannerComp':          ('dsLiquorBannerAll',     'Detail', 'Same-store'),
    'dsTotalLiquorBanner':         ('dsLiquorBannerAll',     'Total',  'All stores'),
    'dsTotalLiquorCompTotal':      ('dsLiquorBannerAll',     'Total',  'Same-store'),
    'dsLiquorDepartmentComp':      ('dsLiquorDepartmentAll', 'Detail', 'Same-store'),
    'dsTotalLiquorDepartment':     ('dsLiquorDepartmentAll', 'Total',  'All stores'),
    'dsTotalLiquorDepartmentComp': ('dsLiquorDepartmentAll', 'Total',  'Same-store'),
    'dsBannerDepartmentTotal':     ('dsBannerDepartmentAll', 'Total',  'All stores'),
    'dsBannerDepartmentCompTotal': ('dsBannerDepartmentAll', 'Total',  'Same-store'),
}

OLD_DATA_DATASETS = [
    'dsSegmentTotal', 'dsTotalSegmentComp', 'dsTotalSegmentTotal',
    'dsTotalSegmentCompTotal', 'dsLiquorBannerComp', 'dsTotalLiquorBanner',
    'dsTotalLiquorCompTotal', 'dsLiquorDepartment', 'dsLiquorDepartmentComp',
    'dsLiquorBanner', 'dsTotalLiquorDepartment', 'dsTotalLiquorDepartmentComp',
    'dsBannersDepartment', 'dsBannerDepartmentTotal', 'dsBannerDepartmentCompTotal',
]

# tablix -> (new dataset, Grain, Same_store_basis)
TABLIX_BIND = {
    'Tablix4': ('dsSegment',             'Detail', 'Base'),
    'Tablix5': ('dsLiquorBannerAll',     'Detail', 'All stores'),
    'Tablix6': ('dsLiquorDepartmentAll', 'Detail', 'All stores'),
    'Tablix7': ('dsBannerDepartmentAll', 'Detail', 'All stores'),
    'Tablix8': ('dsBannerDepartmentAll', 'Detail', 'All stores'),
    'Tablix9': ('dsBannerDepartmentAll', 'Detail', 'All stores'),
}

# Finding 3.4 -- the banner x department Comp delta% cells were reading the
# department-level comp across ALL banners, so every banner showed the same
# number. Repoint them at their own banner x department grain.
COMP_GRAIN_FIX = {'Textbox132', 'Textbox153', 'Textbox174'}


def build_dataset_xml(name, dax, fields, indent='    '):
    cmd = xml_escape(to_expression(dax))
    f = '\n'.join(
        '%s    <Field Name="%s">\n'
        '%s      <DataField>[%s]</DataField>\n'
        '%s    </Field>' % (indent, n, indent, n, indent) for n in fields
    )
    return (
        '%s<DataSet Name="%s">\n'
        '%s  <Query>\n'
        '%s    <DataSourceName>dsGlobalRetailModel</DataSourceName>\n'
        '%s    <CommandText>%s</CommandText>\n'
        '%s  </Query>\n'
        '%s  <Fields>\n%s\n%s  </Fields>\n'
        '%s</DataSet>' % (indent, name, indent, indent, indent, cmd,
                          indent, indent, f, indent, indent)
    )


def split_args(inner):
    args, depth, cur = [], 0, ''
    for ch in inner:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        elif ch == ',' and depth == 0:
            args.append(cur.strip())
            cur = ''
            continue
        cur += ch
    args.append(cur.strip())
    return args


def main():
    raw = open(SRC, 'rb').read()
    crlf_before = raw.count(b'\r\n')
    s = raw.decode('utf-8')
    nl = '\r\n' if '\r\n' in s else '\n'
    s = s.replace('\r\n', '\n')
    changes = []

    # ---------------------------------------------------------------- 1. datasets
    removed = 0
    for name in OLD_DATA_DATASETS:
        pat = re.compile(r'\n[ \t]*<DataSet Name="%s">.*?</DataSet>' % re.escape(name), re.S)
        s, n = pat.subn('', s, count=1)
        assert n == 1, 'dataset not found: %s' % name
        removed += 1
    changes.append('removed %d old data datasets' % removed)

    new_xml = '\n'.join('\n' + build_dataset_xml(n, d, f) for n, d, f in NEW_DATASETS)
    s = s.replace('\n  </DataSets>', new_xml + '\n  </DataSets>', 1)
    changes.append('added %d consolidated datasets' % len(NEW_DATASETS))

    # ---------------------------------------------------------------- 2. lookups
    lookups = 0
    grain_fixes = 0

    def rewrite_textbox(m):
        nonlocal lookups, grain_fixes
        tbname, inner = m.group(1), m.group(2)
        vm = re.search(r'<Value>(.*?)</Value>', inner, re.S)
        if not vm or 'Lookup' in vm.group(1) is False or 'Lookup' not in vm.group(1):
            return m.group(0)
        expr = vm.group(1)
        plain = expr.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        body = plain.strip()
        args = split_args(body[body.index('(') + 1:body.rindex(')')])
        if len(args) != 4:
            return m.group(0)
        key, dest, result, dsref = args
        old = dsref.strip().strip('"')

        if tbname in COMP_GRAIN_FIX:
            # Finding 3.4: read the comp at banner x department grain instead of
            # department-across-all-banners.
            new_ds, grain, basis = 'dsBannerDepartmentAll', 'Detail', 'Same-store'
            key = 'First(Fields!Banner.Value) & "|" & ' + key.strip()
            dest = 'Fields!Banner.Value & "|" & ' + dest.strip()
            grain_fixes += 1
        elif old in LOOKUP_MAP:
            new_ds, grain, basis = LOOKUP_MAP[old]
        else:
            return m.group(0)

        key = '%s & "|%s|%s"' % (key.strip(), grain, basis)
        dest = ('%s & "|" & Fields!Grain.Value & "|" & Fields!Same_store_basis.Value'
                % dest.strip())
        new_expr = 'Lookup(\n    %s,\n\n    %s,\n\n    %s,\n\n    "%s"\n)' % (
            key, dest, result.strip(), new_ds)
        lookups += 1
        return m.group(0).replace(vm.group(1), '=' + xml_escape(new_expr))

    s = re.sub(r'<Textbox Name="([^"]+)">(.*?)</Textbox>', rewrite_textbox, s, flags=re.S)
    changes.append('rewired %d Lookup() expressions (%d repointed to the correct '
                   'banner x department grain)' % (lookups, grain_fixes))

    # ---------------------------------------------------------------- 3. tablixes
    bound = 0
    for tab, (ds, grain, basis) in TABLIX_BIND.items():
        m = re.search(r'(<Tablix Name="%s">.*?</Tablix>)' % tab, s, re.S)
        assert m, 'tablix missing: %s' % tab
        blk = m.group(1)
        blk2 = re.sub(r'<DataSetName>[^<]+</DataSetName>',
                      '<DataSetName>%s</DataSetName>' % ds, blk, count=1)
        extra = (
            '<Filter>\n'
            '                <FilterExpression>=Fields!Grain.Value</FilterExpression>\n'
            '                <Operator>Equal</Operator>\n'
            '                <FilterValues>\n'
            '                  <FilterValue>%s</FilterValue>\n'
            '                </FilterValues>\n'
            '              </Filter>\n'
            '              <Filter>\n'
            '                <FilterExpression>=Fields!Same_store_basis.Value</FilterExpression>\n'
            '                <Operator>Equal</Operator>\n'
            '                <FilterValues>\n'
            '                  <FilterValue>%s</FilterValue>\n'
            '                </FilterValues>\n'
            '              </Filter>\n' % (grain, basis)
        )
        if re.search(r'<DataSetName>%s</DataSetName>\s*<Filters>' % ds, blk2):
            blk2 = re.sub(r'(<DataSetName>%s</DataSetName>\s*<Filters>\s*)' % ds,
                          r'\1' + extra + '              ', blk2, count=1)
        else:
            blk2 = re.sub(r'(<DataSetName>%s</DataSetName>\n)' % ds,
                          r'\1            <Filters>\n              ' + extra
                          + '            </Filters>\n', blk2, count=1)
        assert blk2 != blk
        s = s.replace(blk, blk2, 1)
        bound += 1
    changes.append('rebound %d tablixes and added their grain/basis filters' % bound)

    # ---------------------------------------------------------------- 4. layout
    CONTENT_RIGHT = 17.49153
    layout = 0

    def set_child(block_re, tag, value):
        nonlocal s, layout
        m = re.search(block_re, s, re.S)
        assert m, block_re
        blk = m.group(0)
        blk2 = re.sub(r'<%s>[^<]*</%s>' % (tag, tag), '<%s>%s</%s>' % (tag, value, tag),
                      blk, count=1)
        assert blk2 != blk, (tag, block_re)
        s = s.replace(blk, blk2, 1)
        layout += 1

    # Title: was authored in cm/mm while the whole rest of the report is in
    # inches, and sat 0.027in left of the tables. Normalise and align.
    tre = r'<Textbox Name="ReportTitle">.*?</Textbox>'
    set_child(tre, 'Top', '0in')
    set_child(tre, 'Left', '0.11653in')
    set_child(tre, 'Width', '8in')
    set_child(tre, 'Height', '0.38333in')

    # Report date: TextAlign was already Right but the box itself ended at
    # 6.21in on a 17.49in-wide report. Pin its right edge to the content edge.
    d8 = r'<Textbox Name="Textbox8">.*?</Textbox>'
    set_child(d8, 'Left', '%.5fin' % (CONTENT_RIGHT - 2.28833))

    # "Liquor" section label: match the common left gutter.
    set_child(r'<Textbox Name="Textbox26">.*?</Textbox>', 'Left', '0.11653in')

    # Section width was 18.80805in against 18.6in of printable width
    # (19in page - 0.2in margins), which pushes a blank second page sideways.
    m = re.search(r'(</Body>\s*<Width>)[^<]*(</Width>)', s, re.S)
    assert m
    s = s[:m.start()] + m.group(1) + '17.6in' + m.group(2) + s[m.end():]
    layout += 1
    changes.append('normalised %d header/page geometry values' % layout)

    # ---------------------------------------------------------------- checks
    for name in OLD_DATA_DATASETS:
        left = re.findall(r'\b%s\b(?![A-Za-z0-9_])' % name, s)
        assert not left, 'stale reference to %s: %d' % (name, len(left))
    assert 'dsBannerDepartmentComp' not in s
    for n, _, _ in NEW_DATASETS:
        assert s.count('<DataSet Name="%s">' % n) == 1

    out = s.replace('\n', nl).encode('utf-8')
    open(SRC, 'wb').write(out)

    print('rewrote %s' % SRC)
    for c in changes:
        print('  - %s' % c)
    print('  - CRLF before=%d after=%d' % (crlf_before, out.count(b'\r\n')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
