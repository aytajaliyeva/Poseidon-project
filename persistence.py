import json
import logging
from pathlib import Path

import pandas as pd

from poseidon.vessel import VesselReading

logger = logging.getLogger(__name__)


class PersistenceManager:
    def __init__(
        self,
        storage_file: str,
        historical_file: str,
    ) -> None:
        self.storage_path = Path(storage_file)
        self.historical_path = Path(historical_file)

    def append_reading(self, reading: VesselReading) -> None:
        existing_data = self.load_realtime_readings()

        existing_data.append(reading.to_dict())

        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        with self.storage_path.open("w", encoding="utf-8") as file:
            json.dump(existing_data, file, indent=2)

    def load_realtime_readings(self) -> list[dict]:
        if not self.storage_path.exists():
            return []

        try:
            with self.storage_path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if isinstance(data, list):
                return data

            logger.warning("Invalid realtime JSON format")
            return []

        except (json.JSONDecodeError, OSError) as error:
            logger.warning("Failed to load realtime readings: %s", error)
            return []

    def load_historical_data(self) -> pd.DataFrame:
        if not self.historical_path.exists():
            logger.warning("Historical CSV file missing")
            return pd.DataFrame()

        try:
            return pd.read_csv(
                self.historical_path,
                dtype_backend="pyarrow",
            )

        except Exception as error:
            logger.warning("Failed to load historical CSV: %s", error)
            return pd.DataFrame()