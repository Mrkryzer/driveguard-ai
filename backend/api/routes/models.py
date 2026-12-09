"""AI Model Centre endpoints returning real model inventory and labelled evaluations."""

from __future__ import annotations

from fastapi import APIRouter
from backend.core_container import get_container

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
def get_models():
    c = get_container()
    inventory = c.inference.model_inventory()
    evaluations = c.db.get_latest_evaluations()
    return {
        "models": inventory,
        "evaluations": evaluations,
        "note": "Performance metrics reflect actual evaluations on a labelled verification dataset; inference confidence is never reported as accuracy.",
    }
