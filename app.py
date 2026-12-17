import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Carbon Captains — Interactive P&ID Simulator",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# Sidebar: Live Operating Controls
# ---------------------------------------------------------
st.sidebar.header("Process Control Inputs")

bypass_open = st.sidebar.toggle("Emergency Bypass Valve OPEN", value=False)
inlet_temp_c = st.sidebar.slider("Stack Flue Gas Temp (°C)", 120, 350, 220, 5)
inlet_flow_nm3h = st.sidebar.slider("Flue Gas Flow Rate (Nm³/h)", 50, 500, 180, 10)
inlet_co2_pct = st.sidebar.slider("Inlet CO₂ Concentration (%)", 6.0, 22.0, 14.0, 0.5)
inlet_pm_mg = st.sidebar.slider("Inlet Dust / PM Load (mg/Nm³)", 100, 1500, 650, 50)
id_fan_rpm_pct = st.sidebar.slider("ID Fan Speed (%)", 30, 100, 75, 5)
scrubber_water_lpm = st.sidebar.slider("Scrubber Water Flow (L/min)", 5, 60, 25, 1)
cooler_water_lpm = st.sidebar.slider("Gas Cooler Water Flow (L/min)", 10, 80, 35, 5)

# ---------------------------------------------------------
# Process Simulation Engine (Mass & Thermal Balance)
# ---------------------------------------------------------
# If bypass valve is open, 100% vents to atmosphere; otherwise routed to process train
process_flow = 0.0 if bypass_open else float(inlet_flow_nm3h)
fan_factor = id_fan_rpm_pct / 100.0

# Stage 1: Vertical Stack / Bypass
t1, p1_kpa, pm1, co2_1 = inlet_temp_c, 0.0, inlet_pm_mg, inlet_co2_pct

# Stage 2: Sloped Horizontal Duct (3° condensate drop, minor passive cooling)
t2 = t1 - (18.0 if not bypass_open else 0.0)
p2_kpa = p1_kpa - (0.15 * fan_factor if not bypass_open else 0.0)
pm2 = pm1 * 0.96
co2_2 = co2_1

# Stage 3: ID Fan (Induced Draft pressure boost)
t3 = t2 + (4.0 * fan_factor if not bypass_open else 0.0)
p3_kpa = p2_kpa + (2.4 * fan_factor if not bypass_open else 0.0)
pm3 = pm2
co2_3 = co2_2

# Stage 4: Cyclone Dust Collector (~85% PM removal)
t4 = t3 - (10.0 if not bypass_open else 0.0)
p4_kpa = p3_kpa - (0.65 * fan_factor if not bypass_open else 0.0)
pm4 = pm3 * 0.15
co2_4 = co2_3

# Stage 5: Water Scrubber (cooling + fine dust/SOx removal)
scrub_eff = min(0.95, 0.55 + (scrubber_water_lpm / 120.0))
t5 = max(48.0, t4 - (scrubber_water_lpm * 3.1)) if not bypass_open else t4
p5_kpa = p4_kpa - (0.45 * fan_factor if not bypass_open else 0.0)
pm5 = pm4 * (1.0 - scrub_eff)
co2_5 = co2_4

# Stage 6: Shell & Tube Gas Cooler (brings gas to optimal curing temp)
t6 = max(28.0, t5 - (cooler_water_lpm * 0.75)) if not bypass_open else t5
p6_kpa = p5_kpa - (0.30 * fan_factor if not bypass_open else 0.0)
pm6 = pm5 * 0.85
co2_6 = co2_5

# Stage 7: CO2 Curing Chamber (paver blocks & kerb stones)
capture_eff = 0.0 if bypass_open else min(0.88, 0.62 + (0.004 * (50 - min(50, t6))))
co2_mass_in_kgh = process_flow * (co2_6 / 100.0) * 1.96  # ~1.96 kg/Nm³ for CO2
co2_captured_kgh = co2_mass_in_kgh * capture_eff
t7 = max(26.0, t6 - 2.0) if not bypass_open else t6
p7_kpa = max(0.0, p6_kpa - (0.25 if not bypass_open else 0.0))
pm7 = pm6
co2_7 = co2_6 * (1.0 - capture_eff)

stages = [
    {"ID": "S1", "Stage": "Vertical Stack\n& Bypass", "X": 0, "Temp (°C)": round(t1, 1), "Pressure (kPa)": round(p1_kpa, 2), "PM (mg/Nm³)": round(pm1, 1), "CO₂ (%)": round(co2_1, 1)},
    {"ID": "S2", "Stage": "Sloped Duct\n(3° Drain)", "X": 1, "Temp (°C)": round(t2, 1), "Pressure (kPa)": round(p2_kpa, 2), "PM (mg/Nm³)": round(pm2, 1), "CO₂ (%)": round(co2_2, 1)},
    {"ID": "S3", "Stage": "ID Fan\n(Draft)", "X": 2, "Temp (°C)": round(t3, 1), "Pressure (kPa)": round(p3_kpa, 2), "PM (mg/Nm³)": round(pm3, 1), "CO₂ (%)": round(co2_3, 1)},
    {"ID": "S4", "Stage": "Cyclone Dust\nCollector", "X": 3, "Temp (°C)": round(t4, 1), "Pressure (kPa)": round(p4_kpa, 2), "PM (mg/Nm³)": round(pm4, 1), "CO₂ (%)": round(co2_4, 1)},
    {"ID": "S5", "Stage": "Water\nScrubber", "X": 4, "Temp (°C)": round(t5, 1), "Pressure (kPa)": round(p5_kpa, 2), "PM (mg/Nm³)": round(pm5, 1), "CO₂ (%)": round(co2_5, 1)},
    {"ID": "S6", "Stage": "Shell & Tube\nGas Cooler", "X": 5, "Temp (°C)": round(t6, 1), "Pressure (kPa)": round(p6_kpa, 2), "PM (mg/Nm³)": round(pm6, 1), "CO₂ (%)": round(co2_6, 1)},
    {"ID": "S7", "Stage": "CO₂ Curing\nChamber", "X": 6, "Temp (°C)": round(t7, 1), "Pressure (kPa)": round(p7_kpa, 2), "PM (mg/Nm³)": round(pm7, 1), "CO₂ (%)": round(co2_7, 1)},
]
df = pd.DataFrame(stages)

# ---------------------------------------------------------
# Header & Live Status KPIs
# ---------------------------------------------------------
st.title("Carbon Captains — Interactive P&ID Process Simulator")
st.caption("Horizontal Flue Gas Carbon Capture & Precast Curing System | Real-Time Mass & Thermal Balance")

if bypass_open:
    st.error("BYPASS ACTIVE: Emergency bypass valve is OPEN. Flue gas is venting to atmosphere; curing chamber is isolated.")
else:
    st.success(f"PROCESS ACTIVE: Routing {process_flow:.0f} Nm³/h of conditioned flue gas to the CO₂ curing chamber.")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Curing Chamber Temp", f"{t6:.1f} °C", "Optimal (25–40°C)" if t6 <= 40 else "Too Hot")
k2.metric("Dust Removal Efficiency", f"{((inlet_pm_mg - pm6) / inlet_pm_mg) * 100:.1f}%", f"{pm6:.1f} mg/Nm³ out")
k3.metric("CO₂ Captured", f"{co2_captured_kgh:.2f} kg/h", f"{capture_eff * 100:.0f}% chamber uptake")
k4.metric("Chamber Gauge Pressure", f"{p6_kpa:.2f} kPa", "Positive draft" if p6_kpa > 0 else "No flow")

# ---------------------------------------------------------
# Interactive P&ID Block Schematic (Plotly)
# ---------------------------------------------------------
fig_pid = go.Figure()

line_color = "#EF4444" if bypass_open else "#0284C7"
fig_pid.add_trace(go.Scatter(
    x=df["X"],
    y=[1] * len(df),
    mode="lines+markers+text",
    line=dict(color=line_color, width=5, dash="dash" if bypass_open else "solid"),
    marker=dict(size=36, color="#0F172A", line=dict(width=3, color=line_color)),
    text=df["ID"],
    textposition="middle center",
    textfont=dict(color="white", size=12),
    hovertemplate=(
        "<b>%{customdata[0]}</b><br>"
        "Temp: %{customdata[1]} °C<br>"
        "Pressure: %{customdata[2]} kPa<br>"
        "Dust (PM): %{customdata[3]} mg/Nm³<br>"
        "CO₂: %{customdata[4]}%<extra></extra>"
    ),
    customdata=df[["Stage", "Temp (°C)", "Pressure (kPa)", "PM (mg/Nm³)", "CO₂ (%)"]],
    showlegend=False,
))

for _, r in df.iterrows():
    fig_pid.add_annotation(
        x=r["X"],
        y=0.78,
        text=r["Stage"].replace("\n", "<br>"),
        showarrow=False,
        font=dict(size=11, color="#1E293B"),
    )
    fig_pid.add_annotation(
        x=r["X"],
        y=1.22,
        text=f"{r['Temp (°C)']}°C | {r['Pressure (kPa)']} kPa",
        showarrow=False,
        font=dict(size=10, color="#0284C7" if not bypass_open else "#64748B"),
    )

fig_pid.update_layout(
    title="Live P&ID Flow Line (Hover any stage for telemetry)",
    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.5, 6.5]),
    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[0.55, 1.4]),
    height=260,
    margin=dict(l=20, r=20, t=50, b=20),
    plot_bgcolor="rgba(248, 250, 252, 0.8)",
)

st.plotly_chart(fig_pid, use_container_width=True)

# ---------------------------------------------------------
# Trend Charts (Temperature & PM Profile)
# ---------------------------------------------------------
col_l, col_r = st.columns(2)

with col_l:
    fig_t = go.Figure(go.Scatter(x=df["ID"], y=df["Temp (°C)"], mode="lines+markers", line=dict(color="#EA580C", width=3)))
    fig_t.update_layout(title="Gas Temperature Profile (°C)", height=300, margin=dict(l=30, r=20, t=40, b=30))
    st.plotly_chart(fig_t, use_container_width=True)

with col_r:
    fig_pm = go.Figure(go.Bar(x=df["ID"], y=df["PM (mg/Nm³)"], marker_color="#475569"))
    fig_pm.update_layout(title="Particulate Matter / Dust Load (mg/Nm³)", height=300, margin=dict(l=30, r=20, t=40, b=30))
    st.plotly_chart(fig_pm, use_container_width=True)

# ---------------------------------------------------------
# Telemetry Table & CSV Export
# ---------------------------------------------------------
st.subheader("Stage-by-Stage Telemetry Table")
display_df = df.drop(columns=["X"]).copy()
display_df["Stage"] = display_df["Stage"].str.replace("\n", " ")
st.dataframe(display_df, use_container_width=True, hide_index=True)

st.download_button(
    label="Export P&ID Telemetry (CSV)",
    data=display_df.to_csv(index=False).encode("utf-8"),
    file_name="carbon_captains_pid_telemetry.csv",
    mime="text/csv",
)
