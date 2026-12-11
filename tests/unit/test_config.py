from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from generator.config import GeneratorConfig


def test_default_config():
    config = GeneratorConfig()

    assert config.seed == 42
    assert config.customers == 3000
    assert config.orders == 15000
    assert config.products == 50


@pytest.mark.parametrize(
    "values",
    [
        {"customers": 0},
        {"customers": -100},
        {"orders": -1},
        {"seed": -42},
        {"as_of": "2026-12-01T12:00:00"},
    ],
)
def test_invalid_config(values):
    with pytest.raises(ValidationError):
        GeneratorConfig(**values)


def test_timestamp_normalized_to_utc():
    config = GeneratorConfig(as_of="2026-12-01T14:00:00+01:00")

    assert config.as_of == datetime(2026, 12, 1, 13, 0, tzinfo=timezone.utc)


def test_config_from_environment(monkeypatch):
    monkeypatch.setenv("GENERATOR_CUSTOMERS", "100")
    monkeypatch.setenv("GENERATOR_ORDERS", "500")
    monkeypatch.setenv("GENERATOR_SEED", "42")
    monkeypatch.setenv("GENERATOR_AS_OF", "2026-12-01T00:00:00Z")

    config = GeneratorConfig.from_env()

    assert config.customers == 100
    assert config.orders == 500


def test_config_is_immutable():
    config = GeneratorConfig()

    with pytest.raises(ValidationError):
        config.customers = 500
