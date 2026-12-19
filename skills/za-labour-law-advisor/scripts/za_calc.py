#!/usr/bin/env python3
"""Deterministic calculators for the za-labour-law-advisor skill.

Use these instead of doing date or money arithmetic in your head, and show the
command and its output in the working. They carry NO current monetary figure:
every threshold, maximum and minimum is an input, fetched per SKILL.md
Section 1.E (or taken from a current Verified row with Figure Status Verified).

  python3 za_calc.py deadline --event 2026-06-03 --days 90 --rule statute
  python3 za_calc.py deadline --event 2026-12-11 --days 5 --rule ccma
  python3 za_calc.py deadline --event 2025-08-14 --months 12
  python3 za_calc.py ttd --earnings 9800 --days-off 24 --days-in-month 30 --max <fetched> --min <fetched>
  python3 za_calc.py overpayment --gross-paid 18000 --gross-due 12000 --net-paid 14200 --net-due 9900 --remuneration 12000

Sources, read on SAFLII on 19 December 2026:
* Interpretation Act 33 of 1957, s 4: a number of days is reckoned excluding
  the first day and including the last, unless the last day falls on a Sunday
  or a public holiday, when every such day is excluded too. Saturdays are not
  excluded. s 4 speaks of days only; months and years are counted to the
  corresponding date.
* Public Holidays Act 36 of 1994 (updated to 4 October 1995), s 2(1) and
  Schedule 1: the twelve fixed and Easter-based days, and the following Monday
  when one falls on a Sunday. Days declared under s 2A must be passed in with
  --holiday; the script cannot know them.
* CCMA Rules 2026 (GN 4208, GG 55620), Rule 3: calendar days; a last day on a
  Saturday, Sunday or public holiday moves to the next working day. Rule 3 does
  not govern periods set by a statute.
* COIDA Schedule 4, Item 1 (amended Schedule 4, GG 55497 of 2 October 2026,
  p 5): "75% x monthly earnings at the time of the accident x number of days
  off/total days in month", with a monthly maximum and minimum.
* NMWA s 5(4): a deduction under BCEA s 34(1)(a) may not exceed one quarter of
  the worker's remuneration.
"""
import argparse
import calendar
import datetime as dt
import json
import sys
from decimal import ROUND_HALF_UP, Decimal

D = dt.date


def easter_sunday(year: int) -> D:
    """Gregorian Easter Sunday (anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return D(year, month, day)


def public_holidays(year: int, extra=()) -> dict:
    """Public Holidays Act Schedule 1 plus the s 2(1) Sunday rule, plus any
    s 2A declared days passed in. Returns {date: name}."""
    es = easter_sunday(year)
    fixed = {
        D(year, 1, 1): "New Year's Day", D(year, 3, 21): "Human Rights Day",
        es - dt.timedelta(days=2): "Good Friday", es + dt.timedelta(days=1): "Family Day",
        D(year, 4, 27): "Freedom Day", D(year, 5, 1): "Workers' Day",
        D(year, 6, 16): "Youth Day", D(year, 8, 9): "National Women's Day",
        D(year, 9, 24): "Heritage Day", D(year, 12, 16): "Day of Reconciliation",
        D(year, 12, 25): "Christmas Day", D(year, 12, 26): "Day of Goodwill",
    }
    out = dict(fixed)
    for day, name in fixed.items():
        if day.weekday() == 6:  # Sunday -> following Monday, s 2(1)
            nxt = day + dt.timedelta(days=1)
            while nxt in out:  # 25 Dec on Sunday: 26 Dec is already a holiday
                nxt += dt.timedelta(days=1)
            out[nxt] = f"{name} (observed, s 2(1))"
    for day in extra:
        if day.year == year:
            out[day] = "Declared public holiday (s 2A, user-supplied)"
    return out


def is_holiday(day: D, extra=()) -> str | None:
    return public_holidays(day.year, extra).get(day)


def add_months(day: D, months: int) -> D:
    y, m = divmod(day.month - 1 + months, 12)
    y += day.year
    m += 1
    return D(y, m, min(day.day, calendar.monthrange(y, m)[1]))


def deadline(event: D, days: int | None = None, months: int | None = None,
             rule: str = "statute", extra=()) -> dict:
    steps = []
    if days is not None:
        raw = event + dt.timedelta(days=days)
        steps.append(f"{event.isoformat()} is day 0 (first day excluded); day {days} is {raw.isoformat()} ({raw.strftime('%A')}).")
    else:
        raw = add_months(event, months)
        steps.append(f"{months} month(s) from {event.isoformat()} is the corresponding date {raw.isoformat()} ({raw.strftime('%A')}).")
    last = raw
    warnings = []
    if days is None:
        h = is_holiday(last, extra)
        if last.weekday() == 6 or h:
            warnings.append("Interpretation Act s 4 governs days only; this month period ends on a "
                            f"{'Sunday' if last.weekday() == 6 else h}. File by the previous working day.")
    elif rule == "statute":
        while last.weekday() == 6 or is_holiday(last, extra):
            why = "Sunday" if last.weekday() == 6 else is_holiday(last, extra)
            steps.append(f"{last.isoformat()} is a {why}: excluded under Interpretation Act s 4.")
            last += dt.timedelta(days=1)
    elif rule == "ccma":
        while last.weekday() >= 5 or is_holiday(last, extra):
            why = ("Saturday", "Sunday")[last.weekday() - 5] if last.weekday() >= 5 else is_holiday(last, extra)
            steps.append(f"{last.isoformat()} is a {why}: moves to the next working day under CCMA Rule 3(2).")
            last += dt.timedelta(days=1)
    else:
        raise ValueError("rule must be statute or ccma")
    warnings.append("Days declared public holidays under Public Holidays Act s 2A are counted only if passed with --holiday.")
    return {"event": event.isoformat(), "rule": rule if days is not None else "months",
            "last_day": last.isoformat(), "weekday": last.strftime("%A"),
            "working": steps, "warnings": warnings}


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def ttd(earnings, days_off, days_in_month, maximum, minimum) -> dict:
    e, mx, mn = Decimal(str(earnings)), Decimal(str(maximum)), Decimal(str(minimum))
    if not 0 < days_in_month <= 31 or not 0 <= days_off <= days_in_month:
        raise ValueError("days_off must be 0..days_in_month and days_in_month 1..31")
    if mn > mx:
        raise ValueError("minimum exceeds maximum")
    monthly = e * Decimal("0.75")
    applied = min(max(monthly, mn), mx)
    note = []
    if monthly > mx:
        note.append("75% of earnings exceeds the monthly maximum: capped.")
    if monthly < mn:
        note.append("75% of earnings is below the monthly minimum: raised to the minimum.")
    if e < mn:
        note.append("Earnings are below the minimum itself. GG 55497's table states no proviso for this; check s 47 and the operative Schedule before relying on the minimum.")
    amount = applied * Decimal(days_off) / Decimal(days_in_month)
    note.append("Assumption: the monthly maximum and minimum apply to the full-month figure before it is pro-rated by days off. Say so in the document.")
    return {"seventy_five_percent": str(money(monthly)), "monthly_after_limits": str(money(applied)),
            "days_fraction": f"{days_off}/{days_in_month}", "ttd_for_period": str(money(amount)),
            "working": f"0.75 x {money(e)} = {money(monthly)}; limited to [{money(mn)}, {money(mx)}] = {money(applied)}; x {days_off}/{days_in_month} = {money(amount)}",
            "notes": note}


def overpayment(gross_paid, gross_due, net_paid, net_due, remuneration=None) -> dict:
    gp, gd, np_, nd = (Decimal(str(v)) for v in (gross_paid, gross_due, net_paid, net_due))
    gross_excess, net_excess = gp - gd, np_ - nd
    out = {"gross_overpayment": str(money(gross_excess)), "net_received_in_excess": str(money(net_excess)),
           "withheld_from_excess": str(money(gross_excess - net_excess)),
           "notes": ["The employee received only the net excess. The part withheld from the excess "
                     "(PAYE, UIF, fund contributions) went to SARS, the UIF or the fund; the employer "
                     "corrects those through its own returns, not by recovering them from the employee.",
                     "Any recovery needs BCEA s 34(1) written consent to a specified debt (or a law, "
                     "collective agreement, court order or award), and s 34(5)(a) allows repayment only "
                     "of an overpayment from an error in calculating remuneration."]}
    if net_excess < 0 or gross_excess < 0:
        out["notes"].insert(0, "A figure is negative: the documents do not show an overpayment. Reconcile before going further.")
    if remuneration is not None:
        cap = Decimal(str(remuneration)) / 4
        out["nmwa_s5_4_cap_per_period"] = str(money(cap))
        out["notes"].append(f"NMWA s 5(4): a s 34(1)(a) deduction may not exceed one quarter of remuneration ({money(cap)} on {money(Decimal(str(remuneration)))}); the minimum wage still applies.")
    return out


def _date(s: str) -> D:
    return D.fromisoformat(s)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("deadline", help="last day of a period")
    d.add_argument("--event", type=_date, required=True, help="triggering date, YYYY-MM-DD")
    g = d.add_mutually_exclusive_group(required=True)
    g.add_argument("--days", type=int)
    g.add_argument("--months", type=int)
    g.add_argument("--years", type=int)
    d.add_argument("--rule", choices=["statute", "ccma"], default="statute")
    d.add_argument("--holiday", type=_date, action="append", default=[], help="s 2A declared public holiday")
    h = sub.add_parser("holidays", help="list public holidays for a year")
    h.add_argument("year", type=int)
    h.add_argument("--holiday", type=_date, action="append", default=[])
    t = sub.add_parser("ttd", help="COIDA Schedule 4 Item 1 TTD for a period")
    t.add_argument("--earnings", required=True)
    t.add_argument("--days-off", type=int, required=True)
    t.add_argument("--days-in-month", type=int, required=True)
    t.add_argument("--max", required=True, help="Item 1 monthly maximum, fetched")
    t.add_argument("--min", required=True, help="Item 1 monthly minimum, fetched")
    o = sub.add_parser("overpayment", help="gross v net reconciliation of an alleged overpayment")
    for a in ("--gross-paid", "--gross-due", "--net-paid", "--net-due"):
        o.add_argument(a, required=True)
    o.add_argument("--remuneration")
    a = p.parse_args(argv)
    if a.cmd == "deadline":
        months = a.months if a.months is not None else (a.years * 12 if a.years is not None else None)
        r = deadline(a.event, a.days, months, a.rule, a.holiday)
    elif a.cmd == "holidays":
        r = {k.isoformat(): v for k, v in sorted(public_holidays(a.year, a.holiday).items())}
    elif a.cmd == "ttd":
        r = ttd(a.earnings, a.days_off, a.days_in_month, a.max, a.min)
    else:
        r = overpayment(a.gross_paid, a.gross_due, a.net_paid, a.net_due, a.remuneration)
    json.dump(r, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
