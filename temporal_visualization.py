import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

def create_time_series(df: pd.DataFrame, vessel_id: str) -> go.Figure:
    fig = make_subplots(
        rows=4, 
        cols=1, 
        shared_xaxes=True,
        subplot_titles=(
            "Speed (knots)", 
            "Draft (metres)", 
            "Heading (degrees)", 
            "Fuel Rate (litres/hr)"
        )
    )

    fig.add_trace(
        go.Scatter(x=df["timestamp"], y=df["speed_knots"], name="Speed Over Ground", line=dict(color="green")),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(x=df["timestamp"], y=df["draft_m"], name="Vessel Draft", line=dict(color="blue")),
        row=2, col=1
    )
    fig.add_trace(
        go.Scatter(x=df["timestamp"], y=df["heading_deg"], name="Compass Heading", line=dict(color="orange")),
        row=3, col=1
    )
    fig.add_trace(
        go.Scatter(x=df["timestamp"], y=df["fuel_rate_lph"], name="Fuel Consumption", line=dict(color="red")),
        row=4, col=1
    )

    fig.update_layout(
        title=f"Historical 1-Year Time-Series Analysis for {vessel_id}",
        height=800,
        hovermode="x unified",
        showlegend=False
    )
    fig.update_xaxes(rangeslider_visible=True, row=4, col=1)
    return fig

def create_distribution_chart(grouped_df: pd.DataFrame, year: int, month: int) -> go.Figure:
    grouped_df["risk_band"] = grouped_df["risk_band"].astype(str)

    fig = px.bar(
        grouped_df,
        x="flag_state",
        y="percentage",
        color="risk_band",
        title=f"100% Stacked Bar Chart: Flag-State Risk Distribution ({year}-{month:02d})",
        labels={"percentage": "Percentage (%)", "flag_state": "Flag State Country", "risk_band": "Risk Band"},
        text=grouped_df["percentage"].apply(lambda x: f"{x:.1f}%"),
        barmode="stack",
        color_discrete_map={
            "Safe": "green",
            "Moderate": "yellow",
            "Unsafe": "orange",
            "Danger": "red"
        },
        category_orders={
            "risk_band": ["Safe", "Moderate", "Unsafe", "Danger"]
        }
    )

    fig.update_layout(
        yaxis_range=[0, 100], 
        height=600,
        legend_title_text="Speed Risk Categories"
    )
    fig.update_traces(textposition="inside")
    return fig