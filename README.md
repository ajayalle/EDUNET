# Battery Test Bench Simulator

A Streamlit-based educational dashboard for exploring simulated battery-cell and pack behavior. The project models charging, discharging and cycling through an interactive virtual test bench.

## Features

- Configure cells using LFP, NMC, NCA and LTO chemistry options.
- Select charge, discharge or cycle mode and adjust current (C-rate).
- View pack performance charts, individual cell status and event logs.
- Switch between light and dark themes.

## Technology stack

Python, Streamlit, Pandas, NumPy and Plotly.

## Run locally

```bash
git clone https://github.com/ajayalle/EDUNET.git
cd EDUNET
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
| `stram1.py` | Simulation and Streamlit interface |
| `requirements.txt` | Python dependencies |
| `requirements_txt.txt` | Original dependency list retained for compatibility |

## Limitations

This is an educational simulation, not a validated battery management system or a physical test bench. Simulated results should not be used for safety-critical battery design or real charging decisions. No hardware measurements or validated accuracy are claimed.

## Author

[Ajay Alle](https://github.com/ajayalle) · [Portfolio](https://ajayalle.vercel.app)
