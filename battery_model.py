"""Educational battery chemistry and simulation model, independent of Streamlit."""

import random

import numpy as np

MIN_SOC = 0.1
MAX_SOC = 99.9

# --- Expanded Simulation Model ---
def get_ocv(soc, cell_type):
    """Returns Open Circuit Voltage based on SoC and cell chemistry."""
    # OCV curves for different chemistries
    curves = {
        "LFP": ([0, 10, 20, 50, 80, 90, 100], [2.5, 3.1, 3.2, 3.25, 3.3, 3.4, 3.65]),
        "NMC": ([0, 10, 20, 50, 80, 90, 100], [3.0, 3.4, 3.6, 3.7, 3.9, 4.1, 4.2]),
        "NCA": ([0, 10, 20, 50, 80, 90, 100], [3.0, 3.5, 3.6, 3.75, 3.95, 4.1, 4.2]),
        "LTO": ([0, 10, 20, 50, 80, 90, 100], [1.8, 2.1, 2.2, 2.3, 2.4, 2.5, 2.7])
    }
    points = curves.get(cell_type, curves["NMC"])
    return np.interp(soc, points[0], points[1])

def get_cell_properties(cell_type):
    """Returns a dictionary of properties for a given cell type."""
    props = {
        "LFP": {"nom_v": 3.2, "min_v": 2.5, "max_v": 3.65, "cap_ah": 20, "res": 0.002},
        "NMC": {"nom_v": 3.7, "min_v": 3.0, "max_v": 4.2, "cap_ah": 25, "res": 0.0015},
        "NCA": {"nom_v": 3.6, "min_v": 3.0, "max_v": 4.2, "cap_ah": 30, "res": 0.0018},
        "LTO": {"nom_v": 2.3, "min_v": 1.8, "max_v": 2.7, "cap_ah": 15, "res": 0.003}
    }
    return props.get(cell_type, props["NMC"])

def initialize_cells(config_list, log_event):
    """Initializes the properties for each battery cell from a configuration list."""
    cells = []
    log_event("Initializing new test bench...")
    for i, cell_type in enumerate(config_list):
        props = get_cell_properties(cell_type)
        initial_soc = random.uniform(95, 100)
        initial_voltage = get_ocv(initial_soc, cell_type)
        cells.append({
            "id": f"Cell {i+1} ({cell_type})", "type": cell_type,
            "voltage": initial_voltage, "nominal_voltage": props["nom_v"],
            "min_voltage": props["min_v"], "max_voltage": props["max_v"],
            "current": 0.0, "temperature": 25.0, "soc": initial_soc,
            "capacity_ah": props["cap_ah"], "internal_resistance": props["res"],
            "status": "Idle", "soh": 100.0, "effective_capacity_ah": props["cap_ah"]
        })
    log_event(f"Configured {len(cells)} cells successfully.")
    return cells

def stop_cell(cell):
    """Mark a cell idle when it cannot or should not accept current."""
    cell['status'] = 'Idle'
    cell['current'] = 0.0
    return cell


def run_simulation_step(cell, mode, current_a, time_step_s, *, simulation_mode, simulation_running):
    """Simulate a step without transferring charge past the modeled SoC limits."""
    capacity = cell['effective_capacity_ah']
    if capacity <= 0 or time_step_s <= 0 or current_a <= 0:
        return stop_cell(cell)

    remaining_soc = cell['soc'] - MIN_SOC if mode == 'Discharge' else MAX_SOC - cell['soc']
    if remaining_soc <= 1e-9:
        return stop_cell(cell)

    # Limit the last step to the available charge of this individual cell.
    max_current = remaining_soc / 100 * capacity * 3600 / time_step_s
    current_a = min(current_a, max_current)
    delta_charge_ah = (current_a * time_step_s) / 3600
    soc_change = (delta_charge_ah / capacity) * 100
    
    if mode == "Discharge":
        cell['soc'] -= soc_change
        cell['status'] = "Cycling" if simulation_mode == "Cycle" else "Discharging"
    else: # Charge
        cell['soc'] += soc_change
        cell['status'] = "Cycling" if simulation_mode == "Cycle" else "Charging"
    cell['soc'] = max(0, min(100, cell['soc']))
    if mode == 'Discharge' and cell['soc'] <= MIN_SOC + 1e-9:
        cell['soc'] = MIN_SOC
    elif mode == 'Charge' and cell['soc'] >= MAX_SOC - 1e-9:
        cell['soc'] = MAX_SOC

    # 2. Update Voltage
    ocv = get_ocv(cell['soc'], cell['type'])
    voltage_drop = current_a * cell['internal_resistance']
    cell['voltage'] = ocv - voltage_drop if mode == "Discharge" else ocv + voltage_drop

    # 3. Update Temperature
    heat_generated = (current_a ** 2) * cell['internal_resistance']
    temp_change = heat_generated * 0.01 - (cell['temperature'] - 25) * 0.001
    cell['temperature'] += temp_change
    
    # 4. Update State of Health (SoH) - simple degradation model
    # Degradation is higher at high C-rates and extreme temperatures
    c_rate_factor = 1 + (current_a / cell['capacity_ah'])
    temp_factor = 1 + abs(cell['temperature'] - 30) / 50
    degradation = (0.00001 * c_rate_factor * temp_factor)
    cell['soh'] -= degradation
    cell['soh'] = max(0, cell['soh'])
    cell['effective_capacity_ah'] = cell['capacity_ah'] * (cell['soh'] / 100)

    # Clamp values
    cell['voltage'] = max(cell['min_voltage'], min(cell['max_voltage'], cell['voltage']))
    cell['temperature'] = max(20, min(60, cell['temperature']))
    cell['current'] = current_a if mode == "Discharge" else -current_a
    
    if (not simulation_running or cell['effective_capacity_ah'] <= 0
            or (mode == 'Discharge' and cell['soc'] <= MIN_SOC)
            or (mode == 'Charge' and cell['soc'] >= MAX_SOC)):
        stop_cell(cell)
    return cell

