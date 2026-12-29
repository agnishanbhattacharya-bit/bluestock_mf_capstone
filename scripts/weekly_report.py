"""Weekly performance summary as an HTML email.

    python scripts/weekly_report.py                    last week in the database
    python scripts/weekly_report.py --date 2026-03-13  the week ending on a date
    python scripts/weekly_report.py --send             save it and email it

The page is saved to reports/weekly. --send needs EMAIL_USER, EMAIL_PASSWORD
and EMAIL_TO in a .env file in the project folder (see README.md). Run
etl_pipeline.py and compute_metrics.py first.
"""

import argparse
import os
import smtplib
import sys
from email.message import EmailMessage
from html import escape

import pandas as pd

from compute_metrics import METRICS_DIR, PROJECT_ROOT, daily_returns, load_data, short_name

OUT_DIR = PROJECT_ROOT / "reports" / "weekly"
LIVE_NAV_PATH = PROJECT_ROOT / "data" / "processed" / "live_nav.csv"
ENV_PATH = PROJECT_ROOT / ".env"

WEEK = 5  # trading days
INDICES = {"NIFTY50": "Nifty 50", "NIFTY100": "Nifty 100"}

NAVY, BLUE = "#012970", "#4154F1"
GREY, LINE, PALE = "#5B6475", "#E3E6EE", "#F6F7FC"
FALL = "#B45309"  # a darker orange, readable as small text
FONT = "font-family:Arial,Helvetica,sans-serif;"


# ---------- figures ----------

def week_change(prices, end):
    """Change in % over the five trading days up to end."""
    prices = prices.loc[:end]
    return (prices.iloc[-1] / prices.iloc[-1 - WEEK] - 1) * 100


def read_metric(name):
    """A table from reports/metrics. Codes are read as text to match the database."""
    return pd.read_csv(METRICS_DIR / f"{name}.csv", dtype={"amfi_code": str}, index_col="amfi_code")


def weekly_figures(end=None):
    """Everything the report needs for the week ending on a date."""
    funds, nav, index = load_data()
    nav = nav.loc[:end] if end else nav
    if len(nav) <= WEEK:
        raise ValueError(f"Not enough NAV history before {end:%d %b %Y}.")
    end, start = nav.index[-1], nav.index[-1 - WEEK]

    table = pd.DataFrame({
        "name": funds["scheme_name"].map(short_name),
        "category": funds["category"],
        "sub_category": funds["sub_category"],
        "nav": nav.iloc[-1],
        "week": week_change(nav, end),
    })

    # days in the week when a fund lost more than its own 95% VaR
    var = read_metric("var_cvar_report")["var_95_pct"]
    returns = daily_returns(nav).tail(WEEK) * 100
    bad = returns.lt(var.reindex(returns.columns), axis=1)
    bad_days = [(day, table.at[code, "name"], returns.at[day, code], var[code])
                for day in returns.index for code in returns.columns if bad.at[day, code]]

    score = read_metric("fund_scorecard")
    top = score.sort_values(["rank", "sharpe_ratio"], ascending=[True, False]).head(5)
    top = top[["rank", "score"]].join(table[["name", "week"]])

    return {
        "start": start,
        "end": end,
        "funds": table,
        "equity": table[table["category"] == "Equity"],
        "indices": week_change(index[list(INDICES)], end),
        "bad_days": sorted(bad_days, key=lambda row: row[2]),
        "top_scores": top,
        "live": live_navs(),
    }


def live_navs(path=LIVE_NAV_PATH):
    """Latest NAV and five-day change of the schemes downloaded from mfapi.in."""
    if not path.is_file():
        return None
    nav = pd.read_csv(path, parse_dates=["date"]).sort_values("date")
    rows = []
    for name, group in nav.groupby("scheme_name"):
        if len(group) > WEEK:
            last, before = group["nav"].iloc[-1], group["nav"].iloc[-1 - WEEK]
            rows.append((name, group["date"].iloc[-1], last, (last / before - 1) * 100))
    return pd.DataFrame(rows, columns=["name", "date", "nav", "week"])


# ---------- HTML ----------
# Mail apps ignore style sheets, so every tag carries its own style and the
# layout uses tables.

def pct(value):
    """A change in % with its sign."""
    return f"{value:+.2f}%"


def cell(text, align="left", colour="#1F2937", bold=False, extra=""):
    """One table cell with its style."""
    weight = "bold" if bold else "normal"
    return (f'<td style="{FONT}font-size:14px;color:{colour};font-weight:{weight};'
            f'text-align:{align};padding:7px 8px;border-bottom:1px solid {LINE};{extra}">{text}</td>')


def change_cell(value):
    """A cell for a % change, blue for a rise and orange for a fall."""
    return cell(pct(value), "right", FALL if value < 0 else BLUE, True)


def html_table(headers, rows):
    """headers is a list of (text, align). rows are ready-made cells."""
    head = "".join(
        f'<th style="{FONT}font-size:12px;color:{GREY};text-align:{align};font-weight:normal;'
        f'padding:6px 8px;border-bottom:2px solid {NAVY};">{text}</th>' for text, align in headers)
    body = "".join(f"<tr>{''.join(row)}</tr>" for row in rows)
    return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="border-collapse:collapse;"><tr>{head}</tr>{body}</table>')


def section(title, content, note=""):
    """A heading with its content and an optional note."""
    note = f'<p style="{FONT}font-size:13px;color:{GREY};margin:8px 0 0;line-height:19px;">{note}</p>' if note else ""
    return (f'<tr><td style="padding:22px 28px 0;"><h2 style="{FONT}font-size:17px;color:{NAVY};'
            f'margin:0 0 8px;">{title}</h2>{content}{note}</td></tr>')


def fund_rows(table):
    """Table rows for a list of funds."""
    return [[cell(escape(r["name"])), cell(escape(r["sub_category"]), colour=GREY), change_cell(r["week"])]
            for _, r in table.iterrows()]


def tiles(items):
    """The row of headline numbers."""
    width = 100 // len(items)
    boxes = "".join(
        f'<td width="{width}%" style="{FONT}background:{PALE};border:4px solid #FFFFFF;padding:12px 10px;'
        f'text-align:center;"><div style="font-size:12px;color:{GREY};">{label}</div>'
        f'<div style="font-size:20px;color:{NAVY};font-weight:bold;padding-top:4px;">{value}</div></td>'
        for label, value in items)
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>{boxes}</tr></table>'


def summary_line(fig):
    """One sentence on the week."""
    equity = fig["equity"]
    up = int((equity["week"] > 0).sum())
    best = equity.loc[equity["week"].idxmax()]
    worst = equity.loc[equity["week"].idxmin()]
    return (f"{up} of {len(equity)} equity funds rose this week. {escape(best['name'])} gained the most "
            f"({pct(best['week'])}) and {escape(worst['name'])} was last ({pct(worst['week'])}).")


def build_html(fig):
    """The whole email as one HTML page."""
    equity = fig["equity"].sort_values("week", ascending=False)
    fund_head = [("Fund", "left"), ("Category", "left"), ("Week", "right")]
    period = f"{fig['start']:%d %b %Y} to {fig['end']:%d %b %Y}"

    parts = [tiles([("Median equity fund", pct(equity["week"].median()))]
                   + [(label, pct(fig["indices"][code])) for code, label in INDICES.items()])]
    intro = (f'<tr><td style="padding:20px 24px 0;">{parts[0]}<p style="{FONT}font-size:15px;color:#1F2937;'
             f'line-height:22px;margin:16px 4px 0;">{summary_line(fig)}</p></td></tr>')

    body = [intro,
            section("Best 5 equity funds", html_table(fund_head, fund_rows(equity.head(5)))),
            section("Weakest 5 equity funds",
                    html_table(fund_head, fund_rows(equity.tail(5).iloc[::-1])))]

    groups = fig["funds"].groupby("sub_category")["week"].agg(["median", "size"])
    groups = groups.sort_values("median", ascending=False)
    body.append(section("By category", html_table(
        [("Category", "left"), ("Funds", "right"), ("Median week", "right")],
        [[cell(escape(name)), cell(f"{row['size']:.0f}", "right", GREY), change_cell(row["median"])]
         for name, row in groups.iterrows()])))

    if fig["bad_days"]:
        rows = [[cell(escape(name)), cell(f"{day:%d %b}", colour=GREY, extra="white-space:nowrap;"), change_cell(change),
                 cell(pct(limit), "right", GREY)] for day, name, change, limit in fig["bad_days"]]
        body.append(section("Unusually bad days", html_table(
            [("Fund", "left"), ("Day", "left"), ("Change", "right"), ("95% VaR", "right")], rows),
            "Days when a fund lost more than its 95% value at risk. About one day in twenty is normal."))

    body.append(section("Top 5 on the scorecard", html_table(
        [("Rank", "left"), ("Fund", "left"), ("Score", "right"), ("Week", "right")],
        [[cell(f"{r['rank']:.0f}"), cell(escape(r["name"])), cell(f"{r['score']:.1f}", "right"),
          change_cell(r["week"])] for _, r in fig["top_scores"].iterrows()]),
        "The score covers the full NAV history, so it doesn't change from week to week."))

    live = fig["live"]
    if live is not None and len(live):
        body.append(section(f"Live NAVs on {live['date'].max():%d %b %Y}", html_table(
            [("Scheme", "left"), ("NAV (Rs.)", "right"), ("5 days", "right")],
            [[cell(escape(r["name"])), cell(f"{r['nav']:,.2f}", "right"), change_cell(r["week"])]
             for _, r in live.iterrows()]),
            "Real NAVs from mfapi.in, under the names the API returns. They are separate from the "
            "project data above."))

    foot = (f'<tr><td style="{FONT}font-size:12px;color:{GREY};line-height:18px;padding:24px 28px 26px;">'
            "The NAV history and index values in this project are at least partly simulated, so apart from the live "
            "NAVs these figures don't describe the real funds. This is not investment advice.</td></tr>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekly fund report, {fig['end']:%d %b %Y}</title>
</head>
<body style="margin:0;padding:0;background:#ECEEF5;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ECEEF5;">
<tr><td align="center" style="padding:20px 8px;">
<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="width:100%;max-width:640px;background:#FFFFFF;">
<tr><td style="{FONT}background:{NAVY};color:#FFFFFF;padding:22px 28px;">
<div style="font-size:21px;font-weight:bold;">Weekly fund report</div>
<div style="font-size:14px;padding-top:5px;">{period}</div></td></tr>
{"".join(body)}
{foot}
</table>
</td></tr>
</table>
</body>
</html>
"""


# ---------- email ----------

def read_settings(path=ENV_PATH):
    """Email settings from .env. Values already set in the system win."""
    settings = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                settings[key.strip()] = value.strip().strip("\"'")
    settings.update({k: v for k, v in os.environ.items() if k.startswith("EMAIL_")})
    missing = [k for k in ("EMAIL_USER", "EMAIL_PASSWORD", "EMAIL_TO") if not settings.get(k)]
    if missing:
        raise ValueError(f"Email not sent. Missing in .env: {', '.join(missing)}")
    return settings


def send(html, fig, settings):
    """Send the report with the settings from .env."""
    message = EmailMessage()
    message["Subject"] = f"Weekly fund report, {fig['end']:%d %b %Y}"
    message["From"] = settings["EMAIL_USER"]
    message["To"] = settings["EMAIL_TO"]
    message.set_content(summary_line(fig) + "\n\nOpen this email in HTML view to see the tables.")
    message.add_alternative(html, subtype="html")
    host = settings.get("EMAIL_HOST", "smtp.gmail.com")
    port = int(settings.get("EMAIL_PORT", 587))
    with smtplib.SMTP(host, port, timeout=30) as server:
        server.starttls()
        server.login(settings["EMAIL_USER"], settings["EMAIL_PASSWORD"])
        server.send_message(message)


def main(argv=None):
    """Build the report, save it and send it if asked to."""
    parser = argparse.ArgumentParser(description="Weekly performance summary as an HTML email.")
    parser.add_argument("--date", help="week ending on this date, YYYY-MM-DD (default: latest)")
    parser.add_argument("--send", action="store_true", help="email the report as well as saving it")
    args = parser.parse_args(argv)
    try:
        fig = weekly_figures(pd.Timestamp(args.date) if args.date else None)
        html = build_html(fig)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUT_DIR / f"weekly_report_{fig['end']:%Y-%m-%d}.html"
        path.write_text(html, encoding="utf-8", newline="\n")
        print(f"Saved {path.relative_to(PROJECT_ROOT)}")
        if args.send:
            settings = read_settings()
            send(html, fig, settings)
            print(f"Sent to {settings['EMAIL_TO']}")
    except (OSError, ValueError, smtplib.SMTPException) as err:
        print(f"ERROR: {err}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
