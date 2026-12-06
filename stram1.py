import streamlit as st
import pandas as pd
import numpy as np
import time
import random
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# --- Page Configuration ---
st.set_page_config(
    page_title="Advanced EV Cell Testing Bench",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- App State Management ---
# Initialize session state variables to avoid errors on first run
if 'cells' not in st.session_state:
    st.session_state.cells = []
if 'cells_config' not in st.session_state:
    st.session_state.cells_config = []
if 'simulation_running' not in st.session_state:
    st.session_state.simulation_running = False
if 'simulation_data' not in st.session_state:
    st.session_state.simulation_data = []
if 'simulation_mode' not in st.session_state:
    st.session_state.simulation_mode = "Discharge"
if 'page' not in st.session_state:
    st.session_state.page = "Dashboard"
if 'cycle_count' not in st.session_state:
    st.session_state.cycle_count = 0
if 'bench_name' not in st.session_state:
    st.session_state.bench_name = "Test Bench Alpha"
if 'theme' not in st.session_state:
    st.session_state.theme = "Dark"
if 'events' not in st.session_state:
    st.session_state.events = []
if 'cycle_charge_phase' not in st.session_state:
    st.session_state.cycle_charge_phase = False
if 'simulation_elapsed_s' not in st.session_state:
    st.session_state.simulation_elapsed_s = 0

MAX_HISTORY_POINTS = 1200
MAX_EVENTS = 200
MIN_SOC = 0.1
MAX_SOC = 99.9

# --- Theme and Styling ---
THEMES = {
    "Light": {"bg": "#F0F2F6", "card_bg": "#FFFFFF", "text": "#333333", "primary": "#6C63FF", "grid": "#E0E0E0"},
    "Dark": {"bg": "#1E1E1E", "card_bg": "#2C2C2C", "text": "#FFFFFF", "primary": "#8A85FF", "grid": "#444444"}
}

def get_custom_css(theme_name):
    """Returns custom CSS for the selected theme."""
    theme = THEMES[theme_name]
    return f"""
    <style>
        /* General App Styling */
        .stApp {{
            background-color: {theme['bg']};
            color: {theme['text']};
        }}
        
        /* KPI Card Styling */
        .kpi-card {{
            background-color: {theme['card_bg']};
            padding: 20px;
            border-radius: 15px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            text-align: center;
            border-left: 7px solid {theme['primary']};
            transition: transform 0.2s;
        }}
        .kpi-card:hover {{ transform: translateY(-5px); }}
        .kpi-card h3 {{
            margin: 0 0 10px 0; font-size: 1.1em; color: {theme['text']};
            display: flex; align-items: center; justify-content: center;
        }}
        .kpi-card h3 span {{ margin-right: 10px; font-size: 1.5em; }}
        .kpi-card p {{ margin: 0; font-size: 2.2em; font-weight: bold; color: {theme['primary']}; }}

        /* Cell Status Card Styling */
        .cell-card {{
            background-color: {theme['card_bg']};
            padding: 15px; border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
            margin-bottom: 15px; border: 1px solid {theme['grid']};
        }}
        .cell-card-header {{ font-weight: bold; font-size: 1.1em; margin-bottom: 10px; }}
        .cell-card-metric {{ font-size: 0.9em; margin-bottom: 5px; }}
        .status-charging {{ color: #28a745; font-weight: bold; }}
        .status-discharging {{ color: #dc3545; font-weight: bold; }}
        .status-idle {{ color: #6c757d; font-weight: bold; }}
        .status-cycling {{ color: #17a2b8; font-weight: bold; }}

        /* Custom Progress Bar for SoC */
        .soc-bar-container {{
            width: 100%; background-color: {theme['grid']};
            border-radius: 5px; height: 18px; text-align: center; position: relative;
        }}
        .soc-bar {{ height: 100%; border-radius: 5px; }}
        .soc-bar-text {{
            position: absolute; width: 100%; left: 0; top: 0;
            color: #000000; font-size: 0.8em; font-weight: bold; line-height: 18px;
        }}
    </style>
    """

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

def initialize_cells(config_list):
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


def run_simulation_step(cell, mode, current_a, time_step_s):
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
        cell['status'] = "Cycling" if st.session_state.simulation_mode == "Cycle" else "Discharging"
    else: # Charge
        cell['soc'] += soc_change
        cell['status'] = "Cycling" if st.session_state.simulation_mode == "Cycle" else "Charging"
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
    
    if (not st.session_state.simulation_running or cell['effective_capacity_ah'] <= 0
            or (mode == 'Discharge' and cell['soc'] <= MIN_SOC)
            or (mode == 'Charge' and cell['soc'] >= MAX_SOC)):
        stop_cell(cell)
    return cell

def log_event(message):
    """Adds a timestamped event to the log."""
    st.session_state.events.insert(0, f"{time.strftime('%H:%M:%S')} - {message}")
    del st.session_state.events[MAX_EVENTS:]

# --- UI Rendering Functions ---
def create_plotly_chart(df):
    """Creates a professional, themed Plotly chart."""
    theme = THEMES[st.session_state.theme]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.1,
                        subplot_titles=("Voltage (V)", "State of Charge (%)", "Temperature (°C)"))

    for col in df.columns:
        if '_V' in col:
            fig.add_trace(go.Scatter(x=df.index, y=df[col], name=col.split('_')[0], mode='lines'), row=1, col=1)
        elif '_SoC' in col:
            fig.add_trace(go.Scatter(x=df.index, y=df[col], name=col.split('_')[0], mode='lines'), row=2, col=1)
        elif '_Temp' in col:
            fig.add_trace(go.Scatter(x=df.index, y=df[col], name=col.split('_')[0], mode='lines'), row=3, col=1)

    fig.update_layout(
        height=600,
        plot_bgcolor=theme['card_bg'],
        paper_bgcolor=theme['card_bg'],
        font_color=theme['text'],
        xaxis_gridcolor=theme['grid'],
        yaxis_gridcolor=theme['grid'],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    fig.update_xaxes(title_text='Simulated time (s)', row=3, col=1)
    return fig

def show_dashboard():
    st.subheader("Real-Time Pack Overview")
    if not st.session_state.cells:
        st.info("Please configure a test bench using the sidebar to see live data.")
        return

    # --- KPI Cards ---
    total_cells = len(st.session_state.cells)
    avg_voltage = sum(c['voltage'] for c in st.session_state.cells) / total_cells
    avg_temp = sum(c['temperature'] for c in st.session_state.cells) / total_cells
    avg_soh = sum(c['soh'] for c in st.session_state.cells) / total_cells

    kpi_cols = st.columns(5)
    kpi_cols[0].markdown(f'<div class="kpi-card"><h3><span>🔋</span>Total Cells</h3><p>{total_cells}</p></div>', unsafe_allow_html=True)
    kpi_cols[1].markdown(f'<div class="kpi-card"><h3><span>⚡</span>Avg Voltage</h3><p>{avg_voltage:.2f}V</p></div>', unsafe_allow_html=True)
    kpi_cols[2].markdown(f'<div class="kpi-card"><h3><span>🌡️</span>Avg Temp</h3><p>{avg_temp:.1f}°C</p></div>', unsafe_allow_html=True)
    kpi_cols[3].markdown(f'<div class="kpi-card"><h3><span>🔄</span>Cycles</h3><p>{st.session_state.cycle_count}</p></div>', unsafe_allow_html=True)
    kpi_cols[4].markdown(f'<div class="kpi-card"><h3><span>❤️</span>Avg. SoH</h3><p>{avg_soh:.1f}%</p></div>', unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Live Performance Charts", "Events Log"])
    with tab1:
        chart_placeholder = st.empty()
        if st.session_state.simulation_data:
            df = pd.DataFrame(st.session_state.simulation_data).set_index("Time")
            chart_placeholder.plotly_chart(create_plotly_chart(df), use_container_width=True)
        else:
            chart_placeholder.info("Start simulation to see live charts.")
    with tab2:
        st.code("\n".join(st.session_state.events), language='log')

def show_cell_details():
    st.subheader("Cell Status Overview")
    if not st.session_state.cells:
        st.warning("No cells configured. Please initialize a test bench from the sidebar.")
        return

    cols = st.columns(4)
    for i, cell in enumerate(st.session_state.cells):
        with cols[i % 4]:
            status_class = f"status-{cell['status'].lower()}"
            soc = cell['soc']
            if soc > 60: soc_color = "#28a745" # Green
            elif soc > 20: soc_color = "#ffc107" # Yellow
            else: soc_color = "#dc3545" # Red
            
            soc_bar_html = f"""
            <div class="soc-bar-container">
                <div class="soc-bar" style="width: {soc:.1f}%; background-color: {soc_color};"></div>
                <div class="soc-bar-text">{soc:.1f}%</div>
            </div>
            """
            st.markdown(f"""
            <div class="cell-card">
                <div class="cell-card-header">{cell['id']}</div>
                <div class="cell-card-metric"><b>Voltage:</b> {cell['voltage']:.2f} V</div>
                <div class="cell-card-metric"><b>Current:</b> {cell['current']:.1f} A</div>
                <div class="cell-card-metric"><b>Temp:</b> {cell['temperature']:.1f} °C</div>
                <div class="cell-card-metric"><b>SoH:</b> {cell['soh']:.2f}%</div>
                <div class="cell-card-metric"><b>Status:</b> <span class="{status_class}">{cell['status']}</span></div>
                {soc_bar_html}
            </div>
            """, unsafe_allow_html=True)

# --- Main App Layout ---
st.markdown(get_custom_css(st.session_state.theme), unsafe_allow_html=True)

with st.sidebar:
    st.title("🔋 Bench Controls")
    st.session_state.theme = st.selectbox("Select Theme", ["Dark", "Light"])
    st.session_state.page = st.radio("Select View", ["Dashboard", "Cell Details"], key="page_selection")
    st.markdown("---")
    st.header("Bench Configuration")
    st.session_state.bench_name = st.text_input("Test Bench Name", st.session_state.bench_name)

    with st.expander("Add Cells to Bench", expanded=True):
        new_cell_type = st.selectbox("Cell Chemistry", ["LFP", "NMC", "NCA", "LTO"], key="cell_type_selector")
        if st.button("Add Cell"):
            st.session_state.cells_config.append(new_cell_type)
        if st.session_state.cells_config:
            st.write("Current Configuration:", ", ".join(st.session_state.cells_config))
            if st.button("Clear Configuration"):
                st.session_state.cells_config = []
                st.rerun()

    if st.button("⚡ **Configure Test Bench**", use_container_width=True, type="primary"):
        if st.session_state.cells_config:
            with st.spinner("Configuring bench..."):
                st.session_state.simulation_running = False
                st.session_state.simulation_data = []
                st.session_state.cycle_count = 0
                st.session_state.cycle_charge_phase = False
                st.session_state.simulation_elapsed_s = 0
                st.session_state.events = []
                st.session_state.cells = initialize_cells(st.session_state.cells_config)
            st.success(f"Bench '{st.session_state.bench_name}' configured.")
            time.sleep(1); st.rerun()
        else:
            st.warning("Please add at least one cell to the configuration.")

    if st.session_state.cells:
        st.markdown("---")
        st.header("Simulation Controls")
        st.session_state.simulation_mode = st.radio("Mode", ["Discharge", "Charge", "Cycle"], key="sim_mode")
        current_c_rate = st.slider("Current (C-rate)", 0.1, 3.0, 1.0, 0.1)
        
        col1, col2 = st.columns(2)
        if col1.button("Start", use_container_width=True):
            if not st.session_state.simulation_running:
                st.session_state.simulation_running = True
                log_event(f"Simulation started in {st.session_state.simulation_mode} mode at {current_c_rate}C.")
                st.rerun()
        if col2.button("Stop", use_container_width=True):
            if st.session_state.simulation_running:
                st.session_state.simulation_running = False
                log_event("Simulation stopped by user.")
                for cell in st.session_state.cells:
                    cell['status'] = 'Idle'; cell['current'] = 0.0
                st.rerun()

st.header(f"⚡ {st.session_state.bench_name}")
if st.session_state.page == "Dashboard": show_dashboard()
else: show_cell_details()

# --- Simulation Loop ---
if st.session_state.get('simulation_running', False):
    st.session_state.simulation_elapsed_s += 1
    current_data_step = {"Time": st.session_state.simulation_elapsed_s}
    active_mode = "Charge" if st.session_state.get('cycle_charge_phase', False) else "Discharge"
    if st.session_state.simulation_mode != "Cycle":
        active_mode = st.session_state.simulation_mode

    for i, cell in enumerate(st.session_state.cells):
        current_a = current_c_rate * cell['capacity_ah']
        updated_cell = run_simulation_step(cell, active_mode, current_a, time_step_s=1)
        st.session_state.cells[i] = updated_cell
        
        current_data_step[f"{cell['id']}_V"] = updated_cell['voltage']
        current_data_step[f"{cell['id']}_SoC"] = updated_cell['soc']
        current_data_step[f"{cell['id']}_Temp"] = updated_cell['temperature']
        current_data_step[f"{cell['id']}_SoH"] = updated_cell['soh']

    st.session_state.simulation_data.append(current_data_step)
    del st.session_state.simulation_data[:-MAX_HISTORY_POINTS]

    viable_cells = [c for c in st.session_state.cells if c['effective_capacity_ah'] > 0]
    is_discharged = all(c['soc'] <= MIN_SOC for c in viable_cells)
    is_charged = all(c['soc'] >= MAX_SOC for c in viable_cells)

    if not viable_cells:
        st.session_state.simulation_running = False
        for cell in st.session_state.cells:
            stop_cell(cell)
        log_event('Simulation stopped: no cells have remaining effective capacity.')
    elif st.session_state.simulation_mode == "Cycle":
        if active_mode == "Discharge" and is_discharged:
            st.session_state.cycle_charge_phase = True
            log_event("Discharge phase complete. Starting charge phase.")
        elif active_mode == "Charge" and is_charged:
            st.session_state.cycle_charge_phase = False
            st.session_state.cycle_count += 1
            log_event(f"Cycle {st.session_state.cycle_count} complete.")
            st.toast(f"Cycle {st.session_state.cycle_count} complete!")
    elif (active_mode == "Discharge" and is_discharged) or (active_mode == "Charge" and is_charged):
        st.session_state.simulation_running = False
        for cell in st.session_state.cells:
            stop_cell(cell)
        log_event(f"{active_mode} phase complete.")
        st.success(f"{active_mode} complete!")

    time.sleep(0.1)
    st.rerun()
