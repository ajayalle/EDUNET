# Battery simulator walkthrough

This is a reproducible local demonstration of an educational simulation, not physical battery test data.

1. Install dependencies: `python -m pip install -r requirements.txt`.
2. Launch: `python -m streamlit run stram1.py`.
3. Add one LFP cell and one NMC cell, then configure the test bench.
4. Select Discharge and a C-rate of 1.0, then Start. Observe the simulated elapsed time and cell SoC, voltage, temperature and SoH charts.
5. Stop the simulation and open Cell Details to inspect the configured cells. Switch between Dark and Light themes.
6. Try Charge and Cycle mode; use Stop before changing the configuration.

Initial state of charge is randomized; values therefore vary between sessions. This guide is based on the application controls, not captured screenshots. The model tests can be run with `python -m unittest discover -s tests -v`.

## Evidence to capture locally

- Configured bench with two chemistry types and dashboard charts.
- Individual cell detail view.
- Completed model test output.

Do not use these approximations to make real battery charging or safety decisions.
