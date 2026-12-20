"""Load the frozen YAML configuration files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def repo_path(*parts: str) -> Path:
    """Return a path below the repository root."""
    return REPO_ROOT.joinpath(*parts)


def _resolve(path: str | Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else REPO_ROOT / p


def load_yaml(path: str | Path) -> dict[str, Any]:
    with _resolve(path).open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path} does not contain a mapping")
    return data


@dataclass(frozen=True)
class SensorInfo:
    sensor: str
    stype: str
    location: str
    uncertain: bool = False


def load_sensor_map(path: str | Path) -> dict[str, SensorInfo]:
    raw = load_yaml(path)["sensors"]
    out: dict[str, SensorInfo] = {}
    for sid, spec in raw.items():
        out[str(sid)] = SensorInfo(
            sensor=str(sid),
            stype=str(spec["type"]),
            location=str(spec["location"]),
            uncertain=bool(spec.get("uncertain", False)),
        )
    return out


def load_floorplan(path: str | Path) -> str:
    return str(load_yaml(path)["floorplan_description"]).strip()


def load_aruba_config(path: str | Path = "configs/aruba.yaml") -> dict[str, Any]:
    cfg = load_yaml(path)
    cfg["_path"] = str(_resolve(path))
    return cfg


@dataclass(frozen=True)
class ModelSpec:
    name: str
    provider: str
    model_id: str
    open_weight: bool = False
    base_url: str | None = None
    api_key_env: str | None = None
    extra_body: dict | None = None


def load_models(path: str | Path = "configs/models.yaml") -> tuple[dict[str, Any], dict[str, ModelSpec]]:
    raw = load_yaml(path)
    decoding = dict(raw["decoding"])
    models: dict[str, ModelSpec] = {}
    for entry in raw["models"]:
        spec = ModelSpec(
            name=str(entry["name"]),
            provider=str(entry["provider"]),
            model_id=str(entry["model_id"]),
            open_weight=bool(entry.get("open_weight", False)),
            base_url=entry.get("base_url"),
            api_key_env=entry.get("api_key_env"),
            extra_body=entry.get("extra_body"),
        )
        if spec.name in models:
            raise ValueError(f"duplicate model name {spec.name}")
        models[spec.name] = spec
    return decoding, models
