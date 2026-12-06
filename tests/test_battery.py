"""Regression tests for the educational simulation model.

Run with python -m unittest discover -s tests.
Extract model functions to avoid executing the Streamlit UI at import.
"""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np


class BatteryRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (Path(__file__).resolve().parents[1] / "stram1.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        names = {"get_ocv", "get_cell_properties", "stop_cell", "run_simulation_step"}
        model = ast.Module(body=[node for node in tree.body
                                 if isinstance(node, ast.FunctionDef) and node.name in names],
                           type_ignores=[])
        cls.ns = {"np": np, "MIN_SOC": 0.1, "MAX_SOC": 99.9,
                  "st": SimpleNamespace(session_state=SimpleNamespace(
                      simulation_mode="Discharge", simulation_running=True))}
        exec(compile(model, "battery_model", "exec"), cls.ns)

    def cell(self, soc=50, capacity=20):
        return {"soc": soc, "type": "LFP", "effective_capacity_ah": capacity,
                "capacity_ah": 20, "internal_resistance": 0.002,
                "temperature": 25.0, "soh": 100.0 if capacity else 0.0,
                "min_voltage": 2.5, "max_voltage": 3.65, "voltage": 3.25,
                "status": "Idle", "current": 0.0}

    def step(self, cell, mode, current=20, seconds=1):
        return self.ns["run_simulation_step"](cell, mode, current, seconds)

    def test_zero_capacity_stops_without_division(self):
        cell = self.step(self.cell(capacity=0), "Discharge")
        self.assertEqual(cell["current"], 0)
        self.assertEqual(cell["status"], "Idle")

    def test_discharge_cutoff_and_repeat(self):
        cell = self.step(self.cell(soc=0.11), "Discharge", seconds=10)
        self.assertAlmostEqual(cell["soc"], 0.1)
        self.assertEqual(cell["status"], "Idle")
        before = cell.copy()
        self.step(cell, "Discharge")
        self.assertEqual(cell, before)

    def test_charge_cutoff_and_repeat(self):
        cell = self.step(self.cell(soc=99.89), "Charge", seconds=10)
        self.assertAlmostEqual(cell["soc"], 99.9)
        self.assertEqual(cell["current"], 0)
        before = cell.copy()
        self.step(cell, "Charge")
        self.assertEqual(cell, before)

    def test_normal_step_preserves_direction(self):
        discharge = self.step(self.cell(), "Discharge")
        charge = self.step(self.cell(), "Charge")
        self.assertLess(discharge["soc"], 50)
        self.assertGreater(charge["soc"], 50)
        self.assertGreater(discharge["current"], 0)
        self.assertLess(charge["current"], 0)

    def test_invalid_step_is_idle(self):
        cell = self.cell()
        self.step(cell, "Discharge", seconds=0)
        self.assertEqual(cell["soc"], 50)
        self.assertEqual(cell["status"], "Idle")


if __name__ == "__main__":
    unittest.main()
