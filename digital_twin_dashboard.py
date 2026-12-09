
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import joblib

# ==========================================
# DRONE DIGITAL TWIN - AI INTEGRATED DASHBOARD
# ==========================================

st.set_page_config(
    page_title="Drone Digital Twin",
    page_icon="🚁",
    layout="wide"
)

st.title("🚁 Drone Digital Twin Dashboard")
st.subheader("Physics-Based and AI Remaining Flight Time Prediction")

st.write(
    "An integrated digital twin combining battery simulation, "
    "flight condition analysis and Random Forest AI prediction."
)

# ==========================================
# 1. BATTERY SPECIFICATIONS
# ==========================================

BATTERY_CAPACITY = 5.0
NOMINAL_VOLTAGE = 12.0
TOTAL_ENERGY = BATTERY_CAPACITY * NOMINAL_VOLTAGE
MINIMUM_SOC = 20.0

# ==========================================
# 2. LOAD TRAINED AI MODEL
# ==========================================

@st.cache_resource
def load_ai_model():
    return joblib.load("ruft_random_forest_model.pkl")

try:
    model = load_ai_model()
except Exception as error:
    st.error(
        "AI model could not be loaded. "
        "Check that ruft_random_forest_model.pkl "
        "is saved in the project folder."
    )
    st.exception(error)
    st.stop()

# ==========================================
# 3. SESSION STORAGE
# ==========================================

if "scenario_history" not in st.session_state:
    st.session_state.scenario_history = []

# ==========================================
# 4. FLIGHT INPUTS
# ==========================================

st.sidebar.header("Flight Parameters")

initial_soc = st.sidebar.slider(
    "Battery Level (%)", 20, 100, 100
)

payload = st.sidebar.slider(
    "Payload Weight (kg)", 0.0, 2.0, 0.5, 0.1
)

wind = st.sidebar.slider(
    "Wind Speed (m/s)", 0.0, 15.0, 2.0, 0.5
)

temperature = st.sidebar.slider(
    "Battery Temperature (°C)", -10, 50, 25
)

# ==========================================
# 5. POWER MODEL
# ==========================================

base_power = 75.0

payload_power = 20.0 * payload

wind_power = 0.5 * wind ** 2

total_power = (
    base_power + payload_power + wind_power
)

# ==========================================
# 6. TEMPERATURE MODEL
# ==========================================

if temperature < 15:
    capacity_factor = 0.80
elif temperature > 40:
    capacity_factor = 0.95
else:
    capacity_factor = 1.0

effective_energy = TOTAL_ENERGY * capacity_factor

# ==========================================
# 7. PHYSICS-BASED BATTERY CALCULATION
# ==========================================

remaining_energy = effective_energy * initial_soc / 100

safe_energy = effective_energy * MINIMUM_SOC / 100

usable_energy = max(
    0,
    remaining_energy - safe_energy
)

physics_time = usable_energy / total_power * 60

current = total_power / NOMINAL_VOLTAGE

voltage = NOMINAL_VOLTAGE * (
    0.85 + 0.15 * initial_soc / 100
)

# ==========================================
# 8. AI-BASED FLIGHT TIME PREDICTION
# ==========================================

ai_input = pd.DataFrame([{
    "Battery_SOC": initial_soc,
    "Payload_kg": payload,
    "Wind_Speed": wind,
    "Temperature_C": temperature
}])

ai_time = float(model.predict(ai_input)[0])

ai_time = max(0.0, ai_time)

prediction_difference = abs(
    physics_time - ai_time
)

# ==========================================
# 9. BATTERY STATUS
# ==========================================

st.divider()
st.header("1. Battery Monitoring")

st.progress(initial_soc / 100)

if initial_soc <= MINIMUM_SOC:
    st.error("CRITICAL: Minimum battery reserve reached.")
elif initial_soc <= 30:
    st.warning("LOW BATTERY: Prepare for landing.")
else:
    st.success("NORMAL: Battery above warning threshold.")

c1, c2, c3 = st.columns(3)

c1.metric("Battery SOC", f"{initial_soc}%")
c2.metric("Battery Voltage", f"{voltage:.2f} V")
c3.metric("Current", f"{current:.2f} A")

c4, c5, c6 = st.columns(3)

c4.metric("Total Power", f"{total_power:.2f} W")
c5.metric("Physics Flight Time", f"{physics_time:.2f} min")
c6.metric("Temperature", f"{temperature} °C")

# ==========================================
# 10. AI PREDICTION RESULTS
# ==========================================

st.divider()
st.header("2. AI-Based Remaining Flight Time Prediction")

a1, a2, a3 = st.columns(3)

a1.metric(
    "Physics-Based Prediction",
    f"{physics_time:.2f} min"
)

a2.metric(
    "Random Forest AI Prediction",
    f"{ai_time:.2f} min"
)

a3.metric(
    "Prediction Difference",
    f"{prediction_difference:.2f} min"
)

st.write(
    "The physics model calculates flight time using battery "
    "energy and power equations. The AI model estimates flight "
    "time using the trained Random Forest model."
)

# ==========================================
# 11. PREDICTION COMPARISON GRAPH
# ==========================================

st.subheader("Physics vs AI Prediction")

comparison_df = pd.DataFrame({
    "Prediction Method": [
        "Physics-Based",
        "Random Forest AI"
    ],
    "Flight Time (minutes)": [
        physics_time,
        ai_time
    ]
})

fig_prediction, ax_prediction = plt.subplots(figsize=(8, 4))

ax_prediction.bar(
    comparison_df["Prediction Method"],
    comparison_df["Flight Time (minutes)"]
)

ax_prediction.set_ylabel("Remaining Flight Time (minutes)")
ax_prediction.set_title("Physics vs AI Flight Time Prediction")
ax_prediction.grid(axis="y")

st.pyplot(fig_prediction)

# ==========================================
# 12. POWER BREAKDOWN
# ==========================================

st.divider()
st.header("3. Flight Power Analysis")

p1, p2, p3 = st.columns(3)

p1.metric("Base Flight Power", f"{base_power:.2f} W")
p2.metric("Payload Power", f"{payload_power:.2f} W")
p3.metric("Wind Power", f"{wind_power:.2f} W")

st.write("Payload:", payload, "kg")
st.write("Wind Speed:", wind, "m/s")
st.write("Temperature Capacity Factor:", capacity_factor)

# ==========================================
# 13. BATTERY DISCHARGE SIMULATION
# ==========================================

time_data = []
soc_data = []
energy_data = []

simulated_energy = remaining_energy
minute = 0

while simulated_energy > safe_energy:

    minute += 1

    simulated_energy -= total_power / 60

    simulated_energy = max(
        simulated_energy,
        safe_energy
    )

    soc = simulated_energy / effective_energy * 100

    time_data.append(minute)
    soc_data.append(soc)
    energy_data.append(simulated_energy)

# ==========================================
# 14. BATTERY DISCHARGE GRAPH
# ==========================================

st.divider()
st.header("4. Battery Discharge Analysis")

fig, ax = plt.subplots(figsize=(9, 5))

ax.plot(time_data, soc_data, label="Battery SOC")

ax.axhline(
    MINIMUM_SOC,
    linestyle="--",
    label="Minimum Safe Reserve"
)

ax.set_xlabel("Time (minutes)")
ax.set_ylabel("Battery SOC (%)")
ax.set_title("Battery Discharge Curve")
ax.legend()
ax.grid(True)

st.pyplot(fig)

# ==========================================
# 15. ENERGY GRAPH
# ==========================================

st.subheader("Remaining Battery Energy")

fig2, ax2 = plt.subplots(figsize=(9, 5))

ax2.plot(time_data, energy_data)

ax2.set_xlabel("Time (minutes)")
ax2.set_ylabel("Remaining Energy (Wh)")
ax2.set_title("Battery Energy Variation")
ax2.grid(True)

st.pyplot(fig2)

# ==========================================
# 16. SAVE FLIGHT SCENARIO
# ==========================================

st.divider()
st.header("5. Flight Scenario Logging")

st.write(
    "Save the current flight condition and both flight-time "
    "predictions for later comparison."
)

if st.button("Save Current Flight Scenario"):

    scenario = {
        "Battery SOC (%)": initial_soc,
        "Payload (kg)": payload,
        "Wind (m/s)": wind,
        "Temperature (C)": temperature,
        "Power (W)": round(total_power, 2),
        "Current (A)": round(current, 2),
        "Physics Time (min)": round(physics_time, 2),
        "AI Time (min)": round(ai_time, 2),
        "Difference (min)": round(prediction_difference, 2)
    }

    st.session_state.scenario_history.append(scenario)

    st.success("Flight scenario saved successfully!")

# ==========================================
# 17. SCENARIO COMPARISON
# ==========================================

st.divider()
st.header("6. Flight Scenario Comparison")

if st.session_state.scenario_history:

    history_df = pd.DataFrame(
        st.session_state.scenario_history
    )

    st.dataframe(
        history_df,
        use_container_width=True
    )

    st.subheader("Physics vs AI: Saved Scenario Comparison")

    fig3, ax3 = plt.subplots(figsize=(10, 5))

    scenario_numbers = range(1, len(history_df) + 1)

    ax3.bar(
        [x - 0.2 for x in scenario_numbers],
        history_df["Physics Time (min)"],
        width=0.4,
        label="Physics"
    )

    ax3.bar(
        [x + 0.2 for x in scenario_numbers],
        history_df["AI Time (min)"],
        width=0.4,
        label="AI"
    )

    ax3.set_xlabel("Scenario Number")
    ax3.set_ylabel("Flight Time (minutes)")
    ax3.set_title("Physics and AI Scenario Comparison")
    ax3.set_xticks(list(scenario_numbers))
    ax3.legend()
    ax3.grid(axis="y")

    st.pyplot(fig3)

    scenario_csv = history_df.to_csv(index=False)

    st.download_button(
        "Download Scenario Comparison CSV",
        data=scenario_csv,
        file_name="drone_scenario_comparison.csv",
        mime="text/csv"
    )

    if st.button("Clear Saved Scenarios"):
        st.session_state.scenario_history = []
        st.rerun()

else:

    st.info(
        "No saved scenarios yet. Change the flight parameters "
        "and click Save Current Flight Scenario."
    )

# ==========================================
# 18. DOWNLOAD CURRENT BATTERY DATA
# ==========================================

st.divider()
st.header("7. Simulation Data Export")

battery_df = pd.DataFrame({
    "Time (minutes)": time_data,
    "Battery SOC (%)": soc_data,
    "Remaining Energy (Wh)": energy_data
})

st.download_button(
    "Download Current Battery Data",
    data=battery_df.to_csv(index=False),
    file_name="drone_battery_simulation.csv",
    mime="text/csv"
)

# ==========================================
# 19. PROJECT STATUS
# ==========================================

st.divider()

st.success(
    "AI-Integrated Digital Twin Simulation Completed!"
)

st.caption(
    "Educational simulation using synthetic training data "
    "and assumed battery and flight relationships. "
    "Not validated for real-world drone flight or safety decisions."
)
