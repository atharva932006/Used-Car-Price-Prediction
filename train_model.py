"""AutoValue 3.0 training pipeline.

Trains Linear Regression, Decision Tree and Random Forest on 2025-26 Indian used-car
listings, picks the winner by 5-fold cross-validation on the training split only, then
scores all three once on an untouched 20% test split.

Writes:
    models/best_model.pkl      preprocessing + winning regressor (Joblib)
    models/model_metrics.json  measured metrics, price-range calibration, form schema
    models/market.json         chart data computed from the same cleaned listings

The original 2020 pipeline is preserved in legacy/ and still runs.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, KFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder
from sklearn.tree import DecisionTreeRegressor

SEED = 42
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "modern" / "used_cars_2025_2026.csv"
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "best_model.pkl"
METRICS_PATH = MODELS_DIR / "model_metrics.json"
MARKET_PATH = MODELS_DIR / "market.json"

NUMERIC = ["age", "km_driven", "previous_owners"]
LOW_CARD = ["fuel", "transmission"]
HIGH_CARD = ["brand", "car"]
FEATURES = NUMERIC + LOW_CARD + HIGH_CARD
TARGET = "selling_price"
MIN_LISTINGS_FOR_FORM = 20

# Same car, spelled differently by different platforms.
MODEL_ALIASES = {
    "Kuv100": "KUV 100", "TUV300": "TUV 300", "GLA Class": "GLA", "Amaze 2nd Gen": "Amaze",
    "Figo Aspire": "Aspire", "Urban cruiser": "Urban Cruiser", "FRONX": "Fronx", "KWID": "Kwid",
    "EON": "Eon", "RediGO": "Redi-GO", "Ecosport": "EcoSport",
}


def load_and_clean(path: Path = DATA_PATH) -> tuple[pd.DataFrame, dict[str, int]]:
    """Load listings, drop repeats of the same physical car, and remove impossible rows."""
    raw = pd.read_csv(path)
    df = raw.dropna(subset=["brand", "model", "year", "km_driven", "fuel", "transmission", TARGET]).copy()
    missing = len(raw) - len(df)
    df["model"] = df["model"].replace(MODEL_ALIASES)
    df["age"] = df["listing_year"] - df["year"]

    # A car relisted on another platform or in a later snapshot must not land in both
    # the training and test split, so keep only its newest listing.
    before = len(df)
    df = df.sort_values(["listing_year", "source"], ascending=False, kind="stable").drop_duplicates(
        ["brand", "model", "year", "km_driven", "fuel", "transmission"]
    )
    repeats = before - len(df)

    before = len(df)
    df = df[
        df[TARGET].between(50_000, 10_000_000)
        & df["km_driven"].between(100, 400_000)
        & (df["age"] >= 0)
    ].reset_index(drop=True)
    df["car"] = df["brand"] + " " + df["model"]
    return df, {
        "raw_rows": len(raw), "missing_dropped": missing, "repeat_listings_removed": repeats,
        "out_of_range_removed": before - len(df), "cleaned_rows": len(df),
    }


def linear_features() -> ColumnTransformer:
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=10), LOW_CARD + HIGH_CARD),
    ])


def tree_features() -> ColumnTransformer:
    # TargetEncoder cross-fits internally (int cv=5 works across sklearn 1.6-1.10+).
    return ColumnTransformer([
        ("num", "passthrough", NUMERIC),
        ("low", OneHotEncoder(categories=[["CNG", "Diesel", "Electric", "Petrol"], ["Automatic", "Manual"]],
                              handle_unknown="ignore", sparse_output=False), LOW_CARD),
        ("high", TargetEncoder(target_type="continuous", cv=5, random_state=SEED), HIGH_CARD),
    ])


# Forcing price to fall with age/km/owners (monotonic_cst) was tested and rejected: cross-validated
# MAE rose from about 1.27 lakh to 1.42 lakh. Small what-if changes can therefore wobble.

def log_price(features: ColumnTransformer, regressor: Any) -> TransformedTargetRegressor:
    """Learn log(price) so a 10% miss costs the same on a 2 lakh and a 20 lakh car."""
    return TransformedTargetRegressor(
        Pipeline([("features", features), ("regressor", regressor)]), func=np.log, inverse_func=np.exp
    )


def candidates() -> list[tuple[str, Any, dict[str, list[Any]]]]:
    p = "regressor__regressor__"
    return [
        ("Linear Regression", log_price(linear_features(), LinearRegression()), {}),
        ("Decision Tree",
         log_price(tree_features(), DecisionTreeRegressor(random_state=SEED)),
         {p + "min_samples_leaf": [5, 10, 20], p + "max_depth": [10, 14, None]}),
        ("Random Forest",
         log_price(tree_features(), RandomForestRegressor(
             n_estimators=120, random_state=SEED, n_jobs=-1)),
         {p + "min_samples_leaf": [3, 5], p + "max_features": [0.6, 0.8]}),
    ]


def score(y: pd.Series, pred: np.ndarray) -> dict[str, float]:
    ape = np.abs(pred - y) / y
    return {
        "mae": round(float(mean_absolute_error(y, pred))),
        "rmse": round(float(root_mean_squared_error(y, pred))),
        "r2": round(float(r2_score(y, pred)), 4),
        "median_pct_error": round(float(np.median(ape)) * 100, 1),
    }


def calibrate_ranges(y: pd.Series, oof: np.ndarray) -> dict[str, list[float]]:
    """80% range: 10th-90th percentile of actual/predicted, measured out-of-fold per price band."""
    edges = np.quantile(oof, [0.2, 0.4, 0.6, 0.8])
    band = np.digitize(oof, edges)
    ratio = (y.to_numpy() / oof)
    lo = [round(float(np.quantile(ratio[band == b], 0.10)), 4) for b in range(5)]
    hi = [round(float(np.quantile(ratio[band == b], 0.90)), 4) for b in range(5)]
    return {"edges": [round(float(e)) for e in edges], "low": lo, "high": hi}


def price_range(pred: np.ndarray, cal: dict[str, list[float]]) -> tuple[np.ndarray, np.ndarray]:
    band = np.digitize(pred, cal["edges"])
    return pred * np.array(cal["low"])[band], pred * np.array(cal["high"])[band]


def form_schema(df: pd.DataFrame) -> dict[str, Any]:
    """Options offered in the form: only combinations that really occur in the listings."""
    brands: dict[str, Any] = {}
    for (brand, model), g in df.groupby(["brand", "model"]):
        if len(g) < MIN_LISTINGS_FOR_FORM:
            continue
        keep = lambda col: [k for k, n in g[col].value_counts().items() if n >= 3]
        brands.setdefault(brand, {})[model] = {
            "n": len(g), "years": [int(g["year"].min()), int(g["year"].max())],
            "fuels": keep("fuel"), "gears": keep("transmission"), "median": int(g[TARGET].median()),
        }
    return brands


def q(s: pd.Series) -> dict[str, int]:
    return {"n": len(s), "p25": int(s.quantile(.25)), "median": int(s.median()), "p75": int(s.quantile(.75))}


def market_data(df: pd.DataFrame) -> dict[str, Any]:
    """Every number behind the Market Insights charts."""
    mid = df[df["age"].between(3, 7)]
    base = mid[TARGET].median()
    brand = [{"brand": b, "index": round(float(g[TARGET].median() / base * 100)), **q(g[TARGET])}
             for b, g in mid.groupby("brand") if len(g) >= 60]
    top = df["brand"].value_counts().head(10).index.tolist()
    age = {name: [{"age": int(a), **q(g[TARGET])} for a, g in d[d["age"] <= 15].groupby("age") if len(g) >= 15]
           for name, d in [("All brands", df)] + [(b, df[df["brand"] == b]) for b in top]}
    bands = [0, 20_000, 40_000, 60_000, 80_000, 100_000, 150_000, 400_001]
    labels = ["0–20k", "20–40k", "40–60k", "60–80k", "80k–1L", "1–1.5L", "1.5L+"]
    km = {}
    for name, d in [("All ages", df), ("2–4 years old", df[df["age"].between(2, 4)]),
                    ("5–7 years old", df[df["age"].between(5, 7)]), ("8–10 years old", df[df["age"].between(8, 10)])]:
        cut = pd.cut(d["km_driven"], bands, labels=labels, right=False)
        km[name] = [{"band": l, **q(d.loc[cut == l, TARGET])} for l in labels if (cut == l).sum() >= 15]
    fuel = [{"fuel": f, "share": round(len(g) / len(df) * 100, 1), "median_age": int(g["age"].median()),
             "median_km": int(g["km_driven"].median()), **q(g[TARGET])} for f, g in df.groupby("fuel")]
    years = df[df["year"].between(2010, 2025)]
    gears = [{"year": int(y), "n": len(g), "automatic": round(float((g["transmission"] == "Automatic").mean() * 100), 1)}
             for y, g in years.groupby("year")]
    gear_price = {t: q(g[TARGET]) for t, g in mid.groupby("transmission")}
    return {
        "overview": {
            "listings": len(df), "brands": int(df["brand"].nunique()), "cars": int(df["car"].nunique()),
            "median_price": int(df[TARGET].median()), "median_km": int(df["km_driven"].median()),
            "median_age": int(df["age"].median()), "post_2020": int((df["year"] > 2020).sum()),
            "by_year": [{"year": int(y), "n": len(g), "median": int(g[TARGET].median())}
                        for y, g in df[df["year"] >= 2008].groupby("year")],
            "top_cars": [{"car": c, "n": int(n), "median": int(df.loc[df["car"] == c, TARGET].median())}
                         for c, n in df["car"].value_counts().head(8).items()],
        },
        "brand_index": sorted(brand, key=lambda r: -r["index"]), "brand_index_base": int(base),
        "age": age, "mileage": km, "fuel": sorted(fuel, key=lambda r: -r["n"]),
        "transmission": {"by_year": gears, "price_3_to_7_years": gear_price},
    }


def train_and_evaluate(verbose: bool = True) -> dict[str, Any]:
    MODELS_DIR.mkdir(exist_ok=True)
    df, stats = load_and_clean()
    X, y = df[FEATURES], df[TARGET]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED)
    cv = KFold(5, shuffle=True, random_state=SEED)

    rows, fitted = [], {}
    for name, est, grid in candidates():
        search = GridSearchCV(est, grid, cv=cv, refit="r2",
                              scoring={"r2": "r2", "mae": "neg_mean_absolute_error"}, n_jobs=1).fit(X_tr, y_tr)
        i, res = search.best_index_, search.cv_results_
        fitted[name] = search.best_estimator_
        rows.append({
            "model": name, **score(y_te, search.predict(X_te)),
            "cv_r2": round(float(res["mean_test_r2"][i]), 4), "cv_r2_std": round(float(res["std_test_r2"][i]), 4),
            "cv_mae": round(float(-res["mean_test_mae"][i])),
            "cv_folds_r2": [round(float(res[f"split{k}_test_r2"][i]), 4) for k in range(5)],
            "best_params": {k.split("__")[-1]: v for k, v in search.best_params_.items()},
        })
        if verbose:
            print(rows[-1], flush=True)

    best = max(rows, key=lambda r: r["cv_r2"])          # chosen without looking at the test split
    model = fitted[best["model"]]
    cal = calibrate_ranges(y_tr, cross_val_predict(model, X_tr, y_tr, cv=cv))
    pred = model.predict(X_te)
    lo, hi = price_range(pred, cal)
    coverage = round(float(((y_te >= lo) & (y_te <= hi)).mean() * 100), 1)

    perm = permutation_importance(model, X_te, y_te, n_repeats=5, random_state=SEED, scoring="r2")
    importance = sorted(({"feature": f, "r2_drop": round(float(m), 4), "std": round(float(s), 4)}
                         for f, m, s in zip(FEATURES, perm.importances_mean, perm.importances_std)),
                        key=lambda r: -r["r2_drop"])
    sample = np.random.default_rng(SEED).choice(len(y_te), 400, replace=False)

    payload = {
        "version": "3.0", "sklearn_version": sklearn.__version__, "random_state": SEED,
        "reference_year": int(df["listing_year"].max()),
        "dataset": {**stats, "train_rows": len(X_tr), "test_rows": len(X_te),
                    "year_min": int(df["year"].min()), "year_max": int(df["year"].max())},
        "models": rows, "selected": best["model"], "selection_rule": "highest 5-fold cross-validated R²",
        "range": {"target_pct": 80, "measured_test_coverage_pct": coverage, **cal},
        "importance": importance,
        "test_sample": [[int(a), int(p)] for a, p in zip(y_te.to_numpy()[sample], pred[sample])],
        "form": form_schema(df),
    }
    joblib.dump(model, MODEL_PATH, compress=3)
    METRICS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    MARKET_PATH.write_text(json.dumps(market_data(df), ensure_ascii=False, indent=1), encoding="utf-8")
    return payload


def rebuild_best_pipeline() -> Any:
    """Fast-fit the selected model from saved best_params when runtime sklearn differs."""
    MODELS_DIR.mkdir(exist_ok=True)
    df, _ = load_and_clean()
    X, y = df[FEATURES], df[TARGET]
    X_tr, _, y_tr, _ = train_test_split(X, y, test_size=0.2, random_state=SEED)

    best_params: dict[str, Any] = {"min_samples_leaf": 3, "max_features": 0.8}
    selected = "Random Forest"
    if METRICS_PATH.exists():
        saved = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        selected = saved.get("selected", selected)
        match = next((m for m in saved.get("models", []) if m.get("model") == selected), None)
        if match and isinstance(match.get("best_params"), dict):
            best_params = match["best_params"]

    if selected == "Linear Regression":
        est = log_price(linear_features(), LinearRegression())
    elif selected == "Decision Tree":
        est = log_price(tree_features(), DecisionTreeRegressor(random_state=SEED, **best_params))
    else:
        est = log_price(
            tree_features(),
            RandomForestRegressor(n_estimators=120, random_state=SEED, n_jobs=-1, **best_params),
        )

    est.fit(X_tr, y_tr)
    joblib.dump(est, MODEL_PATH, compress=3)
    return est


if __name__ == "__main__":
    out = train_and_evaluate()
    print("dataset:", out["dataset"])
    print("selected:", out["selected"], "| range:", out["range"])
    print("importance:", out["importance"])
