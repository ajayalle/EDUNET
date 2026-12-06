import streamlit as st
import pandas as pd
import time
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from battery_model import MIN_SOC, MAX_SOC, initialize_cells, stop_cell, run_simulation_step
from dashboard_theme import THEMES, get_custom_css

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
                st.session_state.cells = initialize_cells(st.session_state.cells_config, log_event)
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
                    stop_cell(cell)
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
        updated_cell = run_simulation_step(
            cell, active_mode, current_a, time_step_s=1,
            simulation_mode=st.session_state.simulation_mode,
            simulation_running=st.session_state.simulation_running,
        )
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
