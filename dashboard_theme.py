"""Original dashboard themes and styling."""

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

