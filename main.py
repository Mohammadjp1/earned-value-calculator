#!/usr/bin/env python3
"""Earned Value Management (EVM) calculator -- command-line report.

Usage:
    python3 main.py                     # worked example (ground-station
                                        # upgrade, from examples/)
    python3 main.py --file other.json   # any JSON file with pv/ev/ac/bac
    python3 main.py --pv 30000000 --ev 27000000 --ac 31500000 --bac 60000000

Values given on the command line override values from the JSON file.
"""

import argparse
import json
import os
import sys

from evm import compute_evm, health_summary

DEFAULT_EXAMPLE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "examples",
    "ground_station_project.json",
)


def fmt_money(value, currency=""):
    if value is None:
        return "n/a"
    prefix = f"{currency} " if currency else ""
    return f"{prefix}{value:,.0f}"


def fmt_index(value):
    return "n/a" if value is None else f"{value:.3f}"


def fmt_signed_money(value, currency=""):
    if value is None:
        return "n/a"
    sign = "+" if value > 0 else ""
    prefix = f"{currency} " if currency else ""
    return f"{sign}{prefix}{value:,.0f}"


def print_report(data, r):
    currency = data.get("currency", "")
    title = data.get("project", "Project status")
    print("=" * 72)
    print("EARNED VALUE MANAGEMENT REPORT")
    print("=" * 72)
    print(f"Project : {title}")
    if data.get("status_date"):
        print(f"Status  : {data['status_date']}")
    if data.get("notes"):
        print(f"Notes   : {data['notes']}")
    print("-" * 72)
    print("INPUTS")
    print(f"  BAC  Budget at Completion : {fmt_money(r['bac'], currency)}")
    print(f"  PV   Planned Value        : {fmt_money(r['pv'], currency)}")
    print(f"  EV   Earned Value         : {fmt_money(r['ev'], currency)}")
    print(f"  AC   Actual Cost          : {fmt_money(r['ac'], currency)}")
    print("-" * 72)
    print("VARIANCES & INDICES")
    print(f"  SV   Schedule Variance (EV - PV) : "
          f"{fmt_signed_money(r['sv'], currency)}")
    print(f"  CV   Cost Variance     (EV - AC) : "
          f"{fmt_signed_money(r['cv'], currency)}")
    print(f"  SPI  Schedule Perf. Index        : {fmt_index(r['spi'])}")
    print(f"  CPI  Cost Perf. Index            : {fmt_index(r['cpi'])}")
    print(f"  Percent complete (EV / BAC)      : "
          f"{r['percent_complete']:.1f}%")
    print(f"  Percent spent    (AC / BAC)      : "
          f"{r['percent_spent']:.1f}%")
    print("-" * 72)
    print("FORECASTS (Estimate at Completion)")
    print(f"  EAC  atypical  AC + (BAC - EV)          : "
          f"{fmt_money(r['eac_atypical'], currency)}"
          f"   (ETC {fmt_money(r['etc_atypical'], currency)},"
          f" VAC {fmt_signed_money(r['vac_atypical'], currency)})")
    print(f"  EAC  typical   BAC / CPI                : "
          f"{fmt_money(r['eac_typical'], currency)}"
          f"   (ETC {fmt_money(r['etc_typical'], currency)},"
          f" VAC {fmt_signed_money(r['vac_typical'], currency)})")
    print(f"  EAC  CPI x SPI combined                 : "
          f"{fmt_money(r['eac_combined'], currency)}"
          f"   (ETC {fmt_money(r['etc_combined'], currency)},"
          f" VAC {fmt_signed_money(r['vac_combined'], currency)})")
    print("-" * 72)
    print("TO-COMPLETE PERFORMANCE INDEX (efficiency needed from now on)")
    print(f"  TCPI against BAC : {fmt_index(r['tcpi_bac'])}")
    print(f"  TCPI against EAC : {fmt_index(r['tcpi_eac'])}")
    print("-" * 72)
    print("HEALTH INTERPRETATION")
    for line in health_summary(r):
        print(f"  * {line}")
    print("=" * 72)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Earned Value Management (EVM) calculator")
    parser.add_argument("--file", default=DEFAULT_EXAMPLE,
                        help="JSON file with project/pv/ev/ac/bac "
                             "(default: the ground-station worked example)")
    parser.add_argument("--pv", type=float, help="Planned Value")
    parser.add_argument("--ev", type=float, help="Earned Value")
    parser.add_argument("--ac", type=float, help="Actual Cost")
    parser.add_argument("--bac", type=float, help="Budget at Completion")
    args = parser.parse_args(argv)

    data = {}
    if args.file:
        if os.path.exists(args.file):
            with open(args.file, encoding="utf-8") as fh:
                data = json.load(fh)
        elif any(v is None for v in (args.pv, args.ev, args.ac, args.bac)):
            print(f"error: data file not found: {args.file}",
                  file=sys.stderr)
            return 1

    # Command-line values override the file.
    for key in ("pv", "ev", "ac", "bac"):
        value = getattr(args, key)
        if value is not None:
            data[key] = value

    missing = [k for k in ("pv", "ev", "ac", "bac") if k not in data]
    if missing:
        print(f"error: missing required value(s): {', '.join(missing)}",
              file=sys.stderr)
        return 1

    try:
        r = compute_evm(float(data["pv"]), float(data["ev"]),
                        float(data["ac"]), float(data["bac"]))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print_report(data, r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
