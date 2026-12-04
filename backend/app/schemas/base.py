"""
Base schema providing UTC timezone awareness for all model serializations.
Ensures naive timestamps retrieved from SQLite are recognized as UTC instants
and serialized with the 'Z' suffix in ISO 8601 strings.
"""

from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, field_validator


class UTCBaseModel(BaseModel):
    """
    Base Pydantic model that normalizes any datetime field to UTC.
    When SQLite stores datetime without tzinfo, loading it returns a naive datetime.
    This validator ensures naive datetimes have tzinfo=timezone.utc, causing
    Pydantic to emit standard ISO 8601 strings ending in 'Z'.
    """

    model_config = ConfigDict(from_attributes=True)

    @field_validator("*", mode="before")
    @classmethod
    def ensure_utc_datetimes(cls, v):
        if isinstance(v, datetime) and v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v
