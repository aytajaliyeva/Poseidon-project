from typing import Annotated

from fastapi import Depends

from poseidon.vessel_manager import VesselManager

_vessel_manager: VesselManager | None = None


def set_vessel_manager(
    manager: VesselManager,
) -> None:
    global _vessel_manager
    _vessel_manager = manager


def reset_services() -> None:
    global _vessel_manager
    _vessel_manager = None


def get_vessel_manager() -> VesselManager:
    if _vessel_manager is None:
        raise RuntimeError(
            "VesselManager not initialized",
        )

    return _vessel_manager


VesselManagerDep = Annotated[
    VesselManager,
    Depends(get_vessel_manager),
]