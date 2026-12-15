"""
Training and evaluation pipeline for AutoValue — Used Car Price Estimator
(Case Study No. 191: Used Car Price Prediction System Using Machine Learning).

Loads the curated CarDekho dataset, cleans duplicates and extreme outliers,
splits into reproducible train/test sets without data leakage, builds
scikit-learn preprocessing + regression pipelines (Linear Regression,
Decision Tree Regressor, Random Forest Regressor), compares them on MAE,
RMSE, and R², computes feature importances, and saves the best pipeline
and measured metrics for the Streamlit application.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

RANDOM_STATE = 42
TEST_SIZE = 0.20

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "used_cars.csv"
MODELS_DIR = BASE_DIR / "legacy" / "models"
BEST_MODEL_PATH = MODELS_DIR / "best_model.pkl"
METRICS_PATH = MODELS_DIR / "model_metrics.json"

FEATURE_COLUMNS = ["brand", "year", "km_driven", "fuel", "transmission", "owner"]
CATEGORICAL_COLUMNS = ["brand", "fuel", "transmission", "owner"]
NUMERICAL_COLUMNS = ["year", "km_driven"]
TARGET_COLUMN = "selling_price"


def load_and_clean_data(data_path: Path = DATA_PATH) -> tuple[pd.DataFrame, dict[str, int]]:
    """Load dataset and remove missing values, exact duplicates, and invalid/extreme outliers."""
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset not found at {data_path}")

    df_raw = pd.read_csv(data_path)
    raw_rows = int(len(df_raw))

    required_cols = set(FEATURE_COLUMNS + [TARGET_COLUMN])
    missing_cols = required_cols - set(df_raw.columns)
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {sorted(missing_cols)}")

    # Drop rows with missing values in required modeling columns
    df = df_raw.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN]).copy()
    missing_dropped = raw_rows - int(len(df))

    # Strip whitespace on string columns for consistency
    for col in CATEGORICAL_COLUMNS:
        df[col] = df[col].astype(str).str.strip()

    # Remove exact duplicates
    before_dedup = int(len(df))
    df = df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = before_dedup - int(len(df))

    # Filter invalid / extreme outlier records (prices outside INR 30k-35L or unrealistic odometer)
    before_outlier = int(len(df))
    df = df[
        (df[TARGET_COLUMN] >= 30_000)
        & (df[TARGET_COLUMN] <= 3_500_000)
        & (df["km_driven"] >= 500)
        & (df["km_driven"] <= 350_000)
        & (df["year"] >= 1990)
        & (df["year"] <= 2025)
    ].reset_index(drop=True)
    outliers_removed = before_outlier - int(len(df))

    cleaning_stats = {
        "raw_rows": raw_rows,
        "missing_dropped": missing_dropped,
        "duplicates_removed": duplicates_removed,
        "outliers_removed": outliers_removed,
        "cleaned_rows": int(len(df)),
    }
    return df, cleaning_stats


def build_preprocessor() -> ColumnTransformer:
    """Create a leak-free ColumnTransformer for numerical scaling and one-hot encoding."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERICAL_COLUMNS),
            (
                "cat",
                OneHotEncoder(
                    handle_unknown="infrequent_if_exist",
                    min_frequency=5,
                    sparse_output=False,
                ),
                CATEGORICAL_COLUMNS,
            ),
        ],
        remainder="drop",
    )


def evaluate_predictions(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, and R² on the evaluation split."""
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 2),
        "rmse": round(float(root_mean_squared_error(y_true, y_pred)), 2),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
    }


def extract_encoded_importances(pipeline: Pipeline, top_n: int = 15) -> list[dict[str, Any]]:
    """Extract top feature importances from a fitted tree-based pipeline."""
    preprocessor: ColumnTransformer = pipeline.named_steps["preprocessor"]
    regressor = pipeline.named_steps["regressor"]
    if not hasattr(regressor, "feature_importances_"):
        return []

    feature_names = preprocessor.get_feature_names_out()
    importances = regressor.feature_importances_
    cleaned_names = [
        name.replace("num__", "").replace("cat__", "") for name in feature_names
    ]

    pairs = sorted(
        zip(cleaned_names, importances),
        key=lambda item: item[1],
        reverse=True,
    )[:top_n]
    return [
        {"feature": fname, "importance": round(float(imp), 4)}
        for fname, imp in pairs
    ]


def train_and_evaluate() -> dict[str, Any]:
    """Run full training, hyperparameter tuning, evaluation, and artifact export."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    df, cleaning_stats = load_and_clean_data(DATA_PATH)

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )

    models_config: list[tuple[str, Any, dict[str, list[Any]] | None]] = [
        ("Linear Regression", LinearRegression(), None),
        (
            "Decision Tree Regressor",
            DecisionTreeRegressor(random_state=RANDOM_STATE),
            {
                "regressor__max_depth": [5, 7, 9, 12, None],
                "regressor__min_samples_split": [2, 5, 10],
                "regressor__min_samples_leaf": [2, 4, 6],
            },
        ),
        (
            "Random Forest Regressor",
            RandomForestRegressor(random_state=RANDOM_STATE),
            {
                "regressor__n_estimators": [200, 300],
                "regressor__max_depth": [10, 14, 18, None],
                "regressor__min_samples_split": [2, 5],
                "regressor__min_samples_leaf": [1, 2, 4],
            },
        ),
    ]

    trained_pipelines: dict[str, Pipeline] = {}
    results: list[dict[str, Any]] = []

    for model_name, estimator, param_grid in models_config:
        start_time = time.perf_counter()
        base_pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("regressor", estimator),
            ]
        )

        if param_grid:
            search = GridSearchCV(
                estimator=base_pipeline,
                param_grid=param_grid,
                cv=5,
                scoring="r2",
                n_jobs=-1,
            )
            search.fit(X_train, y_train)
            fitted_pipeline = search.best_estimator_
            best_params = {
                k.replace("regressor__", ""): v for k, v in search.best_params_.items()
            }
            cv_r2 = round(float(search.best_score_), 4)
        else:
            base_pipeline.fit(X_train, y_train)
            fitted_pipeline = base_pipeline
            best_params = {}
            cv_r2 = None

        elapsed = round(time.perf_counter() - start_time, 3)
        y_pred = fitted_pipeline.predict(X_test)
        metrics = evaluate_predictions(y_test, y_pred)

        trained_pipelines[model_name] = fitted_pipeline
        results.append(
            {
                "model": model_name,
                "mae": metrics["mae"],
                "rmse": metrics["rmse"],
                "r2": metrics["r2"],
                "cv_r2": cv_r2,
                "best_params": best_params,
                "train_time_sec": elapsed,
            }
        )

    # Select best model strictly by highest test R² (tie-break by lowest RMSE)
    best_entry = max(results, key=lambda item: (item["r2"], -item["rmse"]))
    best_model_name = best_entry["model"]
    best_pipeline = trained_pipelines[best_model_name]

    # Save best complete preprocessing + model pipeline
    joblib.dump(best_pipeline, BEST_MODEL_PATH)

    # Compute permutation importance across the 6 raw input features on held-out test set
    perm = permutation_importance(
        best_pipeline,
        X_test,
        y_test,
        n_repeats=15,
        random_state=RANDOM_STATE,
        scoring="r2",
        n_jobs=-1,
    )
    perm_importances = sorted(
        [
            {
                "feature": col,
                "importance_mean": round(float(mean), 4),
                "importance_std": round(float(std), 4),
            }
            for col, mean, std in zip(
                FEATURE_COLUMNS, perm.importances_mean, perm.importances_std
            )
        ],
        key=lambda item: item["importance_mean"],
        reverse=True,
    )

    encoded_importances = extract_encoded_importances(best_pipeline, top_n=15)

    # Actual vs Predicted test records for diagnostics in app/reporting
    best_test_preds = best_pipeline.predict(X_test)
    actual_vs_pred = [
        {"actual": int(a), "predicted": int(round(p))}
        for a, p in zip(y_test.tolist(), best_test_preds.tolist())
    ]

    # Collect valid category values and dataset summary statistics
    brand_counts = df["brand"].value_counts().to_dict()
    schema_metadata = {
        "features": FEATURE_COLUMNS,
        "target": TARGET_COLUMN,
        "brands": sorted(df["brand"].unique().tolist()),
        "fuels": sorted(df["fuel"].unique().tolist()),
        "transmissions": sorted(df["transmission"].unique().tolist()),
        "owners": sorted(df["owner"].unique().tolist()),
        "year_min": int(df["year"].min()),
        "year_max": int(df["year"].max()),
        "km_min": int(df["km_driven"].min()),
        "km_max": int(df["km_driven"].max()),
        "brand_counts": {k: int(v) for k, v in brand_counts.items()},
    }

    dataset_summary = {
        **cleaning_stats,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "price_min": int(df[TARGET_COLUMN].min()),
        "price_max": int(df[TARGET_COLUMN].max()),
        "price_median": int(df[TARGET_COLUMN].median()),
        "price_mean": round(float(df[TARGET_COLUMN].mean()), 2),
        "currency": "INR",
        "source": (
            "CarDekho Used Cars Public Dataset (980-record reproducible sample, "
            "random_state=42)"
        ),
    }

    payload: dict[str, Any] = {
        "project_title": "Used Car Price Prediction System Using Machine Learning",
        "case_study_no": 191,
        "app_name": "AutoValue — Used Car Price Estimator",
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "dataset": dataset_summary,
        "schema": schema_metadata,
        "model_comparison": results,
        "best_model": best_entry,
        "permutation_importance": perm_importances,
        "encoded_feature_importance": encoded_importances,
        "test_actual_vs_predicted": actual_vs_pred,
    }

    with METRICS_PATH.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    return payload


if __name__ == "__main__":
    summary = train_and_evaluate()
    print("=== Dataset Summary ===")
    print(json.dumps(summary["dataset"], indent=2))
    print("\n=== Model Comparison ===")
    for row in summary["model_comparison"]:
        print(
            f"{row['model']:25s} | MAE: INR {row['mae']:,.0f} | "
            f"RMSE: INR {row['rmse']:,.0f} | R2: {row['r2']:.4f}"
        )
    print(f"\nSelected Best Model: {summary['best_model']['model']}")
    print(f"Saved pipeline to: {BEST_MODEL_PATH}")
    print(f"Saved metrics  to: {METRICS_PATH}")
