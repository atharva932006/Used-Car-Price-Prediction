"""Validation and inference for AutoValue. No Streamlit imports, so it can be tested on its own."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from train_model import FEATURES, TARGET, price_range

OWNER_LABELS = ["First owner", "Second owner", "Third owner", "Fourth owner or more"]


def validate(car: Any, metrics: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, str]]:
    """Return (clean inputs, {}) or (None, {field: message}). The browser is never trusted."""
    errors: dict[str, str] = {}
    if not isinstance(car, dict):
        return None, {"form": "Fill in the car details and try again."}
    brand, model = car.get("brand"), car.get("model")
    info = None
    if brand not in metrics["form"]:
        errors["brand"] = "Choose a brand."
    elif model not in metrics["form"][brand]:
        errors["model"] = "Choose a model."
    else:
        info = metrics["form"][brand][model]

    def whole(key: str) -> int | None:
        v = car.get(key)
        ok = isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)
        return int(v) if ok else None

    year, km, owners = whole("year"), whole("km"), whole("owners")
    ref = metrics["reference_year"]
    if info:
        first, last = info["years"]
        if year is None or not first <= year <= min(last, ref):
            errors["year"] = f"Choose a year from {first} to {last}. We have no {model} listings outside that."
        if car.get("fuel") not in info["fuels"]:
            errors["fuel"] = "Choose a fuel type."
        if car.get("gear") not in info["gears"]:
            errors["gear"] = "Choose a gearbox."
    if km is None or not 100 <= km <= 400_000:
        errors["km"] = "Enter kilometres between 100 and 4,00,000."
    if owners is None or not 0 <= owners <= 3:
        errors["owners"] = "Choose the number of owners."
    if errors:
        return None, errors
    return {"brand": brand, "model": model, "year": year, "km": km,
            "fuel": car["fuel"], "gear": car["gear"], "owners": owners}, {}


def _row(car: dict[str, Any], ref: int) -> dict[str, Any]:
    return {"age": ref - car["year"], "km_driven": car["km"], "previous_owners": car["owners"],
            "fuel": car["fuel"], "transmission": car["gear"],
            "brand": car["brand"], "car": f"{car['brand']} {car['model']}"}


def value_car(car: dict[str, Any], pipeline: Any, metrics: dict[str, Any], listings: pd.DataFrame) -> dict[str, Any]:
    """Price one validated car, plus model-run what-ifs and the real listings closest to it."""
    ref = metrics["reference_year"]
    info = metrics["form"][car["brand"]][car["model"]]
    first, last = info["years"]

    changes: list[tuple[str, dict[str, Any]]] = []
    if car["year"] < last:
        changes.append(("One year newer", {"year": car["year"] + 1}))
    if car["year"] > first:
        changes.append(("One year older", {"year": car["year"] - 1}))
    if car["km"] + 30_000 <= 400_000:
        changes.append(("30,000 km more", {"km": car["km"] + 30_000}))
    if car["owners"] < 3:
        changes.append(("One more owner", {"owners": car["owners"] + 1}))
    changes += [(f"{g} gearbox", {"gear": g}) for g in info["gears"] if g != car["gear"]]
    changes += [(f"{f} engine" if f != "Electric" else "Electric", {"fuel": f})
                for f in info["fuels"] if f != car["fuel"]]

    years = list(range(max(first, car["year"] - 5), min(last, car["year"] + 5) + 1))
    scenarios = [car] + [{**car, **c} for _, c in changes] + [{**car, "year": y} for y in years]
    pred = pipeline.predict(pd.DataFrame([_row(s, ref) for s in scenarios])[FEATURES])
    price = float(pred[0])
    low, high = (float(v[0]) for v in price_range(pred[:1], metrics["range"]))

    same = listings[(listings["brand"] == car["brand"]) & (listings["model"] == car["model"])]
    near = same[(same["year"] - car["year"]).abs() <= 1]
    exact = near[(near["fuel"] == car["fuel"]) & (near["transmission"] == car["gear"])]
    pool = exact if len(exact) >= 8 else near
    pool_label = "same fuel and gearbox" if pool is exact else "any fuel or gearbox"
    nearest = pool.assign(gap=(pool["km_driven"] - car["km"]).abs()).nsmallest(60, "gap")
    nearby = {
        "n": len(pool), "label": pool_label,
        "points": [[int(k), int(p), int(y)] for k, p, y in
                   zip(nearest["km_driven"], nearest[TARGET], nearest["year"])],
    }
    if len(pool):
        nearby["median"] = int(pool[TARGET].median())

    chosen = next(m for m in metrics["models"] if m["model"] == metrics["selected"])
    notes = []
    if info["n"] < 60:
        notes.append(f"Only {info['n']} {car['model']} listings were available, so treat this as a rougher guide.")
    if len(pool) == 0:
        notes.append("No listing matches this car closely, so the model is working from similar cars.")
    return {
        "price": round(price, -3), "low": round(low, -3), "high": round(high, -3), "car": car,
        "owner_label": OWNER_LABELS[car["owners"]], "model_name": chosen["model"],
        "error": {k: chosen[k] for k in ("mae", "rmse", "r2", "median_pct_error")},
        "what_if": [{"label": l, "price": round(float(p), -3), "delta": round(float(p) - price, -3)}
                    for (l, _), p in zip(changes, pred[1:])],
        "by_year": [[y, round(float(p), -3)] for y, p in zip(years, pred[1 + len(changes):])],
        "nearby": nearby, "notes": notes,
    }
