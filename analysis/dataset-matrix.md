# Machine-extracted dataset matrix

Generated from the RDL `CommandText` of every data dataset. Filters in source order.

## dsBannerDepartmentComp

- `SUMMARIZECOLUMNS` calls: **2**
- group-by [0]: `'Store'[Banner], 'Product'[Department], 'Time intelligence'[Time intelligence]`
- group-by [1]: `'Product'[Department], 'Time intelligence'[Time intelligence]`
- filter: `'Store'[Banner]` = `{ "Liquor Depot", "Wine & Beyond" }`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Retail segment]` = `{ "Liquor" }`
- filter: `'Store'[Banner]` = `{ "Ace Liquor", "Deep Discount Liquor" }`
- measures: `Sales_value`

## dsBannerDepartmentCompTotal

- `SUMMARIZECOLUMNS` calls: **2**
- group-by [0]: `'Store'[Banner], 'Time intelligence'[Time intelligence]`
- group-by [1]: `'Time intelligence'[Time intelligence]`
- filter: `'Store'[Banner]` = `{ "Liquor Depot", "Wine & Beyond" }`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Retail segment]` = `{ "Liquor" }`
- filter: `'Store'[Banner]` = `{ "Ace Liquor", "Deep Discount Liquor" }`
- measures: `Sales_value`

## dsBannerDepartmentTotal

- `SUMMARIZECOLUMNS` calls: **2**
- group-by [0]: `'Store'[Banner],'Time intelligence'[Time intelligence]`
- group-by [1]: `'Time intelligence'[Time intelligence]`
- filter: `'Store'[Banner]` = `{"Liquor Depot","Wine & Beyond"}`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{__CalendarType}`
- filter: `'Same-store basis'[Same-store basis]` = `{"All stores"}`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{__ReportDate}`
- filter: `'Store'[Is warehouse]` = `{FALSE()}`
- filter: `'Product'[Retail segment]` = `{"Liquor"}`
- filter: `'Store'[Banner]` = `{"Ace Liquor","Deep Discount Liquor"}`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

## dsBannersDepartment

- `SUMMARIZECOLUMNS` calls: **2**
- group-by [0]: `'Store'[Banner], 'Product'[Department], 'Time intelligence'[Time intelligence]`
- group-by [1]: `'Product'[Department], 'Time intelligence'[Time intelligence]`
- filter: `'Store'[Banner]` = `{ "Liquor Depot", "Wine & Beyond" }`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "All stores" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Retail segment]` = `{ "Liquor" }`
- filter: `'Store'[Banner]` = `{ "Ace Liquor", "Deep Discount Liquor" }`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

## dsLiquorBanner

- `SUMMARIZECOLUMNS` calls: **2**
- group-by [0]: `'Store'[Banner],'Time intelligence'[Time intelligence]`
- group-by [1]: `'Time intelligence'[Time intelligence]`
- filter: `'Calendar type'[Calendar type]` = `{__CalendarType}`
- filter: `'Same-store basis'[Same-store basis]` = `{"All stores"}`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{__ReportDate}`
- filter: `'Store'[Is warehouse]` = `{FALSE()}`
- filter: `'Store'[Retail segment]` = `{"Liquor"}`
- filter: `'Store'[Banner]` = `{"Liquor Depot","Wine & Beyond"}`
- filter: `'Store'[Banner]` = `{"Ace Liquor","Deep Discount Liquor"}`
- filter: `'Product'[Department] <> "8 Service Items"`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

## dsLiquorBannerComp

- `SUMMARIZECOLUMNS` calls: **2**
- group-by [0]: `'Store'[Banner], 'Time intelligence'[Time intelligence]`
- group-by [1]: `'Time intelligence'[Time intelligence]`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Store'[Retail segment]` = `{ "Liquor" }`
- filter: `'Store'[Banner]` = `{ "Ace Liquor", "Deep Discount Liquor" }`
- measures: `Sales_value`

## dsLiquorDepartment

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Product'[Department], 'Time intelligence'[Time intelligence]`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "All stores" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Retail segment]` = `{ "Liquor" }`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

## dsLiquorDepartmentComp

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Product'[Department], 'Time intelligence'[Time intelligence]`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Retail segment]` = `{ "Liquor" }`
- measures: `Sales_value`

## dsSegmentTotal

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Company'[Retail segment], 'Time intelligence'[Time intelligence]`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Department] <> "8 Service Items"`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

## dsTotalLiquorBanner

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Time intelligence'[Time intelligence]`
- filter: `'Company'[Retail segment]` = `{ "Liquor" }`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "All stores" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Department] <> "8 Service Items"`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

## dsTotalLiquorCompTotal

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Time intelligence'[Time intelligence]`
- filter: `'Company'[Retail segment]` = `{ "Liquor" }`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- measures: `Sales_value`

## dsTotalLiquorDepartment

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Time intelligence'[Time intelligence]`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "All stores" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Retail segment]` = `{ "Liquor" }`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

## dsTotalLiquorDepartmentComp

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Time intelligence'[Time intelligence]`
- filter: `'Product'[Department]` = `__Departments`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- filter: `'Time intelligence'[Time intelligence]` = `__TimeItems`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Retail segment]` = `{ "Liquor" }`
- measures: `Sales_value`

## dsTotalSegmentComp

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Company'[Retail segment], 'Time intelligence'[Time intelligence]`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- measures: `Sales_value`

## dsTotalSegmentCompTotal

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Time intelligence'[Time intelligence]`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Same-store basis'[Same-store basis]` = `{ "Same-store" }`
- filter: `'Product'[Department] <> "8 Service Items"`
- measures: `Sales_value`

## dsTotalSegmentTotal

- `SUMMARIZECOLUMNS` calls: **1**
- group-by [0]: `'Time intelligence'[Time intelligence]`
- filter: `'Date'[Date]` = `{ __ReportDate }`
- filter: `'Calendar type'[Calendar type]` = `{ __CalendarType }`
- filter: `'Store'[Is warehouse]` = `{ FALSE() }`
- filter: `'Product'[Department] <> "8 Service Items"`
- measures: `Gross_margin_pct_value`, `Gross_margin_value`, `Sales_value`

