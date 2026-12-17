"""Day 1: download NAV history for 6 schemes from the mfapi.in API.

Run from anywhere:
    python scripts/live_nav_fetch.py

Saves one CSV per scheme as data/raw/live_nav_<code>.csv. It also compares the
fund that the API returns with the fund named in the project brief, and saves the
result as reports/live_nav_code_check.csv. Several codes in the brief belong to
other funds, so check that file before using the data.
"""

import sys
import time
from pathlib import Path

import pandas as pd
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CHECK_PATH = PROJECT_ROOT / "reports" / "live_nav_code_check.csv"

API_URL = "https://api.mfapi.in/mf/{code}"
TIMEOUT_SECONDS = 30
ATTEMPTS = 3

# code -> (fund named in the brief, fund house word, accepted words in the scheme name)
SCHEMES = {
    125497: ("HDFC Top 100 Direct", "hdfc", ("top 100", "large cap")),
    119551: ("SBI Bluechip", "sbi", ("bluechip", "blue chip", "large cap")),
    120503: ("ICICI Bluechip", "icici", ("bluechip", "blue chip", "large cap")),
    118632: ("Nippon Large Cap", "nippon", ("large cap",)),
    119092: ("Axis Bluechip", "axis", ("bluechip", "blue chip", "large cap")),
    120841: ("Kotak Bluechip", "kotak", ("bluechip", "blue chip", "large cap")),
}


def fetch_scheme(code: int) -> dict:
    """Download one scheme as JSON, trying again if the connection fails."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = requests.get(API_URL.format(code=code), timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            payload = response.json()
            if not payload.get("data") or not payload.get("meta"):
                raise ValueError("the API returned no NAV records")
            return payload
        except (requests.RequestException, ValueError) as err:
            if attempt == ATTEMPTS:
                raise RuntimeError(f"{code}: failed after {ATTEMPTS} attempts ({err})") from err
            time.sleep(2 * attempt)


def to_table(payload: dict) -> pd.DataFrame:
    """Turn the API response into a table sorted from oldest to newest."""
    df = pd.DataFrame(payload["data"])
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df.insert(0, "amfi_code", payload["meta"]["scheme_code"])
    df["scheme_name"] = payload["meta"]["scheme_name"]
    df["fund_house"] = payload["meta"]["fund_house"]
    return df.sort_values("date").reset_index(drop=True)


def matches_brief(code: int, meta: dict) -> bool:
    """Check whether the returned fund is the one named in the brief."""
    _, house, words = SCHEMES[code]
    return house in meta["fund_house"].lower() and any(
        w in meta["scheme_name"].lower() for w in words
    )


def main() -> int:
    """Download every scheme, save the files and report mismatches."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CHECK_PATH.parent.mkdir(parents=True, exist_ok=True)
    results, errors = [], []

    for code, (brief_name, _, _) in SCHEMES.items():
        try:
            payload = fetch_scheme(code)
            table = to_table(payload)
        except (RuntimeError, KeyError, ValueError) as err:
            errors.append(str(err))
            print(f"FAILED  {err}", file=sys.stderr)
            continue
        table.to_csv(RAW_DIR / f"live_nav_{code}.csv", index=False)
        match = matches_brief(code, payload["meta"])
        results.append(
            {
                "amfi_code": code,
                "fund_in_brief": brief_name,
                "fund_returned_by_api": payload["meta"]["scheme_name"],
                "fund_house_returned": payload["meta"]["fund_house"],
                "matches_brief": "yes" if match else "no",
                "rows": len(table),
                "first_date": f"{table['date'].iloc[0]:%Y-%m-%d}",
                "last_date": f"{table['date'].iloc[-1]:%Y-%m-%d}",
                "latest_nav": table["nav"].iloc[-1],
            }
        )
        print(f"{'OK      ' if match else 'MISMATCH'} {code}  {len(table):,} rows  "
              f"brief: {brief_name}  |  API: {payload['meta']['scheme_name']}")

    if results:
        pd.DataFrame(results).to_csv(CHECK_PATH, index=False)
        wrong = sum(r["matches_brief"] == "no" for r in results)
        print(f"\nSaved {len(results)} of {len(SCHEMES)} schemes. "
              f"{wrong} returned a different fund from the brief.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
