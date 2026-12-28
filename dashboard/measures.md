# Power BI measures

The DAX formulas in the dashboard file, by table.

## dim_fund

```
Selected fund = SELECTEDVALUE(dim_fund[fund], "All funds")
```

## fact_aum

```
AUM (lakh crore) =
VAR MaxDate = MAX(fact_aum[date])
RETURN CALCULATE(SUM(fact_aum[aum_lakh_crore]), fact_aum[date] = MaxDate)
```

```
Industry AUM (lakh crore) = 81
```

```
Industry schemes = 1908
```

## fact_benchmark

```
Nifty 50 =
VAR MaxDate = CALCULATE(MAX(fact_benchmark[date]), fact_benchmark[index_name] = "NIFTY50")
RETURN CALCULATE(SUM(fact_benchmark[close_value]), fact_benchmark[index_name] = "NIFTY50", fact_benchmark[date] = MaxDate)
```

```
Nifty 100 value of Rs. 100 =
VAR MinDate = CALCULATE(MIN(fact_benchmark[date]), ALLSELECTED(dim_date))
VAR ThisDate = MAX(fact_benchmark[date])
VAR StartValue = CALCULATE(SUM(fact_benchmark[close_value]), REMOVEFILTERS(dim_date), fact_benchmark[index_name] = "NIFTY100", fact_benchmark[date] = MinDate)
VAR ThisValue = CALCULATE(SUM(fact_benchmark[close_value]), REMOVEFILTERS(dim_date), fact_benchmark[index_name] = "NIFTY100", fact_benchmark[date] = ThisDate)
RETURN DIVIDE(ThisValue, StartValue) * 100
```

## fact_category

```
Net inflow (crore) = SUM(fact_category[net_inflow_crore])
```

## fact_folio

```
Folios (crore) =
VAR MaxDate = MAX(fact_folio[date])
RETURN CALCULATE(SUM(fact_folio[total_folios_crore]), fact_folio[date] = MaxDate)
```

## fact_holdings

```
Sector weight % =
DIVIDE(
    SUM(fact_holdings[weight_pct]),
    CALCULATE(DISTINCTCOUNT(fact_holdings[amfi_code]), REMOVEFILTERS(fact_holdings[sector]))
)
```

## fact_nav

```
Latest NAV =
VAR MaxDate = MAX(fact_nav[date])
RETURN CALCULATE(AVERAGE(fact_nav[nav]), fact_nav[date] = MaxDate)
```

```
Fund value of Rs. 100 =
VAR MinDate = CALCULATE(MIN(fact_nav[date]), ALLSELECTED(dim_date))
VAR ThisDate = MAX(fact_nav[date])
RETURN
AVERAGEX(
    VALUES(dim_fund[amfi_code]),
    VAR StartNav = CALCULATE(SUM(fact_nav[nav]), REMOVEFILTERS(dim_date), fact_nav[date] = MinDate)
    VAR ThisNav = CALCULATE(SUM(fact_nav[nav]), REMOVEFILTERS(dim_date), fact_nav[date] = ThisDate)
    RETURN DIVIDE(ThisNav, StartNav) * 100
)
```

## fact_sip

```
SIP inflow (crore) = SUM(fact_sip[sip_inflow_crore])
```

```
Latest SIP inflow (crore) =
VAR MaxDate = MAX(fact_sip[date])
RETURN CALCULATE(SUM(fact_sip[sip_inflow_crore]), fact_sip[date] = MaxDate)
```

```
Active SIP accounts (crore) =
VAR MaxDate = MAX(fact_sip[date])
RETURN CALCULATE(SUM(fact_sip[active_sip_accounts_crore]), fact_sip[date] = MaxDate)
```

```
SIP accounts growth YoY =
VAR MaxDate = MAX(fact_sip[date])
VAR NowAccounts = CALCULATE(SUM(fact_sip[active_sip_accounts_crore]), fact_sip[date] = MaxDate)
VAR YearAgo = CALCULATE(SUM(fact_sip[active_sip_accounts_crore]), REMOVEFILTERS(dim_date), fact_sip[date] = EDATE(MaxDate, -12))
RETURN DIVIDE(NowAccounts - YearAgo, YearAgo)
```

## fact_transactions

```
Transaction amount (crore) = DIVIDE(SUM(fact_transactions[amount_inr]), 10000000)
```

```
Transactions = COUNTROWS(fact_transactions)
```

```
Investors = DISTINCTCOUNT(fact_transactions[investor_id])
```

```
Average SIP (Rs.) = CALCULATE(AVERAGE(fact_transactions[amount_inr]), KEEPFILTERS(fact_transactions[transaction_type] = "SIP"))
```

The industry AUM (Rs. 81 lakh crore) and number of schemes (1,908) are fixed values from the project brief. They are not in any of the datasets.
