"""
============================================================
CONFIG LOADER: Reads .env file for project-wide settings
============================================================
Import this in any script to get access to all config values:

    from config import CONFIG
    print(CONFIG["GCS_BUCKET_NAME"])
============================================================
"""

import os
from pathlib import Path


def load_env(env_path=None):
    """Load .env file and return a dict of key=value pairs."""
    if env_path is None:
        # Walk up from this file to find .env in project root
        project_root = Path(__file__).resolve().parent.parent
        env_path = project_root / ".env"

    config = {}

    if not env_path.exists():
        print(f"WARNING: .env file not found at {env_path}")
        print("Copy .env.example to .env and fill in your values.")
        return config

    with open(env_path, "r") as f:
        for line in f:
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                config[key.strip()] = value.strip()

    return config


# Load on import so other scripts can just do: from config import CONFIG
CONFIG = load_env()
