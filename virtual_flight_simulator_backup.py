
import streamlit as st
import plotly.graph_objects as go

st.set_page_config(
    page_title="RUFT Virtual Drone Simulator",
    layout="wide"
)

st.title("RUFT Digital Twin - Virtual Drone Simulator")
st.write("Virtual flight with battery monitoring")

# Battery specifications
BATTERY_CAPACITY_AH = 5.0
NOMINAL_VOLTAGE = 12.0
BATTERY_ENERGY_WH = BATTERY_CAPACITY_AH * NOMINAL_VOLTAGE
MINIMUM_RESERVE = 20.0

# Initialize simulation
defaults = {
    "drone_x": 0.0,
    "drone_y": 0.0,
    "drone_z": 0.0,
    "flight_status": "On Ground",
    "energy_used_wh": 0.0,
    "flight_log": []
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Flight conditions
st.sidebar.header("Flight Conditions")

payload = st.sidebar.slider(
    "Payload (kg)", 0.0, 2.0, 0.5, 0.1
)

wind = st.sidebar.slider(
    "Wind Speed (m/s)", 0.0, 15.0, 2.0, 0.5
)

temperature = st.sidebar.slider(
    "Temperature (°C)", -10, 50, 25
)

# Calculate power
base_power = 75.0
payload_power = 20.0 * payload
wind_power = 0.5 * wind ** 2

total_power = base_power + payload_power + wind_power

# Temperature capacity factor
if temperature < 15:
    capacity_factor = 0.80
elif temperature > 40:
    capacity_factor = 0.95
else:
    capacity_factor = 1.0

effective_energy = BATTERY_ENERGY_WH * capacity_factor

# Calculate battery percentage
def get_battery_soc():
    soc = (
        100.0
        - st.session_state.energy_used_wh
        / effective_energy * 100.0
    )
    return max(0.0, min(100.0, soc))

# Consume simulated energy
def consume_energy(duration_seconds, operation):
    energy = total_power * duration_seconds / 3600.0

    st.session_state.energy_used_wh += energy

    soc = get_battery_soc()

    st.session_state.flight_log.append({
        "Operation": operation,
        "Energy Used (Wh)": round(energy, 4),
        "Battery SOC (%)": round(soc, 2)
    })

# Takeoff
def takeoff():
    if get_battery_soc() <= MINIMUM_RESERVE:
        return

    if st.session_state.drone_z == 0:
        consume_energy(5, "Takeoff")
        st.session_state.drone_z = 2.0
        st.session_state.flight_status = "Flying"

# Hover
def hover():
    if st.session_state.drone_z > 0:
        if get_battery_soc() <= MINIMUM_RESERVE:
            return

        consume_energy(10, "Hovering")
        st.session_state.flight_status = "Hovering"

# Forward movement
def move_forward():
    if st.session_state.drone_z > 0:
        if get_battery_soc() <= MINIMUM_RESERVE:
            return

        consume_energy(10, "Forward Flight")
        st.session_state.drone_x += 1.0
        st.session_state.flight_status = "Forward Flight"

# Landing
def land():
    if st.session_state.drone_z > 0:
        consume_energy(5, "Landing")

    st.session_state.drone_z = 0.0
    st.session_state.drone_x = 0.0
    st.session_state.drone_y = 0.0
    st.session_state.flight_status = "Landed"

# Reset simulation
def reset():
    st.session_state.drone_x = 0.0
    st.session_state.drone_y = 0.0
    st.session_state.drone_z = 0.0
    st.session_state.flight_status = "On Ground"
    st.session_state.energy_used_wh = 0.0
    st.session_state.flight_log = []

# Flight controls
st.subheader("Flight Controls")

c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.button("Takeoff", on_click=takeoff,
              use_container_width=True)

with c2:
    st.button("Hover", on_click=hover,
              use_container_width=True)

with c3:
    st.button("Move Forward", on_click=move_forward,
              use_container_width=True)

with c4:
    st.button("Land", on_click=land,
              use_container_width=True)

with c5:
    st.button("Reset", on_click=reset,
              use_container_width=True)

# Battery calculations
battery_soc = get_battery_soc()

remaining_energy = max(
    0.0,
    effective_energy * (battery_soc - MINIMUM_RESERVE) / 100.0
)

remaining_flight_time = (
    remaining_energy / total_power * 60.0
)

# Flight information
st.subheader("Flight Information")

m1, m2, m3, m4 = st.columns(4)

m1.metric("Flight Status",
          st.session_state.flight_status)

m2.metric("Altitude",
          f"{st.session_state.drone_z:.1f} m")

m3.metric("X Position",
          f"{st.session_state.drone_x:.1f} m")

m4.metric("Y Position",
          f"{st.session_state.drone_y:.1f} m")

# Battery monitoring
st.subheader("Battery Monitoring")

b1, b2, b3 = st.columns(3)

b1.metric("Battery Level", f"{battery_soc:.2f}%")
b2.metric("Remaining Flight Time",
          f"{remaining_flight_time:.2f} min")
b3.metric("Total Power", f"{total_power:.2f} W")

st.progress(battery_soc / 100.0)

if battery_soc <= MINIMUM_RESERVE:
    st.error("CRITICAL: Battery has reached minimum reserve!")
elif battery_soc <= 30:
    st.warning("LOW BATTERY WARNING")
else:
    st.success("Battery condition: Normal")

# Power breakdown
st.subheader("Power Consumption")

st.write(f"Base Power: {base_power:.2f} W")
st.write(f"Payload Power: {payload_power:.2f} W")
st.write(f"Wind Power: {wind_power:.2f} W")
st.write(f"Total Power: {total_power:.2f} W")

# 3D drone
st.subheader("3D Virtual Drone")

fig = go.Figure()

x = st.session_state.drone_x
y = st.session_state.drone_y
z = st.session_state.drone_z

# Drone body
fig.add_trace(go.Scatter3d(
    x=[x - 0.4, x + 0.4],
    y=[y, y],
    z=[z, z],
    mode="lines",
    line=dict(color="blue", width=14),
    name="Drone Body"
))

# Four arms and motors
motors = [
    (x - 1, y - 1),
    (x + 1, y - 1),
    (x - 1, y + 1),
    (x + 1, y + 1)
]

for mx, my in motors:

    fig.add_trace(go.Scatter3d(
        x=[x, mx],
        y=[y, my],
        z=[z, z],
        mode="lines",
        line=dict(color="gray", width=8),
        showlegend=False
    ))

    fig.add_trace(go.Scatter3d(
        x=[mx],
        y=[my],
        z=[z],
        mode="markers",
        marker=dict(size=9, color="orange"),
        showlegend=False
    ))

fig.update_layout(
    title="Virtual Drone Position",
    scene=dict(
        xaxis_title="X Position (m)",
        yaxis_title="Y Position (m)",
        zaxis_title="Altitude (m)",
        xaxis=dict(range=[-5, 10]),
        yaxis=dict(range=[-5, 5]),
        zaxis=dict(range=[0, 6]),
        aspectmode="cube"
    ),
    height=600
)

st.plotly_chart(fig, use_container_width=True)

# Flight history
st.subheader("Flight Operation History")

if st.session_state.flight_log:
    st.dataframe(
        st.session_state.flight_log,
        use_container_width=True
    )
else:
    st.info("No flight operations recorded yet.")

st.info(
    "Software-only drone simulation. "
    "Battery consumption is based on illustrative "
    "power assumptions and simulated operation durations."
)
