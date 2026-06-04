from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path as FastApiPath
from fastapi.responses import HTMLResponse

from poseidon.config_loader import load_server_config, load_vessels
from poseidon.data_cleaning import DataCleaner
from poseidon.dependencies import VesselManagerDep, reset_services, set_vessel_manager
from poseidon.models import IngestRequest, IngestResponse, StatusResponse
from poseidon.visualization import create_map_figure
from poseidon.temporal_visualization import create_time_series, create_distribution_chart
from poseidon.persistence import PersistenceManager
from poseidon.vessel_manager import InvalidReportError, UnauthorizedVesselError, VesselManager

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CONFIG_PATH = BASE_DIR / "config" / "server_config.json"
VESSELS_PATH = BASE_DIR / "config" / "vessels.json"

@asynccontextmanager
async def lifespan(app: FastAPI):
    config = load_server_config(str(CONFIG_PATH))
    vessels = load_vessels(str(VESSELS_PATH))
    
    persistence = PersistenceManager(
        config["storage_file"],
        config["historical_data_file"],
    )
    historical_data = persistence.load_historical_data()

    if not historical_data.empty:
        historical_data = DataCleaner.clean_historical_batch(historical_data)

    manager = VesselManager(
        vessels=vessels,
        persistence=persistence,
        historical_data=historical_data,
        thresholds=config["thresholds"],
    )
    set_vessel_manager(manager)
    yield
    reset_services()

app = FastAPI(title="Project Poseidon", version="1.0.0", lifespan=lifespan)

@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """
    <h1>Project Poseidon Dashboard</h1>
    <ul>
        <li><a href="/docs">Swagger API Docs</a></li>
        <li><a href="/status">System Health Status (JSON)</a></li>
        <li><a href="/map">Interactive Fleet Map</a></li>
        <li><a href="/history/vessel_rotterdam_001">Vessel Rotterdam Time-Series</a></li>
        <li><a href="/distribution/2025/1">Flag-State Risk Distribution (Jan 2025)</a></li>
    </ul>
    """

@app.post("/report", response_model=IngestResponse)
def report(request: IngestRequest, manager: VesselManagerDep) -> IngestResponse:
    try:
        reading = manager.ingest_report(vessel_id=request.vessel_id, readings=request.readings)
        return IngestResponse(
            status="success", message="Report ingested successfully",
            vessel_id=reading.vessel_id, timestamp=reading.timestamp
        )
    except UnauthorizedVesselError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except InvalidReportError as error:
        raise HTTPException(status_code=400, detail=str(error))

@app.get("/status", response_model=StatusResponse)
def status(manager: VesselManagerDep) -> StatusResponse:
    return StatusResponse(**manager.get_status())

@app.get("/history/{vessel_id}", response_class=HTMLResponse)
def history(vessel_id: Annotated[str, FastApiPath(min_length=1)], manager: VesselManagerDep) -> HTMLResponse:
    try:
        history_df = manager.get_vessel_history(vessel_id)
        fig = create_time_series(history_df, vessel_id)
        return HTMLResponse(content=fig.to_html(include_plotlyjs="cdn", full_html=True))
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))

@app.get(
    "/map",
    response_class=HTMLResponse,
)
def fleet_map(
    manager: VesselManagerDep,
) -> HTMLResponse:
    figure = create_map_figure(
        manager.get_all_vessels(),
        manager.thresholds,
        historical_data=manager.historical_data
    )

    return HTMLResponse(
        figure.to_html(
            include_plotlyjs="cdn",
            full_html=True,
        )
    )

@app.get("/distribution/{year}/{month}", response_class=HTMLResponse)
def distribution(
    year: Annotated[int, FastApiPath(ge=2020, le=2100)],
    month: Annotated[int, FastApiPath(ge=1, le=12)],
    manager: VesselManagerDep
) -> HTMLResponse:
    df = manager.historical_data.copy()
    if df.empty:
        raise HTTPException(status_code=404, detail="Historical dataset is empty.")

    vessel_flags = {vid: v.metadata.get("flag_state", "Unknown") for vid, v in manager.vessels.items()}
    df["flag_state"] = df["vessel_id"].map(vessel_flags)

    grouped_data = DataCleaner.distribution_by_flag(df, manager.thresholds, year, month)
    if grouped_data.empty:
        raise HTTPException(status_code=404, detail=f"No data found for year {year} and month {month}")

    fig = create_distribution_chart(grouped_data, year, month)
    return HTMLResponse(content=fig.to_html(include_plotlyjs="cdn", full_html=True))