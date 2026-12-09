
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import joblib
from datetime import datetime

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="RUFT AI Virtual Drone Simulator",
    page_icon="🚁",
    layout="wide"
)

st.title("RUFT – AI Virtual Drone Digital Twin")
st.caption(
    "Physics-based and Machine Learning "
    "Remaining Useful Flight Time Prediction"
)

# ==================================================
# 2. BATTERY SPECIFICATIONS
# ==================================================

BATTERY_CAPACITY_AH = 5
NOMINAL_VOLTAGE = 12

BATTERY_ENERGY_WH = (
    BATTERY_CAPACITY_AH * NOMINAL_VOLTAGE
)

RESERVE_SOC = 20
LOW_BATTERY_SOC = 30

MODEL_PATH = "ruft_random_forest_model.pkl"

# ==================================================
# 3. LOAD AI MODEL
# ==================================================

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)

try:
    model = load_model()
except Exception as error:
    st.error(f"AI model loading failed: {error}")
    st.stop()

# ==================================================
# 4. INITIALIZE SESSION STATE
# ==================================================

defaults = {
    "drone_x": 0.0,
    "drone_y": 0.0,
    "drone_z": 0.0,
    "flight_status": "On Ground",
    "energy_used_wh": 0.0,
    "flight_log": [],
    "test_battery_soc": 100
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ==================================================
# 5. POWER CALCULATION
# ==================================================

def calculate_power(payload, wind):

    base_power = 75
    payload_power = 20 * payload
    wind_power = 0.5 * wind ** 2

    return base_power + payload_power + wind_power

# ==================================================
# 6. TEMPERATURE CAPACITY FACTOR
# ==================================================

def get_capacity_factor(temp):

    if temp < 15:
        return 0.80

    elif temp > 40:
        return 0.95

    return 1.0

# ==================================================
# 7. BATTERY STATE CALCULATION
# ==================================================

def get_battery_soc(effective_energy):

    if effective_energy <= 0:
        return 0.0

    soc = (
        100
        - st.session_state.energy_used_wh
        / effective_energy * 100
    )

    return max(0.0, min(100.0, soc))

# ==================================================
# 8. FLIGHT HISTORY RECORDING
# ==================================================

def record_operation(
    operation,
    duration,
    power,
    battery_before,
    battery_after,
    energy
):

    st.session_state.flight_log.append({

        "Date and Time": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "Operation": operation,

        "Duration (seconds)": duration,

        "Power (W)": round(power, 2),

        "Energy Consumed (Wh)": round(energy, 4),

        "Battery Before (%)": round(battery_before, 2),

        "Battery After (%)": round(battery_after, 2)

    })

# ==================================================
# 9. ENERGY CONSUMPTION
# ==================================================

def consume_energy(
    duration,
    power,
    effective_energy,
    operation
):

    battery_before = get_battery_soc(effective_energy)

    energy = power * duration / 3600

    st.session_state.energy_used_wh += energy

    battery_after = get_battery_soc(effective_energy)

    record_operation(
        operation,
        duration,
        power,
        battery_before,
        battery_after,
        energy
    )

# ==================================================
# 10. BATTERY TEST CONTROL
# ==================================================

def set_test_battery(effective_energy):

    target_soc = st.session_state.test_battery_soc

    battery_before = get_battery_soc(effective_energy)

    st.session_state.energy_used_wh = (
        effective_energy * (100 - target_soc) / 100
    )

    battery_after = get_battery_soc(effective_energy)

    record_operation(
        f"Battery Test - {target_soc}%",
        0,
        0,
        battery_before,
        battery_after,
        0
    )

# ==================================================
# 11. TAKEOFF
# ==================================================

def takeoff(power, effective_energy):

    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return

    if st.session_state.drone_z > 0:
        return

    consume_energy(
        5, power, effective_energy, "Takeoff"
    )

    st.session_state.drone_z = 2

    st.session_state.flight_status = "Flying"

# ==================================================
# 12. HOVER
# ==================================================

def hover(power, effective_energy):

    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return

    if st.session_state.drone_z <= 0:
        return

    consume_energy(
        10, power, effective_energy, "Hover"
    )

    st.session_state.flight_status = "Hovering"

# ==================================================
# 13. FORWARD MOVEMENT
# ==================================================

def forward(power, effective_energy):

    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return

    if st.session_state.drone_z <= 0:
        return

    consume_energy(
        10, power, effective_energy, "Forward"
    )

    st.session_state.drone_x += 1

    st.session_state.flight_status = "Moving Forward"

# ==================================================
# 14. LANDING
# ==================================================

def land(power, effective_energy):

    if st.session_state.drone_z <= 0:
        return

    # Landing is allowed even at reserve battery.

    consume_energy(
        5, power, effective_energy, "Land"
    )

    st.session_state.drone_z = 0

    st.session_state.flight_status = "Landed"

# ==================================================
# 15. RESET
# ==================================================

def reset_simulator():

    st.session_state.drone_x = 0.0
    st.session_state.drone_y = 0.0
    st.session_state.drone_z = 0.0

    st.session_state.flight_status = "On Ground"

    st.session_state.energy_used_wh = 0.0

    st.session_state.flight_log = []

    st.session_state.test_battery_soc = 100

# ==================================================
# 16. SIDEBAR FLIGHT CONDITIONS
# ==================================================

st.sidebar.title("Flight Conditions")

payload = st.sidebar.slider(
    "Payload (kg)",
    0.0, 2.0, 0.5, 0.1
)

wind = st.sidebar.slider(
    "Wind Speed (m/s)",
    0.0, 15.0, 2.0, 0.5
)

temp = st.sidebar.slider(
    "Temperature (°C)",
    -10, 50, 25
)

capacity_factor = get_capacity_factor(temp)

effective_energy = (
    BATTERY_ENERGY_WH * capacity_factor
)

total_power = calculate_power(payload, wind)

# ==================================================
# 17. SIDEBAR BATTERY TESTING
# ==================================================

st.sidebar.divider()

st.sidebar.subheader("Battery Testing")

st.sidebar.slider(
    "Set Test Battery Level (%)",
    0, 100, 100,
    step=1,
    key="test_battery_soc"
)

st.sidebar.button(
    "Apply Test Battery Level",
    on_click=set_test_battery,
    args=(effective_energy,),
    use_container_width=True
)

# ==================================================
# 18. CURRENT BATTERY STATE
# ==================================================

soc = get_battery_soc(effective_energy)

# ==================================================
# 19. PHYSICS PREDICTION
# ==================================================

remaining_energy = max(
    0,
    effective_energy * (soc - RESERVE_SOC) / 100
)

physics_time = (
    remaining_energy / total_power * 60
)

# ==================================================
# 20. AI PREDICTION
# ==================================================

ai_input = pd.DataFrame(
    [[soc, payload, wind, temp]],
    columns=[
        "Battery_SOC",
        "Payload_kg",
        "Wind_Speed",
        "Temperature_C"
    ]
)

try:

    ai_time = float(model.predict(ai_input)[0])

    ai_time = max(0.0, ai_time)

except Exception as error:

    st.error(f"AI prediction failed: {error}")
    st.stop()

# ==================================================
# 21. MAIN DASHBOARD METRICS
# ==================================================

st.subheader("Flight Prediction Dashboard")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Battery Level",
    f"{soc:.2f}%"
)

col2.metric(
    "Physics Remaining Time",
    f"{physics_time:.2f} min"
)

col3.metric(
    "AI Remaining Time",
    f"{ai_time:.2f} min"
)

# ==================================================
# 22. BATTERY WARNING SYSTEM
# ==================================================

st.subheader("Battery Health Monitoring")

if soc <= RESERVE_SOC:

    st.error(
        "CRITICAL BATTERY: Reserve limit reached. "
        "Takeoff and flight movements are blocked. "
        "Land the drone if airborne."
    )

elif soc <= LOW_BATTERY_SOC:

    st.warning(
        "LOW BATTERY: Battery level is at or below 30%. "
        "Prepare to land."
    )

else:

    st.success("Battery status: Normal")

st.progress(
    int(max(0, min(100, soc)))
)

# ==================================================
# 23. AI VS PHYSICS COMPARISON
# ==================================================

st.subheader("AI vs Physics Prediction")

difference = abs(physics_time - ai_time)

c1, c2 = st.columns(2)

c1.metric(
    "Prediction Difference",
    f"{difference:.2f} min"
)

c2.metric(
    "Total Power Consumption",
    f"{total_power:.2f} W"
)

comparison = pd.DataFrame({

    "Method": [
        "Physics Model",
        "AI Model"
    ],

    "Remaining Flight Time (min)": [
        physics_time,
        ai_time
    ]

})

fig_compare = go.Figure()

fig_compare.add_trace(
    go.Bar(
        x=comparison["Method"],
        y=comparison["Remaining Flight Time (min)"],
        text=comparison[
            "Remaining Flight Time (min)"
        ].round(2),
        textposition="auto"
    )
)

fig_compare.update_layout(
    title="Remaining Flight Time Comparison",
    xaxis_title="Prediction Method",
    yaxis_title="Remaining Flight Time (minutes)",
    height=400
)

st.plotly_chart(
    fig_compare,
    use_container_width=True
)

# ==================================================
# 24. FLIGHT CONTROLS
# ==================================================

st.divider()

st.subheader("Virtual Drone Flight Controls")

b1, b2, b3, b4, b5 = st.columns(5)

b1.button(
    "Takeoff",
    on_click=takeoff,
    args=(total_power, effective_energy),
    use_container_width=True
)

b2.button(
    "Hover",
    on_click=hover,
    args=(total_power, effective_energy),
    use_container_width=True
)

b3.button(
    "Move Forward",
    on_click=forward,
    args=(total_power, effective_energy),
    use_container_width=True
)

b4.button(
    "Land",
    on_click=land,
    args=(total_power, effective_energy),
    use_container_width=True
)

b5.button(
    "Reset",
    on_click=reset_simulator,
    use_container_width=True
)

st.write(
    "Flight Status:",
    st.session_state.flight_status
)

# ==================================================
# 25. 3D VIRTUAL DRONE
# ==================================================

st.subheader("3D Virtual Drone Position")

x = st.session_state.drone_x
y = st.session_state.drone_y
z = st.session_state.drone_z

fig3d = go.Figure()

fig3d.add_trace(
    go.Scatter3d(
        x=[x],
        y=[y],
        z=[z],
        mode="markers",
        marker=dict(size=14, color="red"),
        name="Drone Body"
    )
)

fig3d.add_trace(
    go.Scatter3d(
        x=[x - 0.5, x + 0.5],
        y=[y, y],
        z=[z, z],
        mode="lines",
        line=dict(width=8, color="blue"),
        name="Horizontal Arm"
    )
)

fig3d.add_trace(
    go.Scatter3d(
        x=[x, x],
        y=[y - 0.5, y + 0.5],
        z=[z, z],
        mode="lines",
        line=dict(width=8, color="blue"),
        name="Vertical Arm"
    )
)

fig3d.update_layout(
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5])
    ),
    height=500
)

st.plotly_chart(
    fig3d,
    use_container_width=True
)

# ==================================================
# 26. FLIGHT HISTORY AND PERFORMANCE REPORT
# ==================================================

st.divider()

st.subheader("Flight History and Performance Report")

if st.session_state.flight_log:

    history_df = pd.DataFrame(
        st.session_state.flight_log
    )

    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True
    )

    # Statistics

    total_operations = len(history_df)

    total_energy = history_df[
        "Energy Consumed (Wh)"
    ].sum()

    total_duration = history_df[
        "Duration (seconds)"
    ].sum()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Recorded Operations",
        total_operations
    )

    col2.metric(
        "Total Energy Used",
        f"{total_energy:.4f} Wh"
    )

    col3.metric(
        "Total Operation Time",
        f"{total_duration} seconds"
    )

    # CSV download

    csv_data = history_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Flight History CSV",
        data=csv_data,
        file_name="RUFT_Flight_History.csv",
        mime="text/csv"
    )

else:

    st.info(
        "No flight history available. "
        "Perform a flight operation to generate a report."
    )

# ==================================================
# 27. FOOTER
# ==================================================

st.divider()

st.caption(
    "RUFT Digital Twin – Software-based drone simulation "
    "using synthetic operational data. AI predictions "
    "are estimates and are not validated against real "
    "drone flight measurements."
)
