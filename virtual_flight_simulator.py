<<<<<<< HEAD
<<<<<<< HEAD
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import joblib
from datetime import datetime

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="RUFT AI Virtual Drone Simulator",
    page_icon="🚁",
    layout="wide"
)

st.title("🚁 RUFT – AI Virtual Drone Digital Twin")
st.caption(
    "Physics-based and Machine Learning Remaining Flight Time Prediction"
)

# --------------------------------------------------
# LOAD TRAINED AI MODEL
# --------------------------------------------------
MODEL_PATH = "ruft_random_forest_model.pkl"

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)

try:
    model = load_model()
except Exception as error:
    st.error(f"AI model loading failed: {error}")
    st.stop()

# --------------------------------------------------
# BATTERY SPECIFICATIONS
# --------------------------------------------------
BATTERY_CAPACITY_AH = 5
NOMINAL_VOLTAGE = 12
BATTERY_ENERGY_WH = BATTERY_CAPACITY_AH * NOMINAL_VOLTAGE

RESERVE_SOC = 20
LOW_BATTERY_SOC = 30

# --------------------------------------------------
# INITIALIZE SESSION STATE
# --------------------------------------------------
defaults = {
    "drone_x": 0.0,
    "drone_y": 0.0,
    "drone_z": 0.0,
    "flight_status": "On Ground",
    "energy_used_wh": 0.0,
    "flight_log": [],
    "flight_path": [],
    "test_battery_soc": 100,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Add the initial position once, including for an existing session.
if not st.session_state.flight_path:
    st.session_state.flight_path.append({
        "Operation": "Start",
        "X": st.session_state.drone_x,
        "Y": st.session_state.drone_y,
        "Z": st.session_state.drone_z,
        "Battery_SOC": 100.0,
    })

# --------------------------------------------------
# POWER AND TEMPERATURE CALCULATIONS
# --------------------------------------------------
def calculate_power(payload, wind):
    base_power = 75
    payload_power = 20 * payload
    wind_power = 0.5 * wind ** 2
    return base_power + payload_power + wind_power


def get_capacity_factor(temp):
    if temp < 15:
        return 0.80
    elif temp > 40:
        return 0.95
    return 1.0


def get_battery_soc(effective_energy):
    if effective_energy <= 0:
        return 0.0

    soc = 100 - (
        st.session_state.energy_used_wh / effective_energy * 100
    )
    return max(0.0, min(100.0, soc))


# --------------------------------------------------
# FLIGHT HISTORY AND PATH RECORDING
# --------------------------------------------------
def record_operation(operation, duration, power, energy,
                     battery_before, battery_after):
    now = datetime.now()

    st.session_state.flight_log.append({
        "Date": now.strftime("%Y-%m-%d"),
        "Time": now.strftime("%H:%M:%S"),
        "Operation": operation,
        "Duration_sec": round(float(duration), 2),
        "Power_W": round(float(power), 2),
        "Energy_Consumed_Wh": round(float(energy), 4),
        "Battery_Before_pct": round(float(battery_before), 2),
        "Battery_After_pct": round(float(battery_after), 2),
        "X_m": round(float(st.session_state.drone_x), 2),
        "Y_m": round(float(st.session_state.drone_y), 2),
        "Altitude_m": round(float(st.session_state.drone_z), 2),
    })


def record_position(operation, effective_energy):
    st.session_state.flight_path.append({
        "Operation": operation,
        "X": float(st.session_state.drone_x),
        "Y": float(st.session_state.drone_y),
        "Z": float(st.session_state.drone_z),
        "Battery_SOC": get_battery_soc(effective_energy),
    })


def consume_energy(operation, duration, power, effective_energy):
    battery_before = get_battery_soc(effective_energy)
    energy = power * duration / 3600
    st.session_state.energy_used_wh += energy
    battery_after = get_battery_soc(effective_energy)

    record_operation(
        operation,
        duration,
        power,
        energy,
        battery_before,
        battery_after,
    )
    return energy


# --------------------------------------------------
# BATTERY TEST CONTROL
# --------------------------------------------------
def set_test_battery(effective_energy):
    target_soc = st.session_state.test_battery_soc
    battery_before = get_battery_soc(effective_energy)

    st.session_state.energy_used_wh = (
        effective_energy * (100 - target_soc) / 100
    )

    battery_after = get_battery_soc(effective_energy)

    record_operation(
        "Battery Test",
        0,
        0,
        0,
        battery_before,
        battery_after,
    )
    record_position("Battery Test", effective_energy)


# --------------------------------------------------
# FLIGHT OPERATIONS
# --------------------------------------------------
def takeoff(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z > 0:
        return

    consume_energy("Takeoff", 5, power, effective_energy)
    st.session_state.drone_z = 2
    st.session_state.flight_status = "Flying"
    record_position("Takeoff", effective_energy)


def hover(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Hover", 10, power, effective_energy)
    st.session_state.flight_status = "Hovering"
    record_position("Hover", effective_energy)


def forward(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Forward", 10, power, effective_energy)
    st.session_state.drone_x += 1
    st.session_state.flight_status = "Moving Forward"
    record_position("Forward", effective_energy)


def land(power, effective_energy):
    if st.session_state.drone_z <= 0:
        return

    # Landing remains available even at reserve battery.
    consume_energy("Land", 5, power, effective_energy)
    st.session_state.drone_z = 0
    st.session_state.flight_status = "Landed"
    record_position("Land", effective_energy)


# --------------------------------------------------
# RESET SIMULATOR
# --------------------------------------------------
def reset_simulator():
    st.session_state.drone_x = 0.0
    st.session_state.drone_y = 0.0
    st.session_state.drone_z = 0.0
    st.session_state.flight_status = "On Ground"
    st.session_state.energy_used_wh = 0.0
    st.session_state.flight_log = []
    st.session_state.flight_path = [{
        "Operation": "Start",
        "X": 0.0,
        "Y": 0.0,
        "Z": 0.0,
        "Battery_SOC": 100.0,
    }]
    st.session_state.test_battery_soc = 100


# --------------------------------------------------
# SIDEBAR: FLIGHT CONDITIONS
# --------------------------------------------------
st.sidebar.title("Flight Conditions")

payload = st.sidebar.slider(
    "Payload (kg)",
    min_value=0.0,
    max_value=2.0,
    value=0.5,
    step=0.1,
)

wind = st.sidebar.slider(
    "Wind Speed (m/s)",
    min_value=0.0,
    max_value=15.0,
    value=2.0,
    step=0.5,
)

temp = st.sidebar.slider(
    "Temperature (°C)",
    min_value=-10,
    max_value=50,
    value=25,
)

capacity_factor = get_capacity_factor(temp)
effective_energy = BATTERY_ENERGY_WH * capacity_factor
total_power = calculate_power(payload, wind)

# --------------------------------------------------
# SIDEBAR: BATTERY TESTING
# --------------------------------------------------
st.sidebar.divider()
st.sidebar.subheader("Battery Testing")

st.sidebar.slider(
    "Set Test Battery Level (%)",
    min_value=0,
    max_value=100,
    value=100,
    step=1,
    key="test_battery_soc",
)

st.sidebar.button(
    "Apply Test Battery Level",
    on_click=set_test_battery,
    args=(effective_energy,),
    use_container_width=True,
)

# --------------------------------------------------
# CURRENT BATTERY AND PREDICTIONS
# --------------------------------------------------
soc = get_battery_soc(effective_energy)

remaining_energy = max(
    0,
    effective_energy * (soc - RESERVE_SOC) / 100,
)
physics_time = remaining_energy / total_power * 60

ai_input = pd.DataFrame(
    [[soc, payload, wind, temp]],
    columns=[
        "Battery_SOC",
        "Payload_kg",
        "Wind_Speed",
        "Temperature_C",
    ],
)

try:
    ai_time = float(model.predict(ai_input)[0])
    ai_time = max(0.0, ai_time)
except Exception as error:
    st.error(f"AI prediction failed: {error}")
    st.stop()

# Enforce the reserve limit for the displayed AI estimate too.
if soc <= RESERVE_SOC:
    ai_time = 0.0

# --------------------------------------------------
# MAIN DASHBOARD METRICS
# --------------------------------------------------
st.subheader("Flight Prediction Dashboard")

col1, col2, col3 = st.columns(3)
col1.metric("Battery Level", f"{soc:.2f}%")
col2.metric("Physics Remaining Time", f"{physics_time:.2f} min")
col3.metric("AI Remaining Time", f"{ai_time:.2f} min")

# --------------------------------------------------
# BATTERY WARNING SYSTEM
# --------------------------------------------------
st.subheader("Battery Health Monitoring")

if soc <= RESERVE_SOC:
    st.error(
        "CRITICAL BATTERY: Reserve limit reached. "
        "Takeoff and flight movements are blocked. "
        "Land the drone if it is airborne."
    )
elif soc <= LOW_BATTERY_SOC:
    st.warning(
        "LOW BATTERY: Battery level is at or below 30%. "
        "Prepare to land the drone."
    )
else:
    st.success("Battery status: Normal")

st.progress(int(max(0, min(100, soc))))

# --------------------------------------------------
# AI AND PHYSICS COMPARISON
# --------------------------------------------------
st.subheader("AI vs Physics Prediction")

difference = abs(physics_time - ai_time)
c1, c2 = st.columns(2)
c1.metric("Prediction Difference", f"{difference:.2f} min")
c2.metric("Total Power Consumption", f"{total_power:.2f} W")

comparison = pd.DataFrame({
    "Method": ["Physics Model", "AI Model"],
    "Remaining Flight Time (min)": [physics_time, ai_time],
})

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    x=comparison["Method"],
    y=comparison["Remaining Flight Time (min)"],
    text=comparison["Remaining Flight Time (min)"].round(2),
    textposition="auto",
))
fig_compare.update_layout(
    title="Remaining Flight Time Comparison",
    xaxis_title="Prediction Method",
    yaxis_title="Remaining Flight Time (minutes)",
    height=400,
)
st.plotly_chart(fig_compare, use_container_width=True)

# --------------------------------------------------
# FLIGHT CONTROLS
# --------------------------------------------------
st.divider()
st.subheader("Virtual Drone Flight Controls")

b1, b2, b3, b4, b5 = st.columns(5)

b1.button(
    "Takeoff",
    on_click=takeoff,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b2.button(
    "Hover",
    on_click=hover,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b3.button(
    "Move Forward",
    on_click=forward,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b4.button(
    "Land",
    on_click=land,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b5.button(
    "Reset",
    on_click=reset_simulator,
    use_container_width=True,
)

st.write("Flight Status:", st.session_state.flight_status)

# --------------------------------------------------
# 3D VIRTUAL DRONE CURRENT POSITION
# --------------------------------------------------
st.subheader("3D Virtual Drone Position")

x = st.session_state.drone_x
y = st.session_state.drone_y
z = st.session_state.drone_z

fig3d = go.Figure()
fig3d.add_trace(go.Scatter3d(
    x=[x],
    y=[y],
    z=[z],
    mode="markers",
    marker=dict(size=14, color="red"),
    name="Drone Body",
))
fig3d.add_trace(go.Scatter3d(
    x=[x - 0.5, x + 0.5],
    y=[y, y],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Horizontal Arm",
))
fig3d.add_trace(go.Scatter3d(
    x=[x, x],
    y=[y - 0.5, y + 0.5],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Vertical Arm",
))
fig3d.update_layout(
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig3d, use_container_width=True)

# --------------------------------------------------
# STAGE 8.1: BATTERY DISCHARGE ANALYTICS
# --------------------------------------------------
st.divider()
st.header("Stage 8 – Flight Analytics and Visualization")

st.subheader("1. Battery Discharge Analysis")

battery_points = [{
    "Step": "Initial",
    "Battery Level (%)": 100.0,
}]

for index, entry in enumerate(st.session_state.flight_log, start=1):
    battery_points.append({
        "Step": f'{index}. {entry["Operation"]}',
        "Battery Level (%)": entry["Battery_After_pct"],
    })

battery_df = pd.DataFrame(battery_points)

fig_battery = go.Figure()
fig_battery.add_trace(go.Scatter(
    x=battery_df["Step"],
    y=battery_df["Battery Level (%)"],
    mode="lines+markers+text",
    text=battery_df["Battery Level (%)"].map(
        lambda value: f"{value:.2f}%"
    ),
    textposition="top center",
    name="Battery SOC",
))
fig_battery.update_layout(
    title="Battery Percentage During Flight Operations",
    xaxis_title="Flight Operation",
    yaxis_title="Battery Level (%)",
    yaxis=dict(range=[0, 105]),
    height=420,
)
st.plotly_chart(fig_battery, use_container_width=True)

# --------------------------------------------------
# STAGE 8.2: 3D FLIGHT PATH
# --------------------------------------------------
st.subheader("2. 3D Flight Path Visualization")

path_df = pd.DataFrame(st.session_state.flight_path)

fig_path = go.Figure()
fig_path.add_trace(go.Scatter3d(
    x=path_df["X"],
    y=path_df["Y"],
    z=path_df["Z"],
    mode="lines+markers+text",
    text=path_df["Operation"],
    textposition="top center",
    marker=dict(
        size=6,
        color=list(range(len(path_df))),
        colorscale="Viridis",
        showscale=True,
        colorbar=dict(title="Step"),
    ),
    line=dict(width=5),
    name="Flight Path",
))
fig_path.update_layout(
    title="Simulated Drone Flight Trajectory",
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig_path, use_container_width=True)

# --------------------------------------------------
# STAGE 8.3: OPERATION-WISE ENERGY ANALYSIS
# --------------------------------------------------
st.subheader("3. Operation-wise Energy Consumption")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    energy_df = (
        history_df[history_df["Operation"] != "Battery Test"]
        .groupby("Operation", as_index=False)["Energy_Consumed_Wh"]
        .sum()
    )

    if not energy_df.empty:
        fig_energy = go.Figure()
        fig_energy.add_trace(go.Bar(
            x=energy_df["Operation"],
            y=energy_df["Energy_Consumed_Wh"],
            text=energy_df["Energy_Consumed_Wh"].map(
                lambda value: f"{value:.4f} Wh"
            ),
            textposition="auto",
        ))
        fig_energy.update_layout(
            title="Energy Consumed by Each Flight Operation",
            xaxis_title="Operation",
            yaxis_title="Energy Consumed (Wh)",
            height=420,
        )
        st.plotly_chart(fig_energy, use_container_width=True)
    else:
        st.info("Complete a flight operation to display energy analytics.")
else:
    st.info("Complete a flight operation to display energy analytics.")

# --------------------------------------------------
# STAGE 7: STRUCTURED FLIGHT HISTORY
# --------------------------------------------------
st.subheader("Flight Operation History")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)

    st.dataframe(history_df, use_container_width=True)

    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Flight Operations", str(total_operations))
    m2.metric("Total Energy Used", f"{total_energy:.4f} Wh")
    m3.metric("Total Operation Time", f"{total_duration:.0f} sec")

    csv_data = history_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Flight History CSV",
        data=csv_data,
        file_name="RUFT_Flight_History.csv",
        mime="text/csv",
        use_container_width=True,
    )
else:
    st.info("No flight operations recorded yet.")

# --------------------------------------------------
# STAGE 8.4: DOWNLOADABLE FLIGHT PERFORMANCE REPORT
# --------------------------------------------------
st.subheader("4. Flight Performance Report")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    report_text = f"""RUFT – AI VIRTUAL DRONE DIGITAL TWIN
FLIGHT PERFORMANCE REPORT
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

SIMULATION CONDITIONS
Payload: {payload:.1f} kg
Wind speed: {wind:.1f} m/s
Temperature: {temp} °C
Estimated total power: {total_power:.2f} W

FLIGHT PERFORMANCE
Flight status: {st.session_state.flight_status}
Number of flight operations: {total_operations}
Total operation duration: {total_duration:.0f} seconds
Total energy consumed: {total_energy:.4f} Wh
Current battery level: {soc:.2f}%
Physics remaining flight time: {physics_time:.2f} minutes
AI remaining flight time: {ai_time:.2f} minutes

NOTE
This is a software-based simulation using synthetic operational data.
AI predictions are estimates and are not validated against real drone
flight measurements.
"""

    st.text_area(
        "Report Preview",
        report_text,
        height=300,
    )

    st.download_button(
        "Download Flight Performance Report",
        data=report_text,
        file_name="RUFT_Flight_Performance_Report.txt",
        mime="text/plain",
        use_container_width=True,
    )
else:
    st.info(
        "Complete at least one flight operation to generate "
        "the flight performance report."
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.divider()
st.caption(
    "RUFT Digital Twin – Software-based drone simulation using "
    "synthetic operational data. AI predictions are estimates "
    "and are not validated against real drone flight measurements."
)
=======
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import joblib
from datetime import datetime

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="RUFT AI Virtual Drone Simulator",
    page_icon="🚁",
    layout="wide"
)

st.title("🚁 RUFT – AI Virtual Drone Digital Twin")
st.caption(
    "Physics-based and Machine Learning Remaining Flight Time Prediction"
)

# --------------------------------------------------
# LOAD TRAINED AI MODEL
# --------------------------------------------------
MODEL_PATH = "ruft_random_forest_model.pkl"

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)

try:
    model = load_model()
except Exception as error:
    st.error(f"AI model loading failed: {error}")
    st.stop()

# --------------------------------------------------
# BATTERY SPECIFICATIONS
# --------------------------------------------------
BATTERY_CAPACITY_AH = 5
NOMINAL_VOLTAGE = 12
BATTERY_ENERGY_WH = BATTERY_CAPACITY_AH * NOMINAL_VOLTAGE

RESERVE_SOC = 20
LOW_BATTERY_SOC = 30

# --------------------------------------------------
# INITIALIZE SESSION STATE
# --------------------------------------------------
defaults = {
    "drone_x": 0.0,
    "drone_y": 0.0,
    "drone_z": 0.0,
    "flight_status": "On Ground",
    "energy_used_wh": 0.0,
    "flight_log": [],
    "flight_path": [],
    "test_battery_soc": 100,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Add the initial position once, including for an existing session.
if not st.session_state.flight_path:
    st.session_state.flight_path.append({
        "Operation": "Start",
        "X": st.session_state.drone_x,
        "Y": st.session_state.drone_y,
        "Z": st.session_state.drone_z,
        "Battery_SOC": 100.0,
    })

# --------------------------------------------------
# POWER AND TEMPERATURE CALCULATIONS
# --------------------------------------------------
def calculate_power(payload, wind):
    base_power = 75
    payload_power = 20 * payload
    wind_power = 0.5 * wind ** 2
    return base_power + payload_power + wind_power


def get_capacity_factor(temp):
    if temp < 15:
        return 0.80
    elif temp > 40:
        return 0.95
    return 1.0


def get_battery_soc(effective_energy):
    if effective_energy <= 0:
        return 0.0

    soc = 100 - (
        st.session_state.energy_used_wh / effective_energy * 100
    )
    return max(0.0, min(100.0, soc))


# --------------------------------------------------
# FLIGHT HISTORY AND PATH RECORDING
# --------------------------------------------------
def record_operation(operation, duration, power, energy,
                     battery_before, battery_after):
    now = datetime.now()

    st.session_state.flight_log.append({
        "Date": now.strftime("%Y-%m-%d"),
        "Time": now.strftime("%H:%M:%S"),
        "Operation": operation,
        "Duration_sec": round(float(duration), 2),
        "Power_W": round(float(power), 2),
        "Energy_Consumed_Wh": round(float(energy), 4),
        "Battery_Before_pct": round(float(battery_before), 2),
        "Battery_After_pct": round(float(battery_after), 2),
        "X_m": round(float(st.session_state.drone_x), 2),
        "Y_m": round(float(st.session_state.drone_y), 2),
        "Altitude_m": round(float(st.session_state.drone_z), 2),
    })


def record_position(operation, effective_energy):
    st.session_state.flight_path.append({
        "Operation": operation,
        "X": float(st.session_state.drone_x),
        "Y": float(st.session_state.drone_y),
        "Z": float(st.session_state.drone_z),
        "Battery_SOC": get_battery_soc(effective_energy),
    })


def consume_energy(operation, duration, power, effective_energy):
    battery_before = get_battery_soc(effective_energy)
    energy = power * duration / 3600
    st.session_state.energy_used_wh += energy
    battery_after = get_battery_soc(effective_energy)

    record_operation(
        operation,
        duration,
        power,
        energy,
        battery_before,
        battery_after,
    )
    return energy


# --------------------------------------------------
# BATTERY TEST CONTROL
# --------------------------------------------------
def set_test_battery(effective_energy):
    target_soc = st.session_state.test_battery_soc
    battery_before = get_battery_soc(effective_energy)

    st.session_state.energy_used_wh = (
        effective_energy * (100 - target_soc) / 100
    )

    battery_after = get_battery_soc(effective_energy)

    record_operation(
        "Battery Test",
        0,
        0,
        0,
        battery_before,
        battery_after,
    )
    record_position("Battery Test", effective_energy)


# --------------------------------------------------
# FLIGHT OPERATIONS
# --------------------------------------------------
def takeoff(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z > 0:
        return

    consume_energy("Takeoff", 5, power, effective_energy)
    st.session_state.drone_z = 2
    st.session_state.flight_status = "Flying"
    record_position("Takeoff", effective_energy)


def hover(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Hover", 10, power, effective_energy)
    st.session_state.flight_status = "Hovering"
    record_position("Hover", effective_energy)


def forward(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Forward", 10, power, effective_energy)
    st.session_state.drone_x += 1
    st.session_state.flight_status = "Moving Forward"
    record_position("Forward", effective_energy)


def land(power, effective_energy):
    if st.session_state.drone_z <= 0:
        return

    # Landing remains available even at reserve battery.
    consume_energy("Land", 5, power, effective_energy)
    st.session_state.drone_z = 0
    st.session_state.flight_status = "Landed"
    record_position("Land", effective_energy)


# --------------------------------------------------
# RESET SIMULATOR
# --------------------------------------------------
def reset_simulator():
    st.session_state.drone_x = 0.0
    st.session_state.drone_y = 0.0
    st.session_state.drone_z = 0.0
    st.session_state.flight_status = "On Ground"
    st.session_state.energy_used_wh = 0.0
    st.session_state.flight_log = []
    st.session_state.flight_path = [{
        "Operation": "Start",
        "X": 0.0,
        "Y": 0.0,
        "Z": 0.0,
        "Battery_SOC": 100.0,
    }]
    st.session_state.test_battery_soc = 100


# --------------------------------------------------
# SIDEBAR: FLIGHT CONDITIONS
# --------------------------------------------------
st.sidebar.title("Flight Conditions")

payload = st.sidebar.slider(
    "Payload (kg)",
    min_value=0.0,
    max_value=2.0,
    value=0.5,
    step=0.1,
)

wind = st.sidebar.slider(
    "Wind Speed (m/s)",
    min_value=0.0,
    max_value=15.0,
    value=2.0,
    step=0.5,
)

temp = st.sidebar.slider(
    "Temperature (°C)",
    min_value=-10,
    max_value=50,
    value=25,
)

capacity_factor = get_capacity_factor(temp)
effective_energy = BATTERY_ENERGY_WH * capacity_factor
total_power = calculate_power(payload, wind)

# --------------------------------------------------
# SIDEBAR: BATTERY TESTING
# --------------------------------------------------
st.sidebar.divider()
st.sidebar.subheader("Battery Testing")

st.sidebar.slider(
    "Set Test Battery Level (%)",
    min_value=0,
    max_value=100,
    value=100,
    step=1,
    key="test_battery_soc",
)

st.sidebar.button(
    "Apply Test Battery Level",
    on_click=set_test_battery,
    args=(effective_energy,),
    use_container_width=True,
)

# --------------------------------------------------
# CURRENT BATTERY AND PREDICTIONS
# --------------------------------------------------
soc = get_battery_soc(effective_energy)

remaining_energy = max(
    0,
    effective_energy * (soc - RESERVE_SOC) / 100,
)
physics_time = remaining_energy / total_power * 60

ai_input = pd.DataFrame(
    [[soc, payload, wind, temp]],
    columns=[
        "Battery_SOC",
        "Payload_kg",
        "Wind_Speed",
        "Temperature_C",
    ],
)

try:
    ai_time = float(model.predict(ai_input)[0])
    ai_time = max(0.0, ai_time)
except Exception as error:
    st.error(f"AI prediction failed: {error}")
    st.stop()

# Enforce the reserve limit for the displayed AI estimate too.
if soc <= RESERVE_SOC:
    ai_time = 0.0

# --------------------------------------------------
# MAIN DASHBOARD METRICS
# --------------------------------------------------
st.subheader("Flight Prediction Dashboard")

col1, col2, col3 = st.columns(3)
col1.metric("Battery Level", f"{soc:.2f}%")
col2.metric("Physics Remaining Time", f"{physics_time:.2f} min")
col3.metric("AI Remaining Time", f"{ai_time:.2f} min")

# --------------------------------------------------
# BATTERY WARNING SYSTEM
# --------------------------------------------------
st.subheader("Battery Health Monitoring")

if soc <= RESERVE_SOC:
    st.error(
        "CRITICAL BATTERY: Reserve limit reached. "
        "Takeoff and flight movements are blocked. "
        "Land the drone if it is airborne."
    )
elif soc <= LOW_BATTERY_SOC:
    st.warning(
        "LOW BATTERY: Battery level is at or below 30%. "
        "Prepare to land the drone."
    )
else:
    st.success("Battery status: Normal")

st.progress(int(max(0, min(100, soc))))

# --------------------------------------------------
# AI AND PHYSICS COMPARISON
# --------------------------------------------------
st.subheader("AI vs Physics Prediction")

difference = abs(physics_time - ai_time)
c1, c2 = st.columns(2)
c1.metric("Prediction Difference", f"{difference:.2f} min")
c2.metric("Total Power Consumption", f"{total_power:.2f} W")

comparison = pd.DataFrame({
    "Method": ["Physics Model", "AI Model"],
    "Remaining Flight Time (min)": [physics_time, ai_time],
})

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    x=comparison["Method"],
    y=comparison["Remaining Flight Time (min)"],
    text=comparison["Remaining Flight Time (min)"].round(2),
    textposition="auto",
))
fig_compare.update_layout(
    title="Remaining Flight Time Comparison",
    xaxis_title="Prediction Method",
    yaxis_title="Remaining Flight Time (minutes)",
    height=400,
)
st.plotly_chart(fig_compare, use_container_width=True)

# --------------------------------------------------
# FLIGHT CONTROLS
# --------------------------------------------------
st.divider()
st.subheader("Virtual Drone Flight Controls")

b1, b2, b3, b4, b5 = st.columns(5)

b1.button(
    "Takeoff",
    on_click=takeoff,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b2.button(
    "Hover",
    on_click=hover,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b3.button(
    "Move Forward",
    on_click=forward,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b4.button(
    "Land",
    on_click=land,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b5.button(
    "Reset",
    on_click=reset_simulator,
    use_container_width=True,
)

st.write("Flight Status:", st.session_state.flight_status)

# --------------------------------------------------
# 3D VIRTUAL DRONE CURRENT POSITION
# --------------------------------------------------
st.subheader("3D Virtual Drone Position")

x = st.session_state.drone_x
y = st.session_state.drone_y
z = st.session_state.drone_z

fig3d = go.Figure()
fig3d.add_trace(go.Scatter3d(
    x=[x],
    y=[y],
    z=[z],
    mode="markers",
    marker=dict(size=14, color="red"),
    name="Drone Body",
))
fig3d.add_trace(go.Scatter3d(
    x=[x - 0.5, x + 0.5],
    y=[y, y],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Horizontal Arm",
))
fig3d.add_trace(go.Scatter3d(
    x=[x, x],
    y=[y - 0.5, y + 0.5],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Vertical Arm",
))
fig3d.update_layout(
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig3d, use_container_width=True)

# --------------------------------------------------
# STAGE 8.1: BATTERY DISCHARGE ANALYTICS
# --------------------------------------------------
st.divider()
st.header("Stage 8 – Flight Analytics and Visualization")

st.subheader("1. Battery Discharge Analysis")

battery_points = [{
    "Step": "Initial",
    "Battery Level (%)": 100.0,
}]

for index, entry in enumerate(st.session_state.flight_log, start=1):
    battery_points.append({
        "Step": f'{index}. {entry["Operation"]}',
        "Battery Level (%)": entry["Battery_After_pct"],
    })

battery_df = pd.DataFrame(battery_points)

fig_battery = go.Figure()
fig_battery.add_trace(go.Scatter(
    x=battery_df["Step"],
    y=battery_df["Battery Level (%)"],
    mode="lines+markers+text",
    text=battery_df["Battery Level (%)"].map(
        lambda value: f"{value:.2f}%"
    ),
    textposition="top center",
    name="Battery SOC",
))
fig_battery.update_layout(
    title="Battery Percentage During Flight Operations",
    xaxis_title="Flight Operation",
    yaxis_title="Battery Level (%)",
    yaxis=dict(range=[0, 105]),
    height=420,
)
st.plotly_chart(fig_battery, use_container_width=True)

# --------------------------------------------------
# STAGE 8.2: 3D FLIGHT PATH
# --------------------------------------------------
st.subheader("2. 3D Flight Path Visualization")

path_df = pd.DataFrame(st.session_state.flight_path)

fig_path = go.Figure()
fig_path.add_trace(go.Scatter3d(
    x=path_df["X"],
    y=path_df["Y"],
    z=path_df["Z"],
    mode="lines+markers+text",
    text=path_df["Operation"],
    textposition="top center",
    marker=dict(
        size=6,
        color=list(range(len(path_df))),
        colorscale="Viridis",
        showscale=True,
        colorbar=dict(title="Step"),
    ),
    line=dict(width=5),
    name="Flight Path",
))
fig_path.update_layout(
    title="Simulated Drone Flight Trajectory",
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig_path, use_container_width=True)

# --------------------------------------------------
# STAGE 8.3: OPERATION-WISE ENERGY ANALYSIS
# --------------------------------------------------
st.subheader("3. Operation-wise Energy Consumption")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    energy_df = (
        history_df[history_df["Operation"] != "Battery Test"]
        .groupby("Operation", as_index=False)["Energy_Consumed_Wh"]
        .sum()
    )

    if not energy_df.empty:
        fig_energy = go.Figure()
        fig_energy.add_trace(go.Bar(
            x=energy_df["Operation"],
            y=energy_df["Energy_Consumed_Wh"],
            text=energy_df["Energy_Consumed_Wh"].map(
                lambda value: f"{value:.4f} Wh"
            ),
            textposition="auto",
        ))
        fig_energy.update_layout(
            title="Energy Consumed by Each Flight Operation",
            xaxis_title="Operation",
            yaxis_title="Energy Consumed (Wh)",
            height=420,
        )
        st.plotly_chart(fig_energy, use_container_width=True)
    else:
        st.info("Complete a flight operation to display energy analytics.")
else:
    st.info("Complete a flight operation to display energy analytics.")

# --------------------------------------------------
# STAGE 7: STRUCTURED FLIGHT HISTORY
# --------------------------------------------------
st.subheader("Flight Operation History")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)

    st.dataframe(history_df, use_container_width=True)

    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Flight Operations", str(total_operations))
    m2.metric("Total Energy Used", f"{total_energy:.4f} Wh")
    m3.metric("Total Operation Time", f"{total_duration:.0f} sec")

    csv_data = history_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Flight History CSV",
        data=csv_data,
        file_name="RUFT_Flight_History.csv",
        mime="text/csv",
        use_container_width=True,
    )
else:
    st.info("No flight operations recorded yet.")

# --------------------------------------------------
# STAGE 8.4: DOWNLOADABLE FLIGHT PERFORMANCE REPORT
# --------------------------------------------------
st.subheader("4. Flight Performance Report")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    report_text = f"""RUFT – AI VIRTUAL DRONE DIGITAL TWIN
FLIGHT PERFORMANCE REPORT
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

SIMULATION CONDITIONS
Payload: {payload:.1f} kg
Wind speed: {wind:.1f} m/s
Temperature: {temp} °C
Estimated total power: {total_power:.2f} W

FLIGHT PERFORMANCE
Flight status: {st.session_state.flight_status}
Number of flight operations: {total_operations}
Total operation duration: {total_duration:.0f} seconds
Total energy consumed: {total_energy:.4f} Wh
Current battery level: {soc:.2f}%
Physics remaining flight time: {physics_time:.2f} minutes
AI remaining flight time: {ai_time:.2f} minutes

NOTE
This is a software-based simulation using synthetic operational data.
AI predictions are estimates and are not validated against real drone
flight measurements.
"""

    st.text_area(
        "Report Preview",
        report_text,
        height=300,
    )

    st.download_button(
        "Download Flight Performance Report",
        data=report_text,
        file_name="RUFT_Flight_Performance_Report.txt",
        mime="text/plain",
        use_container_width=True,
    )
else:
    st.info(
        "Complete at least one flight operation to generate "
        "the flight performance report."
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.divider()
st.caption(
    "RUFT Digital Twin – Software-based drone simulation using "
    "synthetic operational data. AI predictions are estimates "
    "and are not validated against real drone flight measurements."
)
>>>>>>> 3b725036830f95d2d220b4b38755ece07ed01ebd
=======
<<<<<<< HEAD
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import joblib
from datetime import datetime

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="RUFT AI Virtual Drone Simulator",
    page_icon="🚁",
    layout="wide"
)

st.title("🚁 RUFT – AI Virtual Drone Digital Twin")
st.caption(
    "Physics-based and Machine Learning Remaining Flight Time Prediction"
)

# --------------------------------------------------
# LOAD TRAINED AI MODEL
# --------------------------------------------------
MODEL_PATH = "ruft_random_forest_model.pkl"

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)

try:
    model = load_model()
except Exception as error:
    st.error(f"AI model loading failed: {error}")
    st.stop()

# --------------------------------------------------
# BATTERY SPECIFICATIONS
# --------------------------------------------------
BATTERY_CAPACITY_AH = 5
NOMINAL_VOLTAGE = 12
BATTERY_ENERGY_WH = BATTERY_CAPACITY_AH * NOMINAL_VOLTAGE

RESERVE_SOC = 20
LOW_BATTERY_SOC = 30

# --------------------------------------------------
# INITIALIZE SESSION STATE
# --------------------------------------------------
defaults = {
    "drone_x": 0.0,
    "drone_y": 0.0,
    "drone_z": 0.0,
    "flight_status": "On Ground",
    "energy_used_wh": 0.0,
    "flight_log": [],
    "flight_path": [],
    "test_battery_soc": 100,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Add the initial position once, including for an existing session.
if not st.session_state.flight_path:
    st.session_state.flight_path.append({
        "Operation": "Start",
        "X": st.session_state.drone_x,
        "Y": st.session_state.drone_y,
        "Z": st.session_state.drone_z,
        "Battery_SOC": 100.0,
    })

# --------------------------------------------------
# POWER AND TEMPERATURE CALCULATIONS
# --------------------------------------------------
def calculate_power(payload, wind):
    base_power = 75
    payload_power = 20 * payload
    wind_power = 0.5 * wind ** 2
    return base_power + payload_power + wind_power


def get_capacity_factor(temp):
    if temp < 15:
        return 0.80
    elif temp > 40:
        return 0.95
    return 1.0


def get_battery_soc(effective_energy):
    if effective_energy <= 0:
        return 0.0

    soc = 100 - (
        st.session_state.energy_used_wh / effective_energy * 100
    )
    return max(0.0, min(100.0, soc))


# --------------------------------------------------
# FLIGHT HISTORY AND PATH RECORDING
# --------------------------------------------------
def record_operation(operation, duration, power, energy,
                     battery_before, battery_after):
    now = datetime.now()

    st.session_state.flight_log.append({
        "Date": now.strftime("%Y-%m-%d"),
        "Time": now.strftime("%H:%M:%S"),
        "Operation": operation,
        "Duration_sec": round(float(duration), 2),
        "Power_W": round(float(power), 2),
        "Energy_Consumed_Wh": round(float(energy), 4),
        "Battery_Before_pct": round(float(battery_before), 2),
        "Battery_After_pct": round(float(battery_after), 2),
        "X_m": round(float(st.session_state.drone_x), 2),
        "Y_m": round(float(st.session_state.drone_y), 2),
        "Altitude_m": round(float(st.session_state.drone_z), 2),
    })


def record_position(operation, effective_energy):
    st.session_state.flight_path.append({
        "Operation": operation,
        "X": float(st.session_state.drone_x),
        "Y": float(st.session_state.drone_y),
        "Z": float(st.session_state.drone_z),
        "Battery_SOC": get_battery_soc(effective_energy),
    })


def consume_energy(operation, duration, power, effective_energy):
    battery_before = get_battery_soc(effective_energy)
    energy = power * duration / 3600
    st.session_state.energy_used_wh += energy
    battery_after = get_battery_soc(effective_energy)

    record_operation(
        operation,
        duration,
        power,
        energy,
        battery_before,
        battery_after,
    )
    return energy


# --------------------------------------------------
# BATTERY TEST CONTROL
# --------------------------------------------------
def set_test_battery(effective_energy):
    target_soc = st.session_state.test_battery_soc
    battery_before = get_battery_soc(effective_energy)

    st.session_state.energy_used_wh = (
        effective_energy * (100 - target_soc) / 100
    )

    battery_after = get_battery_soc(effective_energy)

    record_operation(
        "Battery Test",
        0,
        0,
        0,
        battery_before,
        battery_after,
    )
    record_position("Battery Test", effective_energy)


# --------------------------------------------------
# FLIGHT OPERATIONS
# --------------------------------------------------
def takeoff(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z > 0:
        return

    consume_energy("Takeoff", 5, power, effective_energy)
    st.session_state.drone_z = 2
    st.session_state.flight_status = "Flying"
    record_position("Takeoff", effective_energy)


def hover(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Hover", 10, power, effective_energy)
    st.session_state.flight_status = "Hovering"
    record_position("Hover", effective_energy)


def forward(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Forward", 10, power, effective_energy)
    st.session_state.drone_x += 1
    st.session_state.flight_status = "Moving Forward"
    record_position("Forward", effective_energy)


def land(power, effective_energy):
    if st.session_state.drone_z <= 0:
        return

    # Landing remains available even at reserve battery.
    consume_energy("Land", 5, power, effective_energy)
    st.session_state.drone_z = 0
    st.session_state.flight_status = "Landed"
    record_position("Land", effective_energy)


# --------------------------------------------------
# RESET SIMULATOR
# --------------------------------------------------
def reset_simulator():
    st.session_state.drone_x = 0.0
    st.session_state.drone_y = 0.0
    st.session_state.drone_z = 0.0
    st.session_state.flight_status = "On Ground"
    st.session_state.energy_used_wh = 0.0
    st.session_state.flight_log = []
    st.session_state.flight_path = [{
        "Operation": "Start",
        "X": 0.0,
        "Y": 0.0,
        "Z": 0.0,
        "Battery_SOC": 100.0,
    }]
    st.session_state.test_battery_soc = 100


# --------------------------------------------------
# SIDEBAR: FLIGHT CONDITIONS
# --------------------------------------------------
st.sidebar.title("Flight Conditions")

payload = st.sidebar.slider(
    "Payload (kg)",
    min_value=0.0,
    max_value=2.0,
    value=0.5,
    step=0.1,
)

wind = st.sidebar.slider(
    "Wind Speed (m/s)",
    min_value=0.0,
    max_value=15.0,
    value=2.0,
    step=0.5,
)

temp = st.sidebar.slider(
    "Temperature (°C)",
    min_value=-10,
    max_value=50,
    value=25,
)

capacity_factor = get_capacity_factor(temp)
effective_energy = BATTERY_ENERGY_WH * capacity_factor
total_power = calculate_power(payload, wind)

# --------------------------------------------------
# SIDEBAR: BATTERY TESTING
# --------------------------------------------------
st.sidebar.divider()
st.sidebar.subheader("Battery Testing")

st.sidebar.slider(
    "Set Test Battery Level (%)",
    min_value=0,
    max_value=100,
    value=100,
    step=1,
    key="test_battery_soc",
)

st.sidebar.button(
    "Apply Test Battery Level",
    on_click=set_test_battery,
    args=(effective_energy,),
    use_container_width=True,
)

# --------------------------------------------------
# CURRENT BATTERY AND PREDICTIONS
# --------------------------------------------------
soc = get_battery_soc(effective_energy)

remaining_energy = max(
    0,
    effective_energy * (soc - RESERVE_SOC) / 100,
)
physics_time = remaining_energy / total_power * 60

ai_input = pd.DataFrame(
    [[soc, payload, wind, temp]],
    columns=[
        "Battery_SOC",
        "Payload_kg",
        "Wind_Speed",
        "Temperature_C",
    ],
)

try:
    ai_time = float(model.predict(ai_input)[0])
    ai_time = max(0.0, ai_time)
except Exception as error:
    st.error(f"AI prediction failed: {error}")
    st.stop()

# Enforce the reserve limit for the displayed AI estimate too.
if soc <= RESERVE_SOC:
    ai_time = 0.0

# --------------------------------------------------
# MAIN DASHBOARD METRICS
# --------------------------------------------------
st.subheader("Flight Prediction Dashboard")

col1, col2, col3 = st.columns(3)
col1.metric("Battery Level", f"{soc:.2f}%")
col2.metric("Physics Remaining Time", f"{physics_time:.2f} min")
col3.metric("AI Remaining Time", f"{ai_time:.2f} min")

# --------------------------------------------------
# BATTERY WARNING SYSTEM
# --------------------------------------------------
st.subheader("Battery Health Monitoring")

if soc <= RESERVE_SOC:
    st.error(
        "CRITICAL BATTERY: Reserve limit reached. "
        "Takeoff and flight movements are blocked. "
        "Land the drone if it is airborne."
    )
elif soc <= LOW_BATTERY_SOC:
    st.warning(
        "LOW BATTERY: Battery level is at or below 30%. "
        "Prepare to land the drone."
    )
else:
    st.success("Battery status: Normal")

st.progress(int(max(0, min(100, soc))))

# --------------------------------------------------
# AI AND PHYSICS COMPARISON
# --------------------------------------------------
st.subheader("AI vs Physics Prediction")

difference = abs(physics_time - ai_time)
c1, c2 = st.columns(2)
c1.metric("Prediction Difference", f"{difference:.2f} min")
c2.metric("Total Power Consumption", f"{total_power:.2f} W")

comparison = pd.DataFrame({
    "Method": ["Physics Model", "AI Model"],
    "Remaining Flight Time (min)": [physics_time, ai_time],
})

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    x=comparison["Method"],
    y=comparison["Remaining Flight Time (min)"],
    text=comparison["Remaining Flight Time (min)"].round(2),
    textposition="auto",
))
fig_compare.update_layout(
    title="Remaining Flight Time Comparison",
    xaxis_title="Prediction Method",
    yaxis_title="Remaining Flight Time (minutes)",
    height=400,
)
st.plotly_chart(fig_compare, use_container_width=True)

# --------------------------------------------------
# FLIGHT CONTROLS
# --------------------------------------------------
st.divider()
st.subheader("Virtual Drone Flight Controls")

b1, b2, b3, b4, b5 = st.columns(5)

b1.button(
    "Takeoff",
    on_click=takeoff,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b2.button(
    "Hover",
    on_click=hover,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b3.button(
    "Move Forward",
    on_click=forward,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b4.button(
    "Land",
    on_click=land,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b5.button(
    "Reset",
    on_click=reset_simulator,
    use_container_width=True,
)

st.write("Flight Status:", st.session_state.flight_status)

# --------------------------------------------------
# 3D VIRTUAL DRONE CURRENT POSITION
# --------------------------------------------------
st.subheader("3D Virtual Drone Position")

x = st.session_state.drone_x
y = st.session_state.drone_y
z = st.session_state.drone_z

fig3d = go.Figure()
fig3d.add_trace(go.Scatter3d(
    x=[x],
    y=[y],
    z=[z],
    mode="markers",
    marker=dict(size=14, color="red"),
    name="Drone Body",
))
fig3d.add_trace(go.Scatter3d(
    x=[x - 0.5, x + 0.5],
    y=[y, y],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Horizontal Arm",
))
fig3d.add_trace(go.Scatter3d(
    x=[x, x],
    y=[y - 0.5, y + 0.5],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Vertical Arm",
))
fig3d.update_layout(
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig3d, use_container_width=True)

# --------------------------------------------------
# STAGE 8.1: BATTERY DISCHARGE ANALYTICS
# --------------------------------------------------
st.divider()
st.header("Stage 8 – Flight Analytics and Visualization")

st.subheader("1. Battery Discharge Analysis")

battery_points = [{
    "Step": "Initial",
    "Battery Level (%)": 100.0,
}]

for index, entry in enumerate(st.session_state.flight_log, start=1):
    battery_points.append({
        "Step": f'{index}. {entry["Operation"]}',
        "Battery Level (%)": entry["Battery_After_pct"],
    })

battery_df = pd.DataFrame(battery_points)

fig_battery = go.Figure()
fig_battery.add_trace(go.Scatter(
    x=battery_df["Step"],
    y=battery_df["Battery Level (%)"],
    mode="lines+markers+text",
    text=battery_df["Battery Level (%)"].map(
        lambda value: f"{value:.2f}%"
    ),
    textposition="top center",
    name="Battery SOC",
))
fig_battery.update_layout(
    title="Battery Percentage During Flight Operations",
    xaxis_title="Flight Operation",
    yaxis_title="Battery Level (%)",
    yaxis=dict(range=[0, 105]),
    height=420,
)
st.plotly_chart(fig_battery, use_container_width=True)

# --------------------------------------------------
# STAGE 8.2: 3D FLIGHT PATH
# --------------------------------------------------
st.subheader("2. 3D Flight Path Visualization")

path_df = pd.DataFrame(st.session_state.flight_path)

fig_path = go.Figure()
fig_path.add_trace(go.Scatter3d(
    x=path_df["X"],
    y=path_df["Y"],
    z=path_df["Z"],
    mode="lines+markers+text",
    text=path_df["Operation"],
    textposition="top center",
    marker=dict(
        size=6,
        color=list(range(len(path_df))),
        colorscale="Viridis",
        showscale=True,
        colorbar=dict(title="Step"),
    ),
    line=dict(width=5),
    name="Flight Path",
))
fig_path.update_layout(
    title="Simulated Drone Flight Trajectory",
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig_path, use_container_width=True)

# --------------------------------------------------
# STAGE 8.3: OPERATION-WISE ENERGY ANALYSIS
# --------------------------------------------------
st.subheader("3. Operation-wise Energy Consumption")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    energy_df = (
        history_df[history_df["Operation"] != "Battery Test"]
        .groupby("Operation", as_index=False)["Energy_Consumed_Wh"]
        .sum()
    )

    if not energy_df.empty:
        fig_energy = go.Figure()
        fig_energy.add_trace(go.Bar(
            x=energy_df["Operation"],
            y=energy_df["Energy_Consumed_Wh"],
            text=energy_df["Energy_Consumed_Wh"].map(
                lambda value: f"{value:.4f} Wh"
            ),
            textposition="auto",
        ))
        fig_energy.update_layout(
            title="Energy Consumed by Each Flight Operation",
            xaxis_title="Operation",
            yaxis_title="Energy Consumed (Wh)",
            height=420,
        )
        st.plotly_chart(fig_energy, use_container_width=True)
    else:
        st.info("Complete a flight operation to display energy analytics.")
else:
    st.info("Complete a flight operation to display energy analytics.")

# --------------------------------------------------
# STAGE 7: STRUCTURED FLIGHT HISTORY
# --------------------------------------------------
st.subheader("Flight Operation History")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)

    st.dataframe(history_df, use_container_width=True)

    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Flight Operations", str(total_operations))
    m2.metric("Total Energy Used", f"{total_energy:.4f} Wh")
    m3.metric("Total Operation Time", f"{total_duration:.0f} sec")

    csv_data = history_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Flight History CSV",
        data=csv_data,
        file_name="RUFT_Flight_History.csv",
        mime="text/csv",
        use_container_width=True,
    )
else:
    st.info("No flight operations recorded yet.")

# --------------------------------------------------
# STAGE 8.4: DOWNLOADABLE FLIGHT PERFORMANCE REPORT
# --------------------------------------------------
st.subheader("4. Flight Performance Report")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    report_text = f"""RUFT – AI VIRTUAL DRONE DIGITAL TWIN
FLIGHT PERFORMANCE REPORT
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

SIMULATION CONDITIONS
Payload: {payload:.1f} kg
Wind speed: {wind:.1f} m/s
Temperature: {temp} °C
Estimated total power: {total_power:.2f} W

FLIGHT PERFORMANCE
Flight status: {st.session_state.flight_status}
Number of flight operations: {total_operations}
Total operation duration: {total_duration:.0f} seconds
Total energy consumed: {total_energy:.4f} Wh
Current battery level: {soc:.2f}%
Physics remaining flight time: {physics_time:.2f} minutes
AI remaining flight time: {ai_time:.2f} minutes

NOTE
This is a software-based simulation using synthetic operational data.
AI predictions are estimates and are not validated against real drone
flight measurements.
"""

    st.text_area(
        "Report Preview",
        report_text,
        height=300,
    )

    st.download_button(
        "Download Flight Performance Report",
        data=report_text,
        file_name="RUFT_Flight_Performance_Report.txt",
        mime="text/plain",
        use_container_width=True,
    )
else:
    st.info(
        "Complete at least one flight operation to generate "
        "the flight performance report."
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.divider()
st.caption(
    "RUFT Digital Twin – Software-based drone simulation using "
    "synthetic operational data. AI predictions are estimates "
    "and are not validated against real drone flight measurements."
)
=======
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import joblib
from datetime import datetime

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="RUFT AI Virtual Drone Simulator",
    page_icon="🚁",
    layout="wide"
)

st.title("🚁 RUFT – AI Virtual Drone Digital Twin")
st.caption(
    "Physics-based and Machine Learning Remaining Flight Time Prediction"
)

# --------------------------------------------------
# LOAD TRAINED AI MODEL
# --------------------------------------------------
MODEL_PATH = "ruft_random_forest_model.pkl"

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)

try:
    model = load_model()
except Exception as error:
    st.error(f"AI model loading failed: {error}")
    st.stop()

# --------------------------------------------------
# BATTERY SPECIFICATIONS
# --------------------------------------------------
BATTERY_CAPACITY_AH = 5
NOMINAL_VOLTAGE = 12
BATTERY_ENERGY_WH = BATTERY_CAPACITY_AH * NOMINAL_VOLTAGE

RESERVE_SOC = 20
LOW_BATTERY_SOC = 30

# --------------------------------------------------
# INITIALIZE SESSION STATE
# --------------------------------------------------
defaults = {
    "drone_x": 0.0,
    "drone_y": 0.0,
    "drone_z": 0.0,
    "flight_status": "On Ground",
    "energy_used_wh": 0.0,
    "flight_log": [],
    "flight_path": [],
    "test_battery_soc": 100,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Add the initial position once, including for an existing session.
if not st.session_state.flight_path:
    st.session_state.flight_path.append({
        "Operation": "Start",
        "X": st.session_state.drone_x,
        "Y": st.session_state.drone_y,
        "Z": st.session_state.drone_z,
        "Battery_SOC": 100.0,
    })

# --------------------------------------------------
# POWER AND TEMPERATURE CALCULATIONS
# --------------------------------------------------
def calculate_power(payload, wind):
    base_power = 75
    payload_power = 20 * payload
    wind_power = 0.5 * wind ** 2
    return base_power + payload_power + wind_power


def get_capacity_factor(temp):
    if temp < 15:
        return 0.80
    elif temp > 40:
        return 0.95
    return 1.0


def get_battery_soc(effective_energy):
    if effective_energy <= 0:
        return 0.0

    soc = 100 - (
        st.session_state.energy_used_wh / effective_energy * 100
    )
    return max(0.0, min(100.0, soc))


# --------------------------------------------------
# FLIGHT HISTORY AND PATH RECORDING
# --------------------------------------------------
def record_operation(operation, duration, power, energy,
                     battery_before, battery_after):
    now = datetime.now()

    st.session_state.flight_log.append({
        "Date": now.strftime("%Y-%m-%d"),
        "Time": now.strftime("%H:%M:%S"),
        "Operation": operation,
        "Duration_sec": round(float(duration), 2),
        "Power_W": round(float(power), 2),
        "Energy_Consumed_Wh": round(float(energy), 4),
        "Battery_Before_pct": round(float(battery_before), 2),
        "Battery_After_pct": round(float(battery_after), 2),
        "X_m": round(float(st.session_state.drone_x), 2),
        "Y_m": round(float(st.session_state.drone_y), 2),
        "Altitude_m": round(float(st.session_state.drone_z), 2),
    })


def record_position(operation, effective_energy):
    st.session_state.flight_path.append({
        "Operation": operation,
        "X": float(st.session_state.drone_x),
        "Y": float(st.session_state.drone_y),
        "Z": float(st.session_state.drone_z),
        "Battery_SOC": get_battery_soc(effective_energy),
    })


def consume_energy(operation, duration, power, effective_energy):
    battery_before = get_battery_soc(effective_energy)
    energy = power * duration / 3600
    st.session_state.energy_used_wh += energy
    battery_after = get_battery_soc(effective_energy)

    record_operation(
        operation,
        duration,
        power,
        energy,
        battery_before,
        battery_after,
    )
    return energy


# --------------------------------------------------
# BATTERY TEST CONTROL
# --------------------------------------------------
def set_test_battery(effective_energy):
    target_soc = st.session_state.test_battery_soc
    battery_before = get_battery_soc(effective_energy)

    st.session_state.energy_used_wh = (
        effective_energy * (100 - target_soc) / 100
    )

    battery_after = get_battery_soc(effective_energy)

    record_operation(
        "Battery Test",
        0,
        0,
        0,
        battery_before,
        battery_after,
    )
    record_position("Battery Test", effective_energy)


# --------------------------------------------------
# FLIGHT OPERATIONS
# --------------------------------------------------
def takeoff(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z > 0:
        return

    consume_energy("Takeoff", 5, power, effective_energy)
    st.session_state.drone_z = 2
    st.session_state.flight_status = "Flying"
    record_position("Takeoff", effective_energy)


def hover(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Hover", 10, power, effective_energy)
    st.session_state.flight_status = "Hovering"
    record_position("Hover", effective_energy)


def forward(power, effective_energy):
    soc = get_battery_soc(effective_energy)

    if soc <= RESERVE_SOC:
        return
    if st.session_state.drone_z <= 0:
        return

    consume_energy("Forward", 10, power, effective_energy)
    st.session_state.drone_x += 1
    st.session_state.flight_status = "Moving Forward"
    record_position("Forward", effective_energy)


def land(power, effective_energy):
    if st.session_state.drone_z <= 0:
        return

    # Landing remains available even at reserve battery.
    consume_energy("Land", 5, power, effective_energy)
    st.session_state.drone_z = 0
    st.session_state.flight_status = "Landed"
    record_position("Land", effective_energy)


# --------------------------------------------------
# RESET SIMULATOR
# --------------------------------------------------
def reset_simulator():
    st.session_state.drone_x = 0.0
    st.session_state.drone_y = 0.0
    st.session_state.drone_z = 0.0
    st.session_state.flight_status = "On Ground"
    st.session_state.energy_used_wh = 0.0
    st.session_state.flight_log = []
    st.session_state.flight_path = [{
        "Operation": "Start",
        "X": 0.0,
        "Y": 0.0,
        "Z": 0.0,
        "Battery_SOC": 100.0,
    }]
    st.session_state.test_battery_soc = 100


# --------------------------------------------------
# SIDEBAR: FLIGHT CONDITIONS
# --------------------------------------------------
st.sidebar.title("Flight Conditions")

payload = st.sidebar.slider(
    "Payload (kg)",
    min_value=0.0,
    max_value=2.0,
    value=0.5,
    step=0.1,
)

wind = st.sidebar.slider(
    "Wind Speed (m/s)",
    min_value=0.0,
    max_value=15.0,
    value=2.0,
    step=0.5,
)

temp = st.sidebar.slider(
    "Temperature (°C)",
    min_value=-10,
    max_value=50,
    value=25,
)

capacity_factor = get_capacity_factor(temp)
effective_energy = BATTERY_ENERGY_WH * capacity_factor
total_power = calculate_power(payload, wind)

# --------------------------------------------------
# SIDEBAR: BATTERY TESTING
# --------------------------------------------------
st.sidebar.divider()
st.sidebar.subheader("Battery Testing")

st.sidebar.slider(
    "Set Test Battery Level (%)",
    min_value=0,
    max_value=100,
    value=100,
    step=1,
    key="test_battery_soc",
)

st.sidebar.button(
    "Apply Test Battery Level",
    on_click=set_test_battery,
    args=(effective_energy,),
    use_container_width=True,
)

# --------------------------------------------------
# CURRENT BATTERY AND PREDICTIONS
# --------------------------------------------------
soc = get_battery_soc(effective_energy)

remaining_energy = max(
    0,
    effective_energy * (soc - RESERVE_SOC) / 100,
)
physics_time = remaining_energy / total_power * 60

ai_input = pd.DataFrame(
    [[soc, payload, wind, temp]],
    columns=[
        "Battery_SOC",
        "Payload_kg",
        "Wind_Speed",
        "Temperature_C",
    ],
)

try:
    ai_time = float(model.predict(ai_input)[0])
    ai_time = max(0.0, ai_time)
except Exception as error:
    st.error(f"AI prediction failed: {error}")
    st.stop()

# Enforce the reserve limit for the displayed AI estimate too.
if soc <= RESERVE_SOC:
    ai_time = 0.0

# --------------------------------------------------
# MAIN DASHBOARD METRICS
# --------------------------------------------------
st.subheader("Flight Prediction Dashboard")

col1, col2, col3 = st.columns(3)
col1.metric("Battery Level", f"{soc:.2f}%")
col2.metric("Physics Remaining Time", f"{physics_time:.2f} min")
col3.metric("AI Remaining Time", f"{ai_time:.2f} min")

# --------------------------------------------------
# BATTERY WARNING SYSTEM
# --------------------------------------------------
st.subheader("Battery Health Monitoring")

if soc <= RESERVE_SOC:
    st.error(
        "CRITICAL BATTERY: Reserve limit reached. "
        "Takeoff and flight movements are blocked. "
        "Land the drone if it is airborne."
    )
elif soc <= LOW_BATTERY_SOC:
    st.warning(
        "LOW BATTERY: Battery level is at or below 30%. "
        "Prepare to land the drone."
    )
else:
    st.success("Battery status: Normal")

st.progress(int(max(0, min(100, soc))))

# --------------------------------------------------
# AI AND PHYSICS COMPARISON
# --------------------------------------------------
st.subheader("AI vs Physics Prediction")

difference = abs(physics_time - ai_time)
c1, c2 = st.columns(2)
c1.metric("Prediction Difference", f"{difference:.2f} min")
c2.metric("Total Power Consumption", f"{total_power:.2f} W")

comparison = pd.DataFrame({
    "Method": ["Physics Model", "AI Model"],
    "Remaining Flight Time (min)": [physics_time, ai_time],
})

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    x=comparison["Method"],
    y=comparison["Remaining Flight Time (min)"],
    text=comparison["Remaining Flight Time (min)"].round(2),
    textposition="auto",
))
fig_compare.update_layout(
    title="Remaining Flight Time Comparison",
    xaxis_title="Prediction Method",
    yaxis_title="Remaining Flight Time (minutes)",
    height=400,
)
st.plotly_chart(fig_compare, use_container_width=True)

# --------------------------------------------------
# FLIGHT CONTROLS
# --------------------------------------------------
st.divider()
st.subheader("Virtual Drone Flight Controls")

b1, b2, b3, b4, b5 = st.columns(5)

b1.button(
    "Takeoff",
    on_click=takeoff,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b2.button(
    "Hover",
    on_click=hover,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b3.button(
    "Move Forward",
    on_click=forward,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b4.button(
    "Land",
    on_click=land,
    args=(total_power, effective_energy),
    use_container_width=True,
)
b5.button(
    "Reset",
    on_click=reset_simulator,
    use_container_width=True,
)

st.write("Flight Status:", st.session_state.flight_status)

# --------------------------------------------------
# 3D VIRTUAL DRONE CURRENT POSITION
# --------------------------------------------------
st.subheader("3D Virtual Drone Position")

x = st.session_state.drone_x
y = st.session_state.drone_y
z = st.session_state.drone_z

fig3d = go.Figure()
fig3d.add_trace(go.Scatter3d(
    x=[x],
    y=[y],
    z=[z],
    mode="markers",
    marker=dict(size=14, color="red"),
    name="Drone Body",
))
fig3d.add_trace(go.Scatter3d(
    x=[x - 0.5, x + 0.5],
    y=[y, y],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Horizontal Arm",
))
fig3d.add_trace(go.Scatter3d(
    x=[x, x],
    y=[y - 0.5, y + 0.5],
    z=[z, z],
    mode="lines",
    line=dict(width=8, color="blue"),
    name="Vertical Arm",
))
fig3d.update_layout(
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig3d, use_container_width=True)

# --------------------------------------------------
# STAGE 8.1: BATTERY DISCHARGE ANALYTICS
# --------------------------------------------------
st.divider()
st.header("Stage 8 – Flight Analytics and Visualization")

st.subheader("1. Battery Discharge Analysis")

battery_points = [{
    "Step": "Initial",
    "Battery Level (%)": 100.0,
}]

for index, entry in enumerate(st.session_state.flight_log, start=1):
    battery_points.append({
        "Step": f'{index}. {entry["Operation"]}',
        "Battery Level (%)": entry["Battery_After_pct"],
    })

battery_df = pd.DataFrame(battery_points)

fig_battery = go.Figure()
fig_battery.add_trace(go.Scatter(
    x=battery_df["Step"],
    y=battery_df["Battery Level (%)"],
    mode="lines+markers+text",
    text=battery_df["Battery Level (%)"].map(
        lambda value: f"{value:.2f}%"
    ),
    textposition="top center",
    name="Battery SOC",
))
fig_battery.update_layout(
    title="Battery Percentage During Flight Operations",
    xaxis_title="Flight Operation",
    yaxis_title="Battery Level (%)",
    yaxis=dict(range=[0, 105]),
    height=420,
)
st.plotly_chart(fig_battery, use_container_width=True)

# --------------------------------------------------
# STAGE 8.2: 3D FLIGHT PATH
# --------------------------------------------------
st.subheader("2. 3D Flight Path Visualization")

path_df = pd.DataFrame(st.session_state.flight_path)

fig_path = go.Figure()
fig_path.add_trace(go.Scatter3d(
    x=path_df["X"],
    y=path_df["Y"],
    z=path_df["Z"],
    mode="lines+markers+text",
    text=path_df["Operation"],
    textposition="top center",
    marker=dict(
        size=6,
        color=list(range(len(path_df))),
        colorscale="Viridis",
        showscale=True,
        colorbar=dict(title="Step"),
    ),
    line=dict(width=5),
    name="Flight Path",
))
fig_path.update_layout(
    title="Simulated Drone Flight Trajectory",
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        zaxis=dict(range=[0, 5]),
    ),
    height=500,
)
st.plotly_chart(fig_path, use_container_width=True)

# --------------------------------------------------
# STAGE 8.3: OPERATION-WISE ENERGY ANALYSIS
# --------------------------------------------------
st.subheader("3. Operation-wise Energy Consumption")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    energy_df = (
        history_df[history_df["Operation"] != "Battery Test"]
        .groupby("Operation", as_index=False)["Energy_Consumed_Wh"]
        .sum()
    )

    if not energy_df.empty:
        fig_energy = go.Figure()
        fig_energy.add_trace(go.Bar(
            x=energy_df["Operation"],
            y=energy_df["Energy_Consumed_Wh"],
            text=energy_df["Energy_Consumed_Wh"].map(
                lambda value: f"{value:.4f} Wh"
            ),
            textposition="auto",
        ))
        fig_energy.update_layout(
            title="Energy Consumed by Each Flight Operation",
            xaxis_title="Operation",
            yaxis_title="Energy Consumed (Wh)",
            height=420,
        )
        st.plotly_chart(fig_energy, use_container_width=True)
    else:
        st.info("Complete a flight operation to display energy analytics.")
else:
    st.info("Complete a flight operation to display energy analytics.")

# --------------------------------------------------
# STAGE 7: STRUCTURED FLIGHT HISTORY
# --------------------------------------------------
st.subheader("Flight Operation History")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)

    st.dataframe(history_df, use_container_width=True)

    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Flight Operations", str(total_operations))
    m2.metric("Total Energy Used", f"{total_energy:.4f} Wh")
    m3.metric("Total Operation Time", f"{total_duration:.0f} sec")

    csv_data = history_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Flight History CSV",
        data=csv_data,
        file_name="RUFT_Flight_History.csv",
        mime="text/csv",
        use_container_width=True,
    )
else:
    st.info("No flight operations recorded yet.")

# --------------------------------------------------
# STAGE 8.4: DOWNLOADABLE FLIGHT PERFORMANCE REPORT
# --------------------------------------------------
st.subheader("4. Flight Performance Report")

if st.session_state.flight_log:
    history_df = pd.DataFrame(st.session_state.flight_log)
    total_operations = len(
        history_df[history_df["Operation"] != "Battery Test"]
    )
    total_energy = history_df["Energy_Consumed_Wh"].sum()
    total_duration = history_df["Duration_sec"].sum()

    report_text = f"""RUFT – AI VIRTUAL DRONE DIGITAL TWIN
FLIGHT PERFORMANCE REPORT
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

SIMULATION CONDITIONS
Payload: {payload:.1f} kg
Wind speed: {wind:.1f} m/s
Temperature: {temp} °C
Estimated total power: {total_power:.2f} W

FLIGHT PERFORMANCE
Flight status: {st.session_state.flight_status}
Number of flight operations: {total_operations}
Total operation duration: {total_duration:.0f} seconds
Total energy consumed: {total_energy:.4f} Wh
Current battery level: {soc:.2f}%
Physics remaining flight time: {physics_time:.2f} minutes
AI remaining flight time: {ai_time:.2f} minutes

NOTE
This is a software-based simulation using synthetic operational data.
AI predictions are estimates and are not validated against real drone
flight measurements.
"""

    st.text_area(
        "Report Preview",
        report_text,
        height=300,
    )

    st.download_button(
        "Download Flight Performance Report",
        data=report_text,
        file_name="RUFT_Flight_Performance_Report.txt",
        mime="text/plain",
        use_container_width=True,
    )
else:
    st.info(
        "Complete at least one flight operation to generate "
        "the flight performance report."
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.divider()
st.caption(
    "RUFT Digital Twin – Software-based drone simulation using "
    "synthetic operational data. AI predictions are estimates "
    "and are not validated against real drone flight measurements."
)
>>>>>>> 3b725036830f95d2d220b4b38755ece07ed01ebd
>>>>>>> ab2db6223fcb7049fa158880afb1d39b9c381536
