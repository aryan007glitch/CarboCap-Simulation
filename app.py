import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Carbon Captains — Visual P&ID Simulator",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# Sidebar: Live Plant Controls
# ---------------------------------------------------------
st.sidebar.header("P&ID Control Panel")

bypass_open = st.sidebar.toggle("Emergency Bypass Valve OPEN", value=False)
inlet_temp = st.sidebar.slider("Stack Flue Gas Temp (°C)", 120, 350, 220, 5)
inlet_flow = st.sidebar.slider("Flue Gas Flow (Nm³/h)", 50, 500, 180, 10)
inlet_co2 = st.sidebar.slider("Inlet CO₂ (%)", 6.0, 22.0, 14.0, 0.5)
inlet_pm = st.sidebar.slider("Inlet Dust / PM (mg/Nm³)", 100, 1500, 650, 50)
id_fan_pct = st.sidebar.slider("ID Fan Speed (%)", 0, 100, 75, 5)
scrubber_lpm = st.sidebar.slider("Scrubber Water (L/min)", 5, 60, 25, 1)
cooler_lpm = st.sidebar.slider("Cooler Water (L/min)", 10, 80, 35, 5)

# ---------------------------------------------------------
# Python Process Physics Engine
# ---------------------------------------------------------
process_active = (not bypass_open) and (id_fan_pct > 0)
flow_active = float(inlet_flow) if process_active else 0.0
fan_factor = id_fan_pct / 100.0

t1, p1, pm1 = inlet_temp, 0.0, inlet_pm

if process_active:
    t2 = t1 - 18.0
    p2 = p1 - (0.15 * fan_factor)
    pm2 = pm1 * 0.96

    t3 = t2 + (4.0 * fan_factor)
    p3 = p2 + (2.4 * fan_factor)
    pm3 = pm2

    t4 = t3 - 10.0
    p4 = p3 - (0.65 * fan_factor)
    pm4 = pm3 * 0.15

    scrub_eff = min(0.95, 0.55 + (scrubber_lpm / 120.0))
    t5 = max(48.0, t4 - (scrubber_lpm * 3.1))
    p5 = p4 - (0.45 * fan_factor)
    pm5 = pm4 * (1.0 - scrub_eff)

    t6 = max(28.0, t5 - (cooler_lpm * 0.75))
    p6 = p5 - (0.30 * fan_factor)
    pm6 = pm5 * 0.85

    capture_eff = min(0.88, 0.62 + (0.004 * (50 - min(50, t6))))
    co2_captured_kgh = flow_active * (inlet_co2 / 100.0) * 1.96 * capture_eff
    co2_out_pct = inlet_co2 * (1.0 - capture_eff)
    dust_removal_pct = ((inlet_pm - pm6) / inlet_pm) * 100.0
else:
    t2 = t3 = t4 = t5 = t6 = 25.0
    p2 = p3 = p4 = p5 = p6 = 0.0
    pm2 = pm3 = pm4 = pm5 = pm6 = 0.0
    capture_eff = 0.0
    co2_captured_kgh = 0.0
    co2_out_pct = 0.0
    dust_removal_pct = 0.0

# Animation speeds derived from live Python inputs
pipe_class = "flow-active" if process_active else "flow-off"
bypass_class = "flow-bypass" if bypass_open else "flow-off"
fan_anim = f"spin {max(0.25, 2.2 - 1.8 * fan_factor):.2f}s linear infinite" if (id_fan_pct > 0) else "none"
gas_color = "#0284c7" if process_active else "#94a3b8"
bypass_valve_color = "#ef4444" if bypass_open else "#22c55e"
status_text = (
    f"BYPASS OPEN — Venting {inlet_flow} Nm³/h to atmosphere"
    if bypass_open
    else ("ID FAN OFF — No process flow" if id_fan_pct == 0 else f"NORMAL OPERATION — Routing {inlet_flow} Nm³/h to Curing Chamber")
)

# ---------------------------------------------------------
# Header & Live KPI Row
# ---------------------------------------------------------
st.title("Carbon Captains — Interactive P&ID Simulator")
if bypass_open:
    st.error(status_text)
elif id_fan_pct == 0:
    st.warning(status_text)
else:
    st.success(status_text)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Curing Chamber Temp", f"{t6:.1f} °C", "Optimal" if (process_active and t6 <= 42) else ("Hot" if process_active else "Idle"))
c2.metric("Dust Removal", f"{dust_removal_pct:.1f}%", f"{pm6:.1f} mg/Nm³ out")
c3.metric("CO₂ Captured", f"{co2_captured_kgh:.2f} kg/h", f"{capture_eff*100:.0f}% uptake")
c4.metric("Chamber Pressure", f"{p6:.2f} kPa", "Positive draft" if p6 > 0 else "Atmospheric")

# ---------------------------------------------------------
# Real Animated P&ID SVG Diagram (Rendered by Python)
# ---------------------------------------------------------
svg_html = f"""
<!DOCTYPE html>
<html>
<head>
<style>
  body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: #f8fafc; }}
  .wrap {{ border: 1px solid #cbd5e1; border-radius: 12px; background: #ffffff; padding: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.04); }}
  @keyframes dash {{ to {{ stroke-dashoffset: -28; }} }}
  @keyframes spin {{ 100% {{ transform: rotate(360deg); }} }}
  .flow-active {{ stroke: #0284c7; stroke-width: 5; fill: none; stroke-dasharray: 10 8; animation: dash 0.65s linear infinite; }}
  .flow-bypass {{ stroke: #ef4444; stroke-width: 5; fill: none; stroke-dasharray: 10 8; animation: dash 0.45s linear infinite; }}
  .flow-off {{ stroke: #cbd5e1; stroke-width: 4; fill: none; }}
  .water-flow {{ stroke: #38bdf8; stroke-width: 3; fill: none; stroke-dasharray: 6 6; animation: dash 0.9s linear infinite; }}
  .cond-flow {{ stroke: #0ea5e9; stroke-width: 2.5; fill: none; stroke-dasharray: 4 4; animation: dash 1.2s linear infinite; }}
  .unit {{ fill: #f1f5f9; stroke: #0f172a; stroke-width: 2.5; }}
  .label {{ font-size: 11px; font-weight: 700; fill: #0f172a; text-anchor: middle; }}
  .sub {{ font-size: 10px; fill: #475569; text-anchor: middle; }}
  .tag {{ font-size: 10px; font-weight: 600; fill: #0369a1; text-anchor: middle; }}
  .fan-blades {{ transform-origin: 315px 155px; animation: {fan_anim}; }}
</style>
</head>
<body>
<div class="wrap">
<svg viewBox="0 0 1120 420" width="100%" height="auto">
  <!-- 1. VERTICAL STACK -->
  <rect x="65" y="75" width="38" height="270" class="unit"/>
  <path d="M 60 75 Q 84 40 108 75" fill="none" stroke="#94a3b8" stroke-width="2" stroke-dasharray="4 4"/>
  <text x="84" y="368" class="label">VERTICAL STACK</text>
  <text x="84" y="382" class="tag">{t1:.0f}°C | {inlet_pm} mg/Nm³</text>

  <!-- BYPASS LINE & VALVE -->
  <path d="M 103 105 L 220 105 L 220 65" class="{bypass_class}"/>
  <polygon points="150,95 150,115 170,105" fill="{bypass_valve_color}" stroke="#0f172a" stroke-width="1.5"/>
  <polygon points="190,95 190,115 170,105" fill="{bypass_valve_color}" stroke="#0f172a" stroke-width="1.5"/>
  <text x="170" y="88" class="sub">BYPASS VALVE</text>
  <text x="220" y="52" class="sub">{"VENTING" if bypass_open else "CLOSED"}</text>

  <!-- 2. SLOPED HORIZONTAL DUCT (3° DROP) -->
  <path d="M 103 145 L 285 155" class="{pipe_class}"/>
  <path d="M 103 145 L 210 215" class="cond-flow"/>
  <text x="180" y="132" class="label">3° SLOPED DUCT</text>
  <text x="180" y="182" class="tag">{t2:.0f}°C | {p2:.2f} kPa</text>
  <text x="165" y="232" class="sub">Condensate Drain →</text>

  <!-- 3. ID FAN (SPINNING) -->
  <circle cx="315" cy="155" r="30" class="unit"/>
  <g class="fan-blades">
    <line x1="315" y1="131" x2="315" y2="179" stroke="#0f172a" stroke-width="4" stroke-linecap="round"/>
    <line x1="291" y1="155" x2="339" y2="155" stroke="#0f172a" stroke-width="4" stroke-linecap="round"/>
    <circle cx="315" cy="155" r="6" fill="{gas_color}"/>
  </g>
  <text x="315" y="205" class="label">ID FAN ({id_fan_pct}%)</text>
  <text x="315" y="219" class="tag">{t3:.0f}°C | {p3:.2f} kPa</text>

  <!-- DUCT TO CYCLONE -->
  <path d="M 345 155 L 430 155" class="{pipe_class}"/>

  <!-- 4. CYCLONE DUST COLLECTOR -->
  <rect x="430" y="130" width="60" height="55" class="unit"/>
  <polygon points="430,185 490,185 468,260 452,260" class="unit"/>
  <rect x="444" y="260" width="32" height="22" fill="#cbd5e1" stroke="#0f172a" stroke-width="2"/>
  <text x="460" y="116" class="label">CYCLONE COLLECTOR</text>
  <text x="460" y="298" class="sub">Dust Discharge</text>
  <text x="460" y="312" class="tag">{pm4:.0f} mg/Nm³ out</text>

  <!-- DUCT TO SCRUBBER -->
  <path d="M 490 155 L 575 155" class="{pipe_class}"/>

  <!-- 5. WATER SCRUBBER -->
  <rect x="575" y="125" width="70" height="145" rx="14" class="unit"/>
  <path d="M 610 92 L 610 125" class="water-flow"/>
  <text x="610" y="84" class="sub">Water In ({scrubber_lpm} L/m)</text>
  <line x1="590" y1="158" x2="630" y2="158" stroke="#0284c7" stroke-width="2" stroke-dasharray="3 3"/>
  <line x1="590" y1="185" x2="630" y2="185" stroke="#0284c7" stroke-width="2" stroke-dasharray="3 3"/>
  <line x1="590" y1="212" x2="630" y2="212" stroke="#0284c7" stroke-width="2" stroke-dasharray="3 3"/>
  <path d="M 610 270 L 610 315" class="cond-flow"/>
  <text x="610" y="330" class="sub">Condensate Sump</text>
  <text x="610" y="114" class="label">SCRUBBER</text>
  <text x="610" y="346" class="tag">{t5:.0f}°C | {pm5:.1f} mg/Nm³</text>

  <!-- DUCT TO COOLER -->
  <path d="M 645 155 L 725 155" class="{pipe_class}"/>

  <!-- 6. SHELL & TUBE GAS COOLER -->
  <rect x="725" y="130" width="95" height="65" rx="6" class="unit"/>
  <line x1="725" y1="148" x2="820" y2="148" stroke="#64748b" stroke-width="2"/>
  <line x1="725" y1="162" x2="820" y2="162" stroke="#64748b" stroke-width="2"/>
  <line x1="725" y1="176" x2="820" y2="176" stroke="#64748b" stroke-width="2"/>
  <path d="M 750 225 L 750 195" class="water-flow"/>
  <path d="M 795 130 L 795 100" class="water-flow"/>
  <text x="772" y="240" class="sub">Cool Water In ({cooler_lpm} L/m)</text>
  <text x="795" y="92" class="sub">Water Out</text>
  <text x="772" y="116" class="label">GAS COOLER</text>
  <text x="772" y="256" class="tag">{t6:.1f}°C | {p6:.2f} kPa</text>

  <!-- DUCT TO CURING CHAMBER -->
  <path d="M 820 162 L 895 162" class="{pipe_class}"/>

  <!-- 7. CO2 CURING CHAMBER -->
  <rect x="895" y="105" width="185" height="190" rx="8" fill="#e0f2fe" stroke="#0f172a" stroke-width="3"/>
  <text x="987" y="92" class="label">CO₂ CURING CHAMBER</text>
  <!-- Paver blocks & kerb stones inside -->
  <rect x="915" y="160" width="60" height="22" fill="#94a3b8" stroke="#334155"/>
  <rect x="915" y="186" width="60" height="22" fill="#94a3b8" stroke="#334155"/>
  <rect x="915" y="212" width="60" height="22" fill="#94a3b8" stroke="#334155"/>
  <rect x="995" y="175" width="65" height="58" fill="#64748b" stroke="#334155"/>
  <text x="945" y="252" class="sub">Paver Blocks</text>
  <text x="1028" y="252" class="sub">Kerb Stones</text>
  <!-- Sensor badge -->
  <rect x="935" y="118" width="104" height="22" rx="4" fill="#0f172a"/>
  <text x="987" y="133" font-size="10" font-weight="700" fill="#38bdf8" text-anchor="middle">CO₂ Out: {co2_out_pct:.1f}%</text>
  <text x="987" y="280" class="tag">{co2_captured_kgh:.2f} kg/h Captured</text>
  <path d="M 987 295 L 987 330" class="cond-flow"/>
  <text x="987" y="346" class="sub">Condensate Drain</text>
</svg>
</div>
</body>
</html>
"""

components.html(svg_html, height=460, scrolling=False)
