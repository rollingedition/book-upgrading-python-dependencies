"""The visit planner: sites in, a quarter's visits out, one line each, then the quarter's report as SQL.

Each function does one job the engineers' app or the accountant depends on. Every library it uses is one of the
planner's pins (lib/envs.py PINS), so the same function run in two environments shows what a release changed.
"""
from __future__ import annotations

import csv
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import holidays
import phonenumbers
import sqlglot
from cachetools import LRUCache, cached
from dateutil import tz
from dateutil.parser import isoparse
from dateutil.rrule import WEEKLY, rrule

SITES = Path(__file__).resolve().parents[1] / "case" / "sites.csv"
QUARTER_END = datetime(2027, 3, 31, 23, 59)

# The quarter's report query, in DuckDB's dialect. quarter_sql translates it to T-SQL for the accountant.
QUARTER_QUERY = """
SELECT site, DATE_TRUNC('QUARTER', CAST(visit_day AS DATE)) AS quarter, COUNT(*) AS visits
FROM visits
GROUP BY site, DATE_TRUNC('QUARTER', CAST(visit_day AS DATE))
"""


def load_sites(path: Path) -> list[dict]:
    """One dict per row of sites.csv, keyed by its header."""
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_visit(text: str) -> datetime:
    """A typed ISO 8601 date and time, from the site file.

    The planner reads with isoparse, not dateutil's general parser (parser.parse), which guesses at what a
    string means. Typed dates are read here, and a release that reads a typed string differently changes the plan.
    """
    return isoparse(text)


@cached(cache=LRUCache(maxsize=64))
def public_holidays(country: str, subdiv: str, year: int) -> frozenset:
    """The public holidays of a region in one year. Cached: a quarter's visits ask for the same year many times."""
    return frozenset(holidays.country_holidays(country, subdiv=subdiv or None, years=year))


def read_company_days(path: Path | None) -> dict:
    """The company's own days, {(country, subdiv, day): True for a holiday, False for a working day}; {} for no file."""
    if path is None:
        return {}
    with open(path, newline="", encoding="utf-8") as handle:
        return {(row["country"], row["subdiv"], date.fromisoformat(row["day"])): {"yes": True, "no": False}[row["holiday"]]
                for row in csv.DictReader(handle)}


def is_day_off(day: date, country: str, subdiv: str, company_days: dict) -> bool:
    """The company's own answer for this day when its file has one, and the library's when it hasn't."""
    return company_days.get((country, subdiv, day), day in public_holidays(country, subdiv, day.year))


def off_holidays(day: date, country: str, subdiv: str, company_days: dict) -> date:
    """Move a visit forward, one day at a time, until it no longer falls on a public holiday."""
    while is_day_off(day, country, subdiv, company_days):
        day += timedelta(days=1)
    return day


def contact_e164(raw: str, region: str) -> str:
    """The site contact in E.164 (+ and digits only), or INVALID(raw) when the number doesn't pass validation.

    A flagged number is shown as it was typed, so dispatch can see what failed rather than a guess.
    """
    number = phonenumbers.parse(raw, region)
    if not phonenumbers.is_valid_number(number):
        return f"INVALID({raw})"
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)


def plan_site(row: dict, company_days: dict) -> list[str]:
    """One line for each visit of one site in the quarter.

    The first visit's typed time is every visit's time on the site's clock, and each one is converted to UTC for
    the engineers' app. A visit moved by a holiday is marked "moved".
    """
    first = read_visit(row["first_visit"])
    local_zone = tz.gettz(row["tz"])
    lines = []
    for when in rrule(WEEKLY, interval=int(row["weeks"]), dtstart=first, until=QUARTER_END):
        day = off_holidays(when.date(), row["country"], row["subdiv"], company_days)
        local = datetime.combine(day, first.time(), tzinfo=local_zone)
        utc = local.astimezone(timezone.utc)
        moved = "" if day == when.date() else " moved"
        lines.append(
            f"{row['site']:<11}{day.isoformat()} {local:%H:%M} {row['tz']:<17}"
            f"utc {utc:%Y-%m-%d %H:%M}  {contact_e164(row['contact'], row['region'])}{moved}"
        )
    return lines


def quarter_sql() -> str:
    """The quarter's query, translated from DuckDB to T-SQL by sqlglot."""
    return sqlglot.transpile(QUARTER_QUERY, read="duckdb", write="tsql")[0]


def plan(path: Path, company_days: Path | None = None) -> list[str]:
    """Every visit line for every site in the file, then the quarter's SQL: the planner's whole output."""
    lines, days = [], read_company_days(company_days)
    for row in load_sites(path):
        lines.extend(plan_site(row, days))
    lines.append(quarter_sql())
    return lines


def main(argv: list[str] | None = None) -> int:
    """Print the plan. Optional arguments: another sites file, then the company's own days."""
    args = sys.argv[1:] if argv is None else argv
    for line in plan(Path(args[0]) if args else SITES, Path(args[1]) if args[1:] else None):
        print(line)
    return 0
