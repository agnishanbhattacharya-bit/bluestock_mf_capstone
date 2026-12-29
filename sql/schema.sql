-- Bluestock Mutual Fund Analytics: SQLite star schema
--
-- Two dimension tables (dim_fund, dim_date) and nine fact tables.
-- Column names match the cleaned CSVs in data/processed, so each file loads
-- straight into its table. Dates are stored as 'YYYY-MM-DD' text, booleans
-- as 0 or 1, and amounts carry their unit in the column name.
--
-- Run on an empty database, or run again to rebuild: every table is dropped first.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS fact_benchmark;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_portfolio;
DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_sip_industry;
DROP TABLE IF EXISTS fact_category_inflows;
DROP TABLE IF EXISTS fact_folio_count;
DROP TABLE IF EXISTS dim_fund;
DROP TABLE IF EXISTS dim_date;


-- ------------------------------------------------------------ dimensions

-- One row per scheme (40). Regular and Direct plans are separate schemes.
CREATE TABLE dim_fund (
    amfi_code           TEXT PRIMARY KEY,
    fund_name           TEXT NOT NULL,     -- scheme name without the plan
    scheme_name         TEXT NOT NULL,
    fund_house          TEXT NOT NULL,
    category            TEXT NOT NULL CHECK (category IN ('Equity', 'Debt', 'Hybrid')),
    sub_category        TEXT NOT NULL,
    plan                TEXT NOT NULL CHECK (plan IN ('Regular', 'Direct')),
    launch_date         TEXT,
    benchmark           TEXT NOT NULL,     -- official benchmark name
    benchmark_index     TEXT NOT NULL,     -- matching series in fact_benchmark
    benchmark_is_proxy  INTEGER NOT NULL CHECK (benchmark_is_proxy IN (0, 1)),
    expense_ratio_pct   REAL CHECK (expense_ratio_pct BETWEEN 0 AND 3),
    exit_load_pct       REAL,
    min_sip_amount      INTEGER,
    min_lumpsum_amount  INTEGER,
    fund_manager        TEXT,
    risk_category       TEXT CHECK (risk_category IN
                            ('Low', 'Moderate', 'Moderately High', 'High', 'Very High')),
    sebi_category_code  TEXT
);

-- One row per calendar day, built by the ETL to cover every date in the data.
CREATE TABLE dim_date (
    date_id         INTEGER PRIMARY KEY,   -- YYYYMMDD
    date            TEXT NOT NULL UNIQUE,  -- YYYY-MM-DD, used by the fact tables
    year            INTEGER NOT NULL,
    quarter         INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month           INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name      TEXT NOT NULL,
    day             INTEGER NOT NULL,
    day_name        TEXT NOT NULL,
    is_weekday      INTEGER NOT NULL CHECK (is_weekday IN (0, 1)),
    financial_year  TEXT NOT NULL          -- April to March, e.g. FY2024-25
);


-- ------------------------------------------------------------ daily prices

CREATE TABLE fact_nav (
    amfi_code         TEXT NOT NULL REFERENCES dim_fund (amfi_code),
    nav_date          TEXT NOT NULL REFERENCES dim_date (date),
    nav               REAL NOT NULL CHECK (nav > 0),
    daily_return_pct  REAL,                -- blank on each fund's first day
    is_filled         INTEGER NOT NULL CHECK (is_filled IN (0, 1)),
    is_large_move     INTEGER NOT NULL CHECK (is_large_move IN (0, 1)),
    PRIMARY KEY (amfi_code, nav_date)
);

CREATE TABLE fact_benchmark (
    index_name        TEXT NOT NULL,       -- matches dim_fund.benchmark_index
    date              TEXT NOT NULL REFERENCES dim_date (date),
    close_value       REAL NOT NULL CHECK (close_value > 0),
    daily_return_pct  REAL,
    is_filled         INTEGER NOT NULL CHECK (is_filled IN (0, 1)),
    is_large_move     INTEGER NOT NULL CHECK (is_large_move IN (0, 1)),
    PRIMARY KEY (index_name, date)
);


-- ------------------------------------------------------------ scheme level

CREATE TABLE fact_transactions (
    tx_id               TEXT PRIMARY KEY,
    investor_id         TEXT NOT NULL,
    transaction_date    TEXT NOT NULL REFERENCES dim_date (date),
    amfi_code           TEXT NOT NULL REFERENCES dim_fund (amfi_code),
    transaction_type    TEXT NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr          INTEGER NOT NULL CHECK (amount_inr > 0),
    net_flow_inr        INTEGER NOT NULL,  -- negative for redemptions
    state               TEXT,
    city                TEXT,
    city_tier           TEXT CHECK (city_tier IN ('T30', 'B30')),
    age_group           TEXT CHECK (age_group IN ('18-25', '26-35', '36-45', '46-55', '56+')),
    gender              TEXT,
    annual_income_lakh  REAL,
    payment_mode        TEXT,
    kyc_status          TEXT CHECK (kyc_status IN ('Verified', 'Pending')),
    flag_below_min_sip  INTEGER NOT NULL CHECK (flag_below_min_sip IN (0, 1))
);

-- Figures as supplied in 07_scheme_performance.csv. They don't match the NAV
-- history, so the analysis uses the metrics in reports/metrics instead.
CREATE TABLE fact_performance (
    amfi_code                  TEXT PRIMARY KEY REFERENCES dim_fund (amfi_code),
    scheme_name                TEXT,
    fund_house                 TEXT,
    sub_category               TEXT,
    plan                       TEXT,
    return_1yr_pct             REAL,
    return_3yr_pct             REAL,
    return_5yr_pct             REAL,
    benchmark_3yr_pct          REAL,
    alpha                      REAL,
    beta                       REAL,
    sharpe_ratio               REAL,
    sortino_ratio              REAL,
    std_dev_ann_pct            REAL,
    max_drawdown_pct           REAL CHECK (max_drawdown_pct <= 0),
    aum_crore                  INTEGER,    -- scheme AUM in Rs. crore
    expense_ratio_pct          REAL,
    morningstar_rating         INTEGER CHECK (morningstar_rating BETWEEN 1 AND 5),
    risk_grade                 TEXT,
    flag_negative_sharpe       INTEGER NOT NULL CHECK (flag_negative_sharpe IN (0, 1)),
    flag_expense_out_of_range  INTEGER NOT NULL CHECK (flag_expense_out_of_range IN (0, 1))
);

CREATE TABLE fact_portfolio (
    amfi_code          TEXT NOT NULL REFERENCES dim_fund (amfi_code),
    stock_symbol       TEXT NOT NULL,
    stock_name         TEXT,
    sector             TEXT,
    weight_pct         REAL NOT NULL CHECK (weight_pct > 0 AND weight_pct <= 100),
    market_value_cr    REAL,
    current_price_inr  REAL,              -- unreliable, see cleaning report
    portfolio_date     TEXT NOT NULL REFERENCES dim_date (date),
    PRIMARY KEY (amfi_code, stock_symbol)
);


-- ------------------------------------------------------------ industry level

CREATE TABLE fact_aum (
    date            TEXT NOT NULL REFERENCES dim_date (date),
    fund_house      TEXT NOT NULL,
    aum_lakh_crore  REAL NOT NULL,         -- fund house AUM in Rs. lakh crore
    aum_crore       INTEGER NOT NULL,      -- same figure in Rs. crore
    num_schemes     INTEGER,
    PRIMARY KEY (date, fund_house)
);

CREATE TABLE fact_sip_industry (
    month                      TEXT PRIMARY KEY,   -- YYYY-MM
    month_date                 TEXT NOT NULL REFERENCES dim_date (date),
    sip_inflow_crore           INTEGER NOT NULL,
    active_sip_accounts_crore  REAL,
    new_sip_accounts_lakh      REAL,
    sip_aum_lakh_crore         REAL,
    yoy_growth_pct             REAL,              -- blank for the first 12 months
    flag_repeated_inflow       INTEGER NOT NULL CHECK (flag_repeated_inflow IN (0, 1)),
    flag_new_accounts_spike    INTEGER NOT NULL CHECK (flag_new_accounts_spike IN (0, 1))
);

CREATE TABLE fact_category_inflows (
    month             TEXT NOT NULL,
    category          TEXT NOT NULL,
    net_inflow_crore  REAL NOT NULL,
    month_date        TEXT NOT NULL REFERENCES dim_date (date),
    financial_year    TEXT NOT NULL,
    PRIMARY KEY (month, category)
);

CREATE TABLE fact_folio_count (
    month                 TEXT PRIMARY KEY,
    total_folios_crore    REAL NOT NULL,
    equity_folios_crore   REAL,
    debt_folios_crore     REAL,
    hybrid_folios_crore   REAL,
    others_folios_crore   REAL,
    month_date            TEXT NOT NULL REFERENCES dim_date (date)
);


-- ------------------------------------------------------------ indexes
-- Primary keys are already indexed. These cover the other common joins and filters.

CREATE INDEX idx_nav_date            ON fact_nav (nav_date);
CREATE INDEX idx_benchmark_date      ON fact_benchmark (date);
CREATE INDEX idx_tx_amfi_code        ON fact_transactions (amfi_code);
CREATE INDEX idx_tx_date             ON fact_transactions (transaction_date);
CREATE INDEX idx_tx_investor         ON fact_transactions (investor_id);
CREATE INDEX idx_tx_state            ON fact_transactions (state);
CREATE INDEX idx_portfolio_sector    ON fact_portfolio (sector);
CREATE INDEX idx_fund_house          ON dim_fund (fund_house);
