from __future__ import annotations

import os


def configured_device(requested: str | None = None) -> str:
    """Return a safe inference device; CPU is the default and fallback."""
    requested = requested or os.getenv("CV_ANALYZER_DEVICE", "cpu")
    if requested.lower() != "cuda":
        return "cpu"
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"
