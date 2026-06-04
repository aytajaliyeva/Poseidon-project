import json
import logging
import re
from pathlib import Path

from poseidon.vessel import VesselInfo

logger = logging.getLogger(__name__)

WKT_POINT_PATTERN = re.compile(
    r"POINT\s*\(\s*(?P<lon>-?\d+\.?\d*)\s+(?P<lat>-?\d+\.?\d*)\s*\)",
    re.IGNORECASE,
)


def parse_point(wkt: str) -> tuple[float, float]:
    match = WKT_POINT_PATTERN.fullmatch(wkt.strip())

    if match is None:
        raise ValueError(f"Invalid WKT format: {wkt}")

    longitude = float(match["lon"])
    latitude = float(match["lat"])

    if not -180 <= longitude <= 180:
        raise ValueError(f"Invalid longitude: {longitude}")

    if not -90 <= latitude <= 90:
        raise ValueError(f"Invalid latitude: {latitude}")

    return longitude, latitude


def load_vessels(config_path: str) -> dict[str, VesselInfo]:
    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Missing vessel config: {config_path}")

    with path.open("r", encoding="utf-8") as file:
        raw_data = json.load(file)

    vessels: dict[str, VesselInfo] = {}

    for item in raw_data:
        try:
            longitude, latitude = parse_point(item["location"])

            vessel = VesselInfo(
                vessel_id=item["id"],
                location=item["location"],
                longitude=longitude,
                latitude=latitude,
                metadata=item["metadata"],
            )

            vessels[vessel.id] = vessel

        except (KeyError, ValueError) as error:
            logger.warning("Skipping invalid vessel: %s", error)

    return vessels


def load_server_config(config_path: str) -> dict:
    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Missing server config: {config_path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)