"""Unit tests for the EVM calculator.

Expected values are hand-verified on a simple round-number case:

    PV = 100, EV = 80, AC = 90, BAC = 200

    SV  = EV - PV                     = 80 - 100          = -20
    CV  = EV - AC                     = 80 - 90           = -10
    SPI = EV / PV                     = 80 / 100          = 0.8
    CPI = EV / AC                     = 80 / 90           = 0.8889
    % complete = EV / BAC             = 40%
    % spent    = AC / BAC             = 45%
    EAC atypical = AC + (BAC - EV)    = 90 + 120          = 210
    EAC typical  = BAC / CPI          = 200 / (80/90)     = 225
    EAC combined = AC + (BAC - EV) / (CPI * SPI)
                 = 90 + 120 / (0.8889 * 0.8)
                 = 90 + 168.75                            = 258.75
    ETC typical  = EAC - AC           = 225 - 90          = 135
    VAC typical  = BAC - EAC          = 200 - 225         = -25
    TCPI (BAC)   = (BAC - EV)/(BAC - AC) = 120 / 110      = 1.0909
    TCPI (EAC)   = (BAC - EV)/(EAC - AC) = 120 / 135      = 0.8889
"""

import os
import sys
import unittest

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evm import compute_evm  # noqa: E402


class TestRoundNumberCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = compute_evm(pv=100, ev=80, ac=90, bac=200)

    def test_variances(self):
        self.assertEqual(self.r["sv"], -20)
        self.assertEqual(self.r["cv"], -10)

    def test_indices(self):
        self.assertAlmostEqual(self.r["spi"], 0.8)
        self.assertAlmostEqual(self.r["cpi"], 80 / 90)

    def test_progress(self):
        self.assertAlmostEqual(self.r["percent_complete"], 40.0)
        self.assertAlmostEqual(self.r["percent_spent"], 45.0)

    def test_eac_variants(self):
        self.assertAlmostEqual(self.r["eac_atypical"], 210.0)
        self.assertAlmostEqual(self.r["eac_typical"], 225.0)
        self.assertAlmostEqual(self.r["eac_combined"], 258.75)

    def test_etc_and_vac(self):
        self.assertAlmostEqual(self.r["etc_atypical"], 120.0)
        self.assertAlmostEqual(self.r["vac_atypical"], -10.0)
        self.assertAlmostEqual(self.r["etc_typical"], 135.0)
        self.assertAlmostEqual(self.r["vac_typical"], -25.0)
        self.assertAlmostEqual(self.r["etc_combined"], 168.75)
        self.assertAlmostEqual(self.r["vac_combined"], -58.75)

    def test_tcpi(self):
        self.assertAlmostEqual(self.r["tcpi_bac"], 120 / 110)
        self.assertAlmostEqual(self.r["tcpi_eac"], 120 / 135)


class TestEdgeCases(unittest.TestCase):
    def test_zero_planned_value_spi_undefined(self):
        # Day one of a project: nothing scheduled yet, so SPI has no
        # meaning -- it must come back as None, not crash.
        r = compute_evm(pv=0, ev=0, ac=0, bac=200)
        self.assertIsNone(r["spi"])
        self.assertEqual(r["sv"], 0)
        self.assertAlmostEqual(r["percent_complete"], 0.0)

    def test_zero_actual_cost_cpi_undefined(self):
        # Work earned but no cost booked yet: CPI and the CPI-based
        # forecasts are undefined, the atypical EAC still works.
        r = compute_evm(pv=100, ev=50, ac=0, bac=200)
        self.assertIsNone(r["cpi"])
        self.assertIsNone(r["eac_typical"])
        self.assertIsNone(r["eac_combined"])
        self.assertAlmostEqual(r["eac_atypical"], 150.0)

    def test_perfectly_on_plan(self):
        r = compute_evm(pv=100, ev=100, ac=100, bac=200)
        self.assertAlmostEqual(r["spi"], 1.0)
        self.assertAlmostEqual(r["cpi"], 1.0)
        self.assertAlmostEqual(r["eac_typical"], 200.0)
        self.assertAlmostEqual(r["vac_typical"], 0.0)
        self.assertAlmostEqual(r["tcpi_bac"], 1.0)

    def test_negative_input_rejected(self):
        with self.assertRaises(ValueError):
            compute_evm(pv=-1, ev=0, ac=0, bac=200)

    def test_zero_bac_rejected(self):
        with self.assertRaises(ValueError):
            compute_evm(pv=0, ev=0, ac=0, bac=0)


if __name__ == "__main__":
    unittest.main()
