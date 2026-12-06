"""Regression tests for the educational battery model (no Streamlit runtime required)."""
import unittest
from unittest.mock import patch

from battery_model import initialize_cells, run_simulation_step


class BatteryRegressionTests(unittest.TestCase):
    def cell(self, soc=50, capacity=20):
        return {"soc": soc, "type": "LFP", "effective_capacity_ah": capacity,
                "capacity_ah": 20, "internal_resistance": 0.002,
                "temperature": 25.0, "soh": 100.0 if capacity else 0.0,
                "min_voltage": 2.5, "max_voltage": 3.65, "voltage": 3.25,
                "status": "Idle", "current": 0.0}

    def step(self, cell, mode, current=20, seconds=1):
        return run_simulation_step(cell, mode, current, seconds,
                                   simulation_mode=mode, simulation_running=True)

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

    def test_initialization_uses_callback_and_chemistry(self):
        events = []
        with patch("battery_model.random.uniform", return_value=97.0):
            cells = initialize_cells(["LFP", "NMC"], events.append)
        self.assertEqual([cell["type"] for cell in cells], ["LFP", "NMC"])
        self.assertEqual([cell["soc"] for cell in cells], [97.0, 97.0])
        self.assertEqual([cell["capacity_ah"] for cell in cells], [20, 25])
        self.assertEqual(len(events), 2)

    def test_cycle_status_and_stopped_state(self):
        cell = run_simulation_step(self.cell(), "Discharge", 20, 1,
                                   simulation_mode="Cycle", simulation_running=True)
        self.assertEqual(cell["status"], "Cycling")
        cell = run_simulation_step(cell, "Charge", 20, 1,
                                   simulation_mode="Cycle", simulation_running=False)
        self.assertEqual(cell["status"], "Idle")
        self.assertEqual(cell["current"], 0.0)


if __name__ == "__main__":
    unittest.main()
