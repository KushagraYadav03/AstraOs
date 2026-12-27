"""Dynamic loader for hyphenated AstraOS top-level module directories."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict

from app.core.config import settings

_CACHE: Dict[str, ModuleType] = {}


def load_module(folder_name: str, filename: str = "engine.py", alias: str | None = None) -> ModuleType:
    """Load a Python module from <repo>/<folder_name>/<filename> and cache it."""
    mod_name = alias or f"astra_mod_{folder_name.replace('-', '_')}_{Path(filename).stem}"
    if mod_name in _CACHE:
        return _CACHE[mod_name]

    file_path = settings.base_dir / folder_name / filename
    if not file_path.exists():
        raise FileNotFoundError(f"Module file not found: {file_path}")

    spec = importlib.util.spec_from_file_location(mod_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to build import spec for {file_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    _CACHE[mod_name] = module
    return module
