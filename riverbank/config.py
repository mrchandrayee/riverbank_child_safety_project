from pathlib import Path
import yaml

def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def validate_config(cfg):
    for name in ("near", "danger"):
        points = cfg.get("zones", {}).get(name, {}).get("polygon", [])
        if len(points) < 3:
            raise ValueError(f"zones.{name}.polygon must contain at least 3 points")
    return cfg
