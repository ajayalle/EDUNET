# Battery Test Bench Simulator

[![Quality CI](https://github.com/ajayalle/battery-test-bench-simulator/actions/workflows/regression.yml/badge.svg?branch=main)](https://github.com/ajayalle/battery-test-bench-simulator/actions/workflows/regression.yml)

A Streamlit-based educational dashboard for exploring simulated battery-cell and pack behavior. The project models charging, discharging and cycling through an interactive virtual test bench.

[Local project walkthrough](docs/DEMO.md) · [Quality workflow](https://github.com/ajayalle/battery-test-bench-simulator/actions/workflows/regression.yml)

## Features

- Configure cells using LFP, NMC, NCA and LTO chemistry options.
- Select charge, discharge or cycle mode and adjust current (C-rate).
- View pack performance charts, individual cell status and event logs.
- Switch between light and dark themes.

## Technology stack

Python, Streamlit, Pandas, NumPy and Plotly.

## Run locally

```bash
git clone https://github.com/ajayalle/battery-test-bench-simulator.git
cd battery-test-bench-simulator
python -m venv .venv
```

Activate the environment (`.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on macOS/Linux), then run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run stram1.py
```

## Workflow

```mermaid
flowchart LR
    A[Cell configuration] --> B[Simulation controls]
    B --> C[Battery simulation]
    C --> D[Session state]
    D --> E[Charts and cell details]
    D --> F[Event log]
```

## Repository structure

| File | Purpose |
| --- | --- |
| `stram1.py` | Streamlit entry point and session-state orchestration |
| `battery_model.py` | Chemistry properties and simulation calculations |
| `dashboard_theme.py` | Original theme definitions and dashboard styling |
| `tests/test_battery.py` | Direct model regression tests |
| `requirements.txt` | Python dependencies |
| `requirements_txt.txt` | Original dependency list retained for compatibility |

## Tests

Run `python -m unittest discover -s tests` after installing dependencies. The model tests import the standalone simulation module without starting Streamlit.

## Limitations

This is an educational simulation, not a validated battery management system or a physical test bench. Simulated results should not be used for safety-critical battery design or real charging decisions. No hardware measurements or validated accuracy are claimed.

## Author

[Ajay Alle](https://github.com/ajayalle) · [Portfolio](https://ajayalle.vercel.app)

## Continuous integration

CI runs Ruff correctness checks, Python compilation, regression tests, `pip check`, and pip-audit against the installed application package versions. The application dependency list is unchanged. CI tools are installed separately. The audit reports known package advisories, not all possible vulnerabilities.

The badge reports the actual workflow status for `main`.

## Licensing and attribution

No explicit open-source license is included. Confirm authorship, workshop or training terms, and any third-party material permissions before choosing a license. This repository's public visibility is not a blanket license to redistribute its contents.
