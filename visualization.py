import pandas as pd
import plotly.express as px

def create_map_figure(vessels: list, thresholds: dict, historical_data: pd.DataFrame = None):
    rows = []

    for vessel in vessels:
        speed = None
        heading = None
        draft = None
        risk = "No data"

        if vessel.last_reading is not None:
            speed = float(vessel.last_reading.get("speed_knots", 0.0))
            heading = float(vessel.last_reading.get("heading_deg", 0.0))
            draft = float(vessel.last_reading.get("draft_m", 0.0))
        
        elif historical_data is not None and not historical_data.empty:
            vessel_hist = historical_data[historical_data["vessel_id"] == vessel.id]
            if not vessel_hist.empty:
                latest_row = vessel_hist.sort_values("timestamp").iloc[-1]
                speed = float(latest_row.get("speed_knots", 0.0))
                heading = float(latest_row.get("heading_deg", 0.0))
                draft = float(latest_row.get("draft_m", 0.0))

        if speed is not None:
            if speed <= thresholds.get("speed_safe", 10.0):
                risk = "Safe"
            elif speed <= thresholds.get("speed_moderate", 15.0):
                risk = "Moderate"
            elif speed <= thresholds.get("speed_danger", 22.0):
                risk = "Unsafe"
            else:
                risk = "Danger"
        else:
            speed, heading, draft = 0.0, 0.0, 0.0

        rows.append(
            {
                "vessel_id": str(vessel.id),
                "latitude": float(vessel.latitude),
                "longitude": float(vessel.longitude),
                "speed_knots": speed,
                "heading_deg": heading,
                "draft_m": draft,
                "risk_band": risk,
                "home_port": str(vessel.metadata.get("home_port", "Unknown")),
                "flag_state": str(vessel.metadata.get("flag_state", "Unknown")),
                "vessel_class": str(vessel.metadata.get("vessel_class", "Unknown")),
            }
        )

    dataframe = pd.DataFrame(rows)
    dataframe["risk_band"] = dataframe["risk_band"].astype(str)

    figure = px.scatter_map(
        dataframe,
        lat="latitude",
        lon="longitude",
        color="risk_band",
        hover_name="vessel_id",
        hover_data={
            "vessel_class": True,
            "home_port": True,
            "flag_state": True,
            "speed_knots": ":.1f",
            "heading_deg": ":.1f",
            "draft_m": ":.1f",
            "risk_band": True,
            "latitude": False,
            "longitude": False
        },
        zoom=3.5,
        height=750,
        map_style="carto-positron",
        color_discrete_map={
            "Safe": "green",
            "Moderate": "yellow",
            "Unsafe": "orange",
            "Danger": "red",
            "No data": "black",
        },
        category_orders={
            "risk_band": ["Safe", "Moderate", "Unsafe", "Danger", "No data"]
        }
    )

    figure.update_layout(
        margin={"r": 0, "t": 40, "l": 0, "b": 0},
        title="<b>Project Poseidon - Live Fleet Monitor</b>"
    )
    return figure