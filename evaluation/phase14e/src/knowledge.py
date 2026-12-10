from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_knowledge(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload.get("technology_release_dates", {})

