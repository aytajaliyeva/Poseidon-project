from datetime import UTC, datetime

import pandas as pd

from poseidon.data_cleaning import DataCleaner
from poseidon.persistence import PersistenceManager
from poseidon.vessel import VesselInfo, VesselReading


class UnauthorizedVesselError(Exception):
    pass


class InvalidReportError(Exception):
    pass


class VesselManager:
    def __init__(
        self,
        vessels: dict[str, VesselInfo],
        persistence: PersistenceManager,
        historical_data: pd.DataFrame,
        thresholds: dict,
    ) -> None:
        self.vessels = vessels
        self.persistence = persistence
        self.historical_data = historical_data
        self.thresholds = thresholds

        self.start_time = datetime.now(UTC)

        self.total_reports = 0
        self.last_update: datetime | None = None

    def ingest_report(
        self,
        vessel_id: str,
        readings: dict[str, float],
    ) -> VesselReading:
        if vessel_id not in self.vessels:
            raise UnauthorizedVesselError(
                f"Unauthorized vessel: {vessel_id}",
            )

        is_valid, errors = DataCleaner.validate_report(
            readings,
        )

        if not is_valid:
            raise InvalidReportError(
                ", ".join(errors),
            )

        timestamp = datetime.now(UTC)

        reading = VesselReading(
            vessel_id=vessel_id,
            readings=readings,
            timestamp=timestamp,
        )

        self.persistence.append_reading(reading)

        vessel = self.vessels[vessel_id]

        vessel.last_reading = readings
        vessel.last_update = timestamp

        self.total_reports += 1
        self.last_update = timestamp

        return reading

    def get_status(self) -> dict:
        uptime = (
            datetime.now(UTC) - self.start_time
        ).total_seconds()

        active_vessels = sum(
            1
            for vessel in self.vessels.values()
            if vessel.last_reading is not None
        )

        status = (
            "healthy"
            if active_vessels > 0
            else "degraded"
        )

        return {
            "status": status,
            "uptime_seconds": uptime,
            "active_vessels": active_vessels,
            "total_reports": self.total_reports,
            "last_update": self.last_update,
        }

    def get_vessel_history(
        self,
        vessel_id: str,
    ) -> pd.DataFrame:
        if vessel_id not in self.vessels:
            raise ValueError(
                f"Unknown vessel: {vessel_id}",
            )

        history = self.historical_data.loc[
            self.historical_data["vessel_id"]
            == vessel_id
        ]

        if history.empty:
            raise ValueError(
                f"No historical data for {vessel_id}",
            )

        return history

    def get_all_vessels(
        self,
    ) -> list[VesselInfo]:
        return list(self.vessels.values())

    @classmethod
    def for_tests(cls, tmp_path):
        persistence = PersistenceManager(
            str(tmp_path / "readings.json"),
            str(tmp_path / "historical.csv"),
        )

        return cls(
            vessels={},
            persistence=persistence,
            historical_data=pd.DataFrame(),
            thresholds={
                "speed_safe": 10,
                "speed_moderate": 15,
                "speed_danger": 22,
            },
        )