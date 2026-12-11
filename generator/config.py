import os
from datetime import datetime, timezone

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class GeneratorConfig(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        validate_default=True,
    )

    seed: int = Field(default=42, ge=0)
    customers: int = Field(default=3000, gt=0)
    orders: int = Field(default=15000, ge=0)
    products: int = Field(default=50, gt=0)

    as_of: AwareDatetime = datetime(2026, 12, 1, tzinfo=timezone.utc)

    @field_validator("as_of")
    @classmethod
    def normalize_timezone(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)

    @classmethod
    def from_env(cls):
        values = {}

        for field in cls.model_fields:
            env_name = f"GENERATOR_{field.upper()}"

            if env_name in os.environ:
                values[field] = os.environ[env_name]

        return cls.model_validate(values)
