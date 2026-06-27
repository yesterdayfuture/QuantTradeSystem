from __future__ import annotations

from typing import Optional, Union

from app.core.config import get_settings


class TimeSeriesStorage:
    def __init__(self) -> None:
        self.settings = get_settings()

    def backend_name(self) -> str:
        return "TDengine" if self.settings.tdengine_dsn else "local-file"

    def status(self) -> dict[str, Optional[Union[str, bool]]]:
        return {
            "backend": self.backend_name(),
            "configured": bool(self.settings.tdengine_dsn),
            "tdengine_dsn": self.settings.tdengine_dsn,
        }
