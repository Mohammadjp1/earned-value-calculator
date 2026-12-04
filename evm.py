"""Earned Value Management (EVM) calculations.

EVM is the project-management method (a core PMP topic) for measuring
whether a project is truly on schedule and on budget, by comparing the
value of work actually accomplished against what was planned and what
was spent.

Core inputs
-----------
PV  (Planned Value)   -- budgeted cost of the work scheduled to date
EV  (Earned Value)    -- budgeted cost of the work actually performed
AC  (Actual Cost)     -- actual cost incurred for the work performed
BAC (Budget at Completion) -- the total approved budget for the project

All money values must use the same currency. Ratios (SPI, CPI, TCPI)
are unit-free. Where a ratio's denominator is zero the ratio is
undefined and ``None`` is returned instead of raising, so status
reports can print "n/a" rather than crash on day one of a project.
"""

from __future__ import annotations


def _validate(pv: float, ev: float, ac: float, bac: float) -> None:
    """Reject inputs that cannot describe a real project status."""
    for name, value in (("PV", pv), ("EV", ev), ("AC", ac), ("BAC", bac)):
        if value is None:
            raise ValueError(f"{name} must not be None")
        if value < 0:
            raise ValueError(f"{name} must not be negative (got {value})")
    if bac <= 0:
        raise ValueError("BAC must be greater than zero")


def _ratio(numerator: float, denominator: float):
    """Return numerator / denominator, or None if the denominator is 0."""
    if denominator == 0:
        return None
    return numerator / denominator


def compute_evm(pv: float, ev: float, ac: float, bac: float) -> dict:
    """Compute the full set of EVM metrics for a project status point.

    Returns a dict with the inputs echoed back plus:

    Variances and indices
        sv, cv, spi, cpi
    Progress
        percent_complete, percent_spent
    Forecasts (three EAC variants, with matching ETC and VAC each)
        eac_atypical / etc_atypical / vac_atypical
            Variance so far is a one-off; remaining work proceeds at the
            planned rate.        EAC = AC + (BAC - EV)
        eac_typical / etc_typical / vac_typical
            Current cost efficiency continues to the end.
                                 EAC = BAC / CPI
        eac_combined / etc_combined / vac_combined
            Both cost and schedule efficiency affect the remaining work.
                                 EAC = AC + (BAC - EV) / (CPI * SPI)
    To-Complete Performance Index
        tcpi_bac -- efficiency needed on remaining work to finish on BAC
        tcpi_eac -- efficiency needed to finish on the typical EAC
    """
    _validate(pv, ev, ac, bac)

    # --- Variances -----------------------------------------------------
    sv = ev - pv            # Schedule Variance  (>0 ahead, <0 behind)
    cv = ev - ac            # Cost Variance      (>0 under, <0 over budget)

    # --- Performance indices ------------------------------------------
    spi = _ratio(ev, pv)    # Schedule Performance Index
    cpi = _ratio(ev, ac)    # Cost Performance Index

    # --- Progress ------------------------------------------------------
    percent_complete = ev / bac * 100.0
    percent_spent = ac / bac * 100.0

    remaining_work = bac - ev

    # --- Forecasts -----------------------------------------------------
    # Variant 1: atypical variance -- future work at planned rate.
    eac_atypical = ac + remaining_work

    # Variant 2: typical variance -- current CPI continues.
    eac_typical = _ratio(bac, cpi) if cpi else None

    # Variant 3: CPI x SPI -- cost and schedule efficiency combined.
    if cpi and spi:
        eac_combined = ac + remaining_work / (cpi * spi)
    else:
        eac_combined = None

    def _etc(eac):
        return None if eac is None else eac - ac

    def _vac(eac):
        return None if eac is None else bac - eac

    # --- TCPI -----------------------------------------------------------
    # Efficiency required on the remaining work to hit a target budget.
    tcpi_bac = _ratio(remaining_work, bac - ac)
    tcpi_eac = (
        _ratio(remaining_work, eac_typical - ac)
        if eac_typical is not None
        else None
    )

    return {
        "pv": pv,
        "ev": ev,
        "ac": ac,
        "bac": bac,
        "sv": sv,
        "cv": cv,
        "spi": spi,
        "cpi": cpi,
        "percent_complete": percent_complete,
        "percent_spent": percent_spent,
        "eac_atypical": eac_atypical,
        "etc_atypical": _etc(eac_atypical),
        "vac_atypical": _vac(eac_atypical),
        "eac_typical": eac_typical,
        "etc_typical": _etc(eac_typical),
        "vac_typical": _vac(eac_typical),
        "eac_combined": eac_combined,
        "etc_combined": _etc(eac_combined),
        "vac_combined": _vac(eac_combined),
        "tcpi_bac": tcpi_bac,
        "tcpi_eac": tcpi_eac,
    }


def health_summary(r: dict) -> list:
    """Plain-English interpretation of a compute_evm() result.

    Returns a list of short sentences a stakeholder can read without
    knowing EVM: schedule position, cost position, and the forecast
    final cost based on the typical (CPI) EAC.
    """
    lines = []

    # Schedule position
    if r["spi"] is None:
        lines.append("Schedule: no planned value recorded yet, so the "
                     "schedule position cannot be assessed.")
    elif r["spi"] > 1.0:
        lines.append(f"Schedule: AHEAD of schedule (SPI {r['spi']:.2f} > 1) "
                     f"— more work accomplished than planned.")
    elif r["spi"] < 1.0:
        lines.append(f"Schedule: BEHIND schedule (SPI {r['spi']:.2f} < 1) "
                     f"— less work accomplished than planned.")
    else:
        lines.append("Schedule: exactly ON schedule (SPI 1.00).")

    # Cost position
    if r["cpi"] is None:
        lines.append("Cost: no actual cost recorded yet, so the cost "
                     "position cannot be assessed.")
    elif r["cpi"] > 1.0:
        lines.append(f"Cost: UNDER budget (CPI {r['cpi']:.2f} > 1) "
                     f"— work is costing less than planned.")
    elif r["cpi"] < 1.0:
        lines.append(f"Cost: OVER budget (CPI {r['cpi']:.2f} < 1) "
                     f"— work is costing more than planned.")
    else:
        lines.append("Cost: exactly ON budget (CPI 1.00).")

    # Forecast
    if r["eac_typical"] is not None:
        if r["vac_typical"] < 0:
            lines.append(
                f"Forecast: if current cost efficiency continues, the "
                f"project will finish at EAC {r['eac_typical']:,.0f} "
                f"versus a budget of {r['bac']:,.0f} "
                f"(overrun of {abs(r['vac_typical']):,.0f}).")
        elif r["vac_typical"] > 0:
            lines.append(
                f"Forecast: if current cost efficiency continues, the "
                f"project will finish at EAC {r['eac_typical']:,.0f} "
                f"versus a budget of {r['bac']:,.0f} "
                f"(saving of {r['vac_typical']:,.0f}).")
        else:
            lines.append("Forecast: on current efficiency the project "
                         "finishes exactly on budget.")

    # Recovery difficulty
    if r["tcpi_bac"] is not None:
        if r["tcpi_bac"] > 1.10:
            lines.append(
                f"Recovery: finishing on the original budget now needs a "
                f"TCPI of {r['tcpi_bac']:.2f} — a major efficiency jump; "
                f"in practice this usually means re-planning or added "
                f"budget.")
        elif r["tcpi_bac"] > 1.0:
            lines.append(
                f"Recovery: finishing on the original budget needs a TCPI "
                f"of {r['tcpi_bac']:.2f} — tighter efficiency than planned, "
                f"but achievable with focused cost control.")
        else:
            lines.append(
                f"Recovery: a TCPI of {r['tcpi_bac']:.2f} is enough to "
                f"finish on the original budget — no heroic measures "
                f"required.")

    return lines
