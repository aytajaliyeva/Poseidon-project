import pandas as pd


class DataCleaner:
    @staticmethod
    def validate_report(
        readings: dict,
    ) -> tuple[bool, list[str]]:
        required_fields = {
            "speed_knots",
            "draft_m",
            "heading_deg",
            "fuel_rate_lph",
        }

        errors: list[str] = []

        for field in required_fields:
            if field not in readings:
                errors.append(f"Missing field: {field}")

        for key, value in readings.items():
            if not isinstance(value, (int, float)):
                errors.append(f"Invalid type for {key}")

        return len(errors) == 0, errors

    @staticmethod
    def clean_historical_batch(
        dataframe: pd.DataFrame,
    ) -> pd.DataFrame:
        cleaned = (
            dataframe
            .dropna(subset=["vessel_id", "timestamp"])
            .loc[
                lambda df:
                (df["speed_knots"] >= 0)
                & (df["draft_m"] >= 0)
                & (df["fuel_rate_lph"] >= 0)
            ]
            .loc[lambda df: df["speed_knots"] <= 50]
            .assign(
    heading_deg=lambda df:
    df["heading_deg"].astype("float64") % 360,
            )
            .assign(
                timestamp=lambda df:
                pd.to_datetime(
                    df["timestamp"],
                    utc=True,
                    errors="coerce",
                ),
            )
            .dropna(subset=["timestamp"])
        )

        return cleaned

    @staticmethod
    def parse_wkt_column(
        series: pd.Series,
    ) -> pd.DataFrame:
        pattern = (
            r"POINT\s*\("
            r"(?P<lon>-?\d+\.?\d*)\s+"
            r"(?P<lat>-?\d+\.?\d*)"
            r"\)"
        )

        coordinates = (
            series
            .str.extract(pattern)
            .astype("float32[pyarrow]")
        )

        return coordinates

    @staticmethod
    def categorise_by_speed(
        dataframe: pd.DataFrame,
        thresholds: dict,
    ) -> pd.DataFrame:
        speed_safe = thresholds["speed_safe"]
        speed_moderate = thresholds["speed_moderate"]
        speed_danger = thresholds["speed_danger"]

        categorized = dataframe.copy()

        categorized["risk_band"] = pd.cut(
            categorized["speed_knots"],
            bins=[
                -1,
                speed_safe,
                speed_moderate,
                speed_danger,
                float("inf"),
            ],
            labels=[
                "Safe",
                "Moderate",
                "Unsafe",
                "Danger",
            ],
        )

        return categorized

    @staticmethod
    def distribution_by_flag(
        dataframe: pd.DataFrame,
        thresholds: dict,
        year: int,
        month: int,
    ) -> pd.DataFrame:
        filtered = dataframe.loc[
            (dataframe["timestamp"].dt.year == year)
            & (dataframe["timestamp"].dt.month == month)
        ]

        categorized = DataCleaner.categorise_by_speed(
            filtered,
            thresholds,
        )

        grouped = (
            categorized
            .groupby(
                ["flag_state", "risk_band"],
                observed=True,
            )
            .agg(
                reports=("vessel_id", "size"),
            )
            .reset_index()
        )

        totals = grouped.groupby(
            "flag_state",
        )["reports"].transform("sum")

        grouped["percentage"] = (
            grouped["reports"] / totals * 100
        )

        return grouped