"""
AutoValue — Used Car Price Estimator
Case Study No. 191: Used Car Price Prediction System Using Machine Learning

Interactive Streamlit application backed by a Joblib-persisted scikit-learn
ColumnTransformer + RandomForestRegressor pipeline trained on a curated
980-record sample (922 cleaned records) of the CarDekho Used Cars dataset.
"""

from __future__ import annotations

import inspect
import json
import warnings
from pathlib import Path
from typing import Any

import altair as alt
import joblib
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "legacy" / "models" / "best_model.pkl"
METRICS_PATH = BASE_DIR / "legacy" / "models" / "model_metrics.json"
DATA_PATH = BASE_DIR / "data" / "used_cars.csv"

FEATURE_COLUMNS = ["brand", "year", "km_driven", "fuel", "transmission", "owner"]

# Restrained dark navy / charcoal palette
BG_PRIMARY = "#0B1120"
BG_CARD = "#111827"
BG_ELEVATED = "#162032"
BORDER_SUBTLE = "#1E293B"
TEXT_PRIMARY = "#F8FAFC"
TEXT_MUTED = "#94A3B8"
ACCENT_BLUE = "#38BDF8"
ACCENT_EMERALD = "#10B981"
ACCENT_AMBER = "#F59E0B"

st.set_page_config(
    page_title="AutoValue — Used Car Price Estimator",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def inject_custom_css() -> None:
    """Apply restrained dark navy/charcoal dashboard styling."""
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {BG_PRIMARY};
            color: {TEXT_PRIMARY};
        }}
        .block-container {{
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1220px;
        }}
        .av-header {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 12px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1.25rem;
        }}
        .av-badge {{
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: {ACCENT_BLUE};
            background-color: rgba(56, 189, 248, 0.10);
            border: 1px solid rgba(56, 189, 248, 0.25);
            padding: 0.22rem 0.65rem;
            border-radius: 999px;
            margin-bottom: 0.55rem;
        }}
        .av-title {{
            font-size: 1.9rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {TEXT_PRIMARY};
            margin: 0;
            line-height: 1.2;
        }}
        .av-subtitle {{
            font-size: 0.96rem;
            color: {TEXT_MUTED};
            margin-top: 0.45rem;
            margin-bottom: 0;
            line-height: 1.5;
        }}
        .av-kpi-card {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 10px;
            padding: 1rem 1.15rem;
            height: 100%;
        }}
        .av-kpi-label {{
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: {TEXT_MUTED};
            margin-bottom: 0.35rem;
        }}
        .av-kpi-value {{
            font-size: 1.38rem;
            font-weight: 700;
            color: {TEXT_PRIMARY};
            font-variant-numeric: tabular-nums;
        }}
        .av-kpi-note {{
            font-size: 0.78rem;
            color: {TEXT_MUTED};
            margin-top: 0.25rem;
        }}
        .av-section-card {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 12px;
            padding: 1.35rem 1.5rem;
            margin-bottom: 1rem;
        }}
        .av-price-box {{
            background-color: {BG_ELEVATED};
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 1rem;
        }}
        .av-price-label {{
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: {ACCENT_BLUE};
            margin-bottom: 0.3rem;
        }}
        .av-price-amount {{
            font-size: 2.35rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: {TEXT_PRIMARY};
            font-variant-numeric: tabular-nums;
            line-height: 1.15;
        }}
        .av-price-lakhs {{
            font-size: 0.98rem;
            color: {ACCENT_EMERALD};
            font-weight: 600;
            margin-top: 0.35rem;
        }}
        .av-spec-row {{
            display: flex;
            justify-content: space-between;
            padding: 0.52rem 0;
            border-bottom: 1px solid {BORDER_SUBTLE};
            font-size: 0.9rem;
        }}
        .av-spec-row:last-child {{
            border-bottom: none;
        }}
        .av-spec-key {{
            color: {TEXT_MUTED};
        }}
        .av-spec-val {{
            color: {TEXT_PRIMARY};
            font-weight: 600;
            font-variant-numeric: tabular-nums;
        }}
        .av-disclaimer {{
            background-color: rgba(245, 158, 11, 0.08);
            border: 1px solid rgba(245, 158, 11, 0.28);
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            color: #FDE68A;
            font-size: 0.86rem;
            line-height: 1.5;
            margin-top: 0.75rem;
        }}
        div[data-testid="stForm"] {{
            background-color: {BG_CARD};
            border: 1px solid {BORDER_SUBTLE};
            border-radius: 12px;
            padding: 1.35rem 1.5rem;
        }}
        div[data-testid="stFormSubmitButton"] button {{
            background-color: #0284C7;
            border: 1px solid {ACCENT_BLUE};
            color: {TEXT_PRIMARY};
            font-weight: 600;
        }}
        div[data-testid="stFormSubmitButton"] button:hover {{
            background-color: #0369A1;
            border-color: #7DD3FC;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 0.5rem;
            border-bottom: 1px solid {BORDER_SUBTLE};
            padding-bottom: 0.25rem;
        }}
        .stTabs [data-baseweb="tab"] {{
            background-color: transparent;
            color: {TEXT_MUTED};
            border-radius: 8px;
            padding: 0.5rem 1rem;
            font-weight: 600;
        }}
        .stTabs [aria-selected="true"] {{
            background-color: {BG_ELEVATED};
            color: {ACCENT_BLUE};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_inr(amount: float | int) -> str:
    """Format a numeric INR value using the Indian numbering system (e.g., ₹4,62,076)."""
    rounded = int(round(float(amount)))
    negative = rounded < 0
    s = str(abs(rounded))
    if len(s) <= 3:
        grouped = s
    else:
        last_three = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        grouped = ",".join(reversed(parts)) + "," + last_three
    return f"-₹{grouped}" if negative else f"₹{grouped}"


def format_lakhs(amount: float | int) -> str:
    """Format INR value in Lakhs for quick readability."""
    return f"₹{float(amount) / 100_000:.2f} Lakhs"


@st.cache_resource(show_spinner="Preparing ML prediction pipeline...")
def load_pipeline():
    """Load the saved Joblib pipeline, rebuilding if runtime scikit-learn version differs."""
    if MODEL_PATH.exists():
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                pipeline = joblib.load(MODEL_PATH)
            mismatch = any(
                "InconsistentVersionWarning" in type(w.message).__name__
                for w in caught
            )
            if not mismatch:
                return pipeline
        except Exception:
            pass

    from train_model_v2 import train_and_evaluate

    train_and_evaluate()
    load_metrics.clear()
    return joblib.load(MODEL_PATH)


@st.cache_data(show_spinner=False)
def load_metrics() -> dict[str, Any]:
    """Load measured training, validation, and schema metadata JSON."""
    if not METRICS_PATH.exists():
        raise FileNotFoundError(
            f"Model metrics not found at {METRICS_PATH}. Run `python train_model.py` first."
        )
    with METRICS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data(show_spinner=False)
def load_cleaned_dataset() -> pd.DataFrame:
    """Load and apply identical deterministic cleaning as train_model.py for EDA views."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}.")
    df = pd.read_csv(DATA_PATH)
    df = df.dropna(subset=FEATURE_COLUMNS + ["selling_price"]).copy()
    for col in ["brand", "fuel", "transmission", "owner"]:
        df[col] = df[col].astype(str).str.strip()
    df = df.drop_duplicates().reset_index(drop=True)
    df = df[
        (df["selling_price"] >= 30_000)
        & (df["selling_price"] <= 3_500_000)
        & (df["km_driven"] >= 500)
        & (df["km_driven"] <= 350_000)
        & (df["year"] >= 1990)
        & (df["year"] <= 2025)
    ].reset_index(drop=True)
    return df


def validate_inputs(
    brand: str,
    year: int,
    km_driven: int,
    fuel: str,
    transmission: str,
    owner: str,
    schema: dict[str, Any],
) -> tuple[list[str], list[str]]:
    """Validate user inputs against schema and realistic domain bounds.

    Returns (errors, warnings). Errors block prediction; warnings inform the user.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if not brand or brand not in schema["brands"]:
        errors.append("Please select a valid vehicle brand from the training schema.")
    if not fuel or fuel not in schema["fuels"]:
        errors.append("Please select a valid fuel type.")
    if not transmission or transmission not in schema["transmissions"]:
        errors.append("Please select a valid transmission type.")
    if not owner or owner not in schema["owners"]:
        errors.append("Please select a valid ownership history category.")

    if year < 1990 or year > 2025:
        errors.append(
            "Manufacturing year must be between 1990 and 2025. "
            f"Training data spans {schema['year_min']}–{schema['year_max']}."
        )
    elif year < schema["year_min"] or year > schema["year_max"]:
        warnings.append(
            f"Year {year} falls outside the observed dataset range "
            f"({schema['year_min']}–{schema['year_max']}); prediction extrapolates beyond training records."
        )

    if km_driven < 500 or km_driven > 350_000:
        errors.append(
            "Kilometres driven must be between 500 km and 350,000 km "
            "(matching the cleaned vehicle operating range)."
        )

    brand_count = schema.get("brand_counts", {}).get(brand, 0)
    if not errors and 0 < brand_count < 5:
        warnings.append(
            f"'{brand}' has only {brand_count} sample(s) in the cleaned dataset, so the encoder "
            "groups it under infrequent brands; treat this estimate with wider uncertainty."
        )

    return errors, warnings


def style_altair_chart(chart: alt.Chart) -> alt.Chart:
    """Apply consistent dark navy styling to Altair charts."""
    return (
        chart.configure_view(strokeWidth=0, fill="transparent")
        .configure_axis(
            gridColor="#1E293B",
            domainColor="#334155",
            tickColor="#334155",
            labelColor="#CBD5E1",
            titleColor="#94A3B8",
            labelFontSize=11,
            titleFontSize=12,
        )
        .configure_legend(
            labelColor="#CBD5E1",
            titleColor="#94A3B8",
        )
        .configure_title(
            color="#F8FAFC",
            fontSize=14,
            anchor="start",
        )
    )


_ALTAIR_HAS_WIDTH = "width" in inspect.signature(st.altair_chart).parameters


def render_altair_chart(chart: alt.Chart) -> None:
    """Render an Altair chart compatibly across Streamlit 1.50 and 1.68+."""
    styled = style_altair_chart(chart)
    if _ALTAIR_HAS_WIDTH:
        st.altair_chart(styled, width="stretch")
    else:
        st.altair_chart(styled, use_container_width=True)


def render_header_and_kpis(metrics: dict[str, Any]) -> None:
    """Render top application banner and project KPI strip."""
    ds = metrics["dataset"]
    best = metrics["best_model"]

    st.markdown(
        """
        <div class="av-header">
            <div class="av-badge">Case Study No. 191 · Academic ML System</div>
            <h1 class="av-title">AutoValue — Used Car Price Estimator</h1>
            <p class="av-subtitle">
                End-to-end vehicle resale valuation powered by a leak-free Scikit-learn
                <code>ColumnTransformer</code> + <strong>Random Forest Regressor</strong> pipeline,
                trained and evaluated on curated CarDekho Indian used-car market listings.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f"""
            <div class="av-kpi-card">
                <div class="av-kpi-label">Selected Model</div>
                <div class="av-kpi-value" style="font-size:1.15rem;color:{ACCENT_BLUE};">{best['model']}</div>
                <div class="av-kpi-note">5-fold CV R²: {best['cv_r2']:.4f}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="av-kpi-card">
                <div class="av-kpi-label">Test R² Score</div>
                <div class="av-kpi-value" style="color:{ACCENT_EMERALD};">{best['r2']:.4f}</div>
                <div class="av-kpi-note">Evaluated on {ds['test_rows']} held-out cars</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="av-kpi-card">
                <div class="av-kpi-label">Mean Absolute Error</div>
                <div class="av-kpi-value">{format_inr(best['mae'])}</div>
                <div class="av-kpi-note">RMSE: {format_inr(best['rmse'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="av-kpi-card">
                <div class="av-kpi-label">Curated Dataset</div>
                <div class="av-kpi-value">{ds['cleaned_rows']} Cars</div>
                <div class="av-kpi-note">{ds['raw_rows']} raw → {ds['duplicates_removed']} dupes, {ds['outliers_removed']} outliers removed</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_estimator_tab(pipeline: Any, metrics: dict[str, Any], df_clean: pd.DataFrame) -> None:
    """Render car input form, validation, real prediction result, and vehicle summary."""
    schema = metrics["schema"]
    best = metrics["best_model"]

    left_col, right_col = st.columns([1.1, 1.0], gap="large")

    with left_col:
        st.markdown("### Vehicle Specification Input")
        st.caption(
            "Enter all six schema attributes below. Inputs are validated against the "
            "training range before inference."
        )

        # Sort brands by frequency descending for convenient selection
        brands_by_freq = list(schema["brand_counts"].keys())
        default_brand_idx = brands_by_freq.index("Hyundai") if "Hyundai" in brands_by_freq else 0
        default_fuel_idx = schema["fuels"].index("Petrol") if "Petrol" in schema["fuels"] else 0
        default_trans_idx = (
            schema["transmissions"].index("Manual")
            if "Manual" in schema["transmissions"]
            else 0
        )
        default_owner_idx = (
            schema["owners"].index("First Owner")
            if "First Owner" in schema["owners"]
            else 0
        )

        with st.form("car_prediction_form"):
            c1, c2 = st.columns(2)
            with c1:
                brand = st.selectbox("Brand", options=brands_by_freq, index=default_brand_idx)
                year = st.number_input(
                    "Manufacturing Year",
                    min_value=1985,
                    max_value=2030,
                    value=2016,
                    step=1,
                    help=f"Dataset range: {schema['year_min']}–{schema['year_max']}",
                )
                fuel = st.selectbox("Fuel Type", options=schema["fuels"], index=default_fuel_idx)
            with c2:
                km_driven = st.number_input(
                    "Kilometres Driven",
                    min_value=0,
                    max_value=1_000_000,
                    value=45_000,
                    step=1_000,
                    help="Valid operating range: 500 – 350,000 km",
                )
                transmission = st.selectbox(
                    "Transmission", options=schema["transmissions"], index=default_trans_idx
                )
                owner = st.selectbox(
                    "Ownership History", options=schema["owners"], index=default_owner_idx
                )

            submitted = st.form_submit_button(
                "Predict Price",
                type="primary",
                width="stretch",
            )

    with right_col:
        st.markdown("### Estimated Valuation & Entered Profile")
        errors, warnings = validate_inputs(
            brand=brand,
            year=int(year),
            km_driven=int(km_driven),
            fuel=fuel,
            transmission=transmission,
            owner=owner,
            schema=schema,
        )

        if submitted and errors:
            for err in errors:
                st.error(err)
        else:
            if errors:
                for err in errors:
                    st.error(err)
            else:
                for warn in warnings:
                    st.warning(warn)

                input_df = pd.DataFrame(
                    [
                        {
                            "brand": brand,
                            "year": int(year),
                            "km_driven": int(km_driven),
                            "fuel": fuel,
                            "transmission": transmission,
                            "owner": owner,
                        }
                    ]
                )[FEATURE_COLUMNS]

                try:
                    predicted_price = float(pipeline.predict(input_df)[0])
                    predicted_price = max(predicted_price, 0.0)
                except Exception as exc:
                    st.error(f"Model inference failed: {exc}")
                    return

                mae = float(best["mae"])
                low_band = max(30_000.0, predicted_price - mae)
                high_band = predicted_price + mae

                st.markdown(
                    f"""
                    <div class="av-price-box">
                        <div class="av-price-label">Estimated Resale Value ({best['model']})</div>
                        <div class="av-price-amount">{format_inr(predicted_price)}</div>
                        <div class="av-price-lakhs">{format_lakhs(predicted_price)} · Typical error band (MAE): {format_inr(low_band)} – {format_inr(high_band)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Show entered car details alongside comparable dataset median
                brand_subset = df_clean[df_clean["brand"] == brand]
                brand_median_str = (
                    format_inr(brand_subset["selling_price"].median())
                    if len(brand_subset) > 0
                    else "N/A"
                )
                car_age = max(metrics["schema"]["year_max"] - int(year), 0)

                st.markdown(
                    f"""
                    <div class="av-section-card" style="padding:1rem 1.25rem;">
                        <div class="av-kpi-label" style="margin-bottom:0.6rem;">Entered Vehicle Summary</div>
                        <div class="av-spec-row"><span class="av-spec-key">Brand</span><span class="av-spec-val">{brand} (Dataset Median: {brand_median_str})</span></div>
                        <div class="av-spec-row"><span class="av-spec-key">Manufacturing Year</span><span class="av-spec-val">{int(year)} ({car_age} yrs relative to 2020)</span></div>
                        <div class="av-spec-row"><span class="av-spec-key">Kilometres Driven</span><span class="av-spec-val">{int(km_driven):,} km</span></div>
                        <div class="av-spec-row"><span class="av-spec-key">Fuel Type</span><span class="av-spec-val">{fuel}</span></div>
                        <div class="av-spec-row"><span class="av-spec-key">Transmission</span><span class="av-spec-val">{transmission}</span></div>
                        <div class="av-spec-row"><span class="av-spec-key">Ownership History</span><span class="av-spec-val">{owner}</span></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown(
            """
            <div class="av-disclaimer">
                <strong>Disclaimer:</strong> Predicted values are approximate statistical estimates
                derived from historical CarDekho listings (1996–2020) using six vehicle attributes
                (brand, year, kilometres driven, fuel, transmission, ownership). They do not
                account for specific model trims, engine displacement, accident history, or local
                dealer margins and are not guaranteed market prices.
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_model_analysis_tab(metrics: dict[str, Any]) -> None:
    """Render model comparison table, evaluation charts, and feature importance."""
    st.markdown("### Regression Model Comparison (Held-Out Test Set: 185 Vehicles)")
    comp_df = pd.DataFrame(metrics["model_comparison"])
    display_df = comp_df[["model", "mae", "rmse", "r2", "cv_r2", "train_time_sec"]].copy()
    display_df.columns = [
        "Algorithm",
        "MAE (INR)",
        "RMSE (INR)",
        "Test R²",
        "5-Fold CV R²",
        "Train Time (s)",
    ]
    display_df["MAE (INR)"] = display_df["MAE (INR)"].map(format_inr)
    display_df["RMSE (INR)"] = display_df["RMSE (INR)"].map(format_inr)
    display_df["5-Fold CV R²"] = display_df["5-Fold CV R²"].map(
        lambda v: f"{v:.4f}" if pd.notna(v) else "N/A (OLS)"
    )

    st.dataframe(display_df, width="stretch", hide_index=True)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        err_long = comp_df.melt(
            id_vars="model",
            value_vars=["mae", "rmse"],
            var_name="Metric",
            value_name="INR",
        )
        err_long["Metric"] = err_long["Metric"].str.upper()
        err_chart = (
            alt.Chart(err_long)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("model:N", title="Model", axis=alt.Axis(labelAngle=-10)),
                y=alt.Y("INR:Q", title="Prediction Error (INR)"),
                color=alt.Color(
                    "Metric:N",
                    scale=alt.Scale(domain=["MAE", "RMSE"], range=[ACCENT_BLUE, "#6366F1"]),
                ),
                xOffset="Metric:N",
                tooltip=[
                    alt.Tooltip("model:N", title="Model"),
                    alt.Tooltip("Metric:N", title="Metric"),
                    alt.Tooltip("INR:Q", title="Error (INR)", format=",.0f"),
                ],
            )
            .properties(title="Error Metrics by Model (Lower is Better)", height=310)
        )
        render_altair_chart(err_chart)

    with c2:
        r2_chart = (
            alt.Chart(comp_df)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, color=ACCENT_EMERALD)
            .encode(
                x=alt.X("model:N", title="Model", axis=alt.Axis(labelAngle=-10)),
                y=alt.Y("r2:Q", title="Test R² Score", scale=alt.Scale(domain=[0, 1])),
                tooltip=[
                    alt.Tooltip("model:N", title="Model"),
                    alt.Tooltip("r2:Q", title="Test R²", format=".4f"),
                ],
            )
            .properties(title="Explained Variance R² (Higher is Better)", height=310)
        )
        render_altair_chart(r2_chart)

    best = metrics["best_model"]
    st.info(
        f"**Why {best['model']} Was Selected:** It achieved the highest test R² ({best['r2']:.4f}) "
        f"and lowest error (MAE {format_inr(best['mae'])}, RMSE {format_inr(best['rmse'])}) by "
        "capturing non-linear depreciation curves and brand/fuel/transmission interactions without "
        "the high variance of a single Decision Tree."
    )

    st.divider()
    st.markdown("### Feature Importance & Diagnostic Plots")
    f1, f2 = st.columns(2, gap="large")

    with f1:
        perm_df = pd.DataFrame(metrics["permutation_importance"])
        perm_chart = (
            alt.Chart(perm_df)
            .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, color=ACCENT_BLUE)
            .encode(
                y=alt.Y("feature:N", sort="-x", title="Input Feature", axis=alt.Axis(labelOverlap=False)),
                x=alt.X("importance_mean:Q", title="Mean R² Drop When Permuted"),
                tooltip=[
                    alt.Tooltip("feature:N", title="Feature"),
                    alt.Tooltip("importance_mean:Q", title="Mean R² Drop", format=".4f"),
                    alt.Tooltip("importance_std:Q", title="Std Dev", format=".4f"),
                ],
            )
            .properties(title="Permutation Importance (6 Raw Features)", height=300)
        )
        render_altair_chart(perm_chart)

    with f2:
        avp_df = pd.DataFrame(metrics["test_actual_vs_predicted"])
        max_val = float(max(avp_df["actual"].max(), avp_df["predicted"].max())) * 1.05
        scatter = (
            alt.Chart(avp_df)
            .mark_circle(size=55, opacity=0.72, color=ACCENT_BLUE)
            .encode(
                x=alt.X("actual:Q", title="Actual Price (INR)", scale=alt.Scale(domain=[0, max_val])),
                y=alt.Y("predicted:Q", title="Predicted Price (INR)", scale=alt.Scale(domain=[0, max_val])),
                tooltip=[
                    alt.Tooltip("actual:Q", title="Actual (INR)", format=",.0f"),
                    alt.Tooltip("predicted:Q", title="Predicted (INR)", format=",.0f"),
                ],
            )
        )
        diag_df = pd.DataFrame({"x": [0, max_val], "y": [0, max_val]})
        diag_line = (
            alt.Chart(diag_df)
            .mark_line(strokeDash=[5, 4], color="#EF4444", strokeWidth=1.5)
            .encode(x="x:Q", y="y:Q")
        )
        avp_chart = (scatter + diag_line).properties(
            title="Test Set: Actual vs Predicted Selling Price", height=300
        )
        render_altair_chart(avp_chart)

    enc_df = pd.DataFrame(metrics["encoded_feature_importance"]).head(12)
    enc_chart = (
        alt.Chart(enc_df)
        .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, color="#6366F1")
        .encode(
            y=alt.Y("feature:N", sort="-x", title="Encoded Feature", axis=alt.Axis(labelOverlap=False)),
            x=alt.X("importance:Q", title="Gini Impurity Importance"),
            tooltip=[
                alt.Tooltip("feature:N", title="Encoded Feature"),
                alt.Tooltip("importance:Q", title="Importance", format=".4f"),
            ],
        )
        .properties(title="Top 12 Encoded Drivers (Random Forest Split Importance)", height=340)
    )
    render_altair_chart(enc_chart)


def render_dataset_overview_tab(metrics: dict[str, Any], df_clean: pd.DataFrame) -> None:
    """Render project overview, dataset provenance, EDA distributions, and data preview."""
    ds = metrics["dataset"]

    st.markdown("### Project Overview & Dataset Provenance")
    st.markdown(
        f"""
        - **Title:** {metrics['project_title']} (Case Study No. {metrics['case_study_no']})
        - **Dataset Source:** {ds['source']}
        - **Cleaning Pipeline:** {ds['raw_rows']} raw rows → {ds['missing_dropped']} missing rows dropped →
          {ds['duplicates_removed']} exact duplicates removed → {ds['outliers_removed']} extreme/invalid
          outliers removed → **{ds['cleaned_rows']} clean records** ({ds['train_rows']} train / {ds['test_rows']} test).
        - **Observed Price Range:** {format_inr(ds['price_min'])} to {format_inr(ds['price_max'])}
          (Median: {format_inr(ds['price_median'])}, Mean: {format_inr(ds['price_mean'])}).
        """
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        hist_chart = (
            alt.Chart(df_clean)
            .mark_bar(color=ACCENT_BLUE, cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
            .encode(
                x=alt.X("selling_price:Q", bin=alt.Bin(maxbins=24), title="Selling Price (INR)"),
                y=alt.Y("count():Q", title="Number of Vehicles"),
                tooltip=[alt.Tooltip("count():Q", title="Count")],
            )
            .properties(title="Selling Price Distribution (Cleaned Dataset)", height=300)
        )
        render_altair_chart(hist_chart)

    with c2:
        top_brands = df_clean["brand"].value_counts().head(10).index.tolist()
        brand_summary = (
            df_clean[df_clean["brand"].isin(top_brands)]
            .groupby("brand", as_index=False)
            .agg(median_price=("selling_price", "median"), count=("selling_price", "count"))
        )
        brand_chart = (
            alt.Chart(brand_summary)
            .mark_bar(color=ACCENT_EMERALD, cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
            .encode(
                y=alt.Y("brand:N", sort="-x", title="Brand (Top 10 by Volume)", axis=alt.Axis(labelOverlap=False)),
                x=alt.X("median_price:Q", title="Median Selling Price (INR)"),
                tooltip=[
                    alt.Tooltip("brand:N", title="Brand"),
                    alt.Tooltip("count:Q", title="Listings"),
                    alt.Tooltip("median_price:Q", title="Median Price (INR)", format=",.0f"),
                ],
            )
            .properties(title="Median Selling Price by Top 10 Brands", height=300)
        )
        render_altair_chart(brand_chart)

    c3, c4 = st.columns(2, gap="large")
    with c3:
        yr_chart = (
            alt.Chart(df_clean)
            .mark_circle(size=42, opacity=0.6)
            .encode(
                x=alt.X("year:Q", title="Manufacturing Year", scale=alt.Scale(zero=False)),
                y=alt.Y("selling_price:Q", title="Selling Price (INR)"),
                color=alt.Color(
                    "transmission:N",
                    scale=alt.Scale(domain=["Manual", "Automatic"], range=[ACCENT_BLUE, ACCENT_AMBER]),
                    title="Transmission",
                ),
                tooltip=[
                    alt.Tooltip("name:N", title="Vehicle"),
                    alt.Tooltip("year:Q", title="Year"),
                    alt.Tooltip("km_driven:Q", title="KM Driven", format=","),
                    alt.Tooltip("selling_price:Q", title="Price (INR)", format=",.0f"),
                ],
            )
            .properties(title="Manufacturing Year vs Selling Price", height=300)
        )
        render_altair_chart(yr_chart)

    with c4:
        fuel_summary = (
            df_clean.groupby(["fuel", "transmission"], as_index=False)
            .agg(avg_price=("selling_price", "mean"), count=("selling_price", "count"))
        )
        fuel_chart = (
            alt.Chart(fuel_summary)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("fuel:N", title="Fuel Type"),
                y=alt.Y("avg_price:Q", title="Average Selling Price (INR)"),
                color=alt.Color(
                    "transmission:N",
                    scale=alt.Scale(domain=["Manual", "Automatic"], range=[ACCENT_BLUE, ACCENT_AMBER]),
                    title="Transmission",
                ),
                xOffset="transmission:N",
                tooltip=[
                    alt.Tooltip("fuel:N", title="Fuel"),
                    alt.Tooltip("transmission:N", title="Transmission"),
                    alt.Tooltip("count:Q", title="Listings"),
                    alt.Tooltip("avg_price:Q", title="Mean Price (INR)", format=",.0f"),
                ],
            )
            .properties(title="Average Price by Fuel Type & Transmission", height=300)
        )
        render_altair_chart(fuel_chart)

    with st.expander("Preview Cleaned Dataset Sample (First 25 Records)"):
        st.dataframe(df_clean.head(25), width="stretch", hide_index=True)


def main() -> None:
    """Entrypoint for the AutoValue Streamlit application."""
    inject_custom_css()

    try:
        pipeline = load_pipeline()
        metrics = load_metrics()
        df_clean = load_cleaned_dataset()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()

    render_header_and_kpis(metrics)

    tab_predict, tab_models, tab_data = st.tabs(
        [
            "Price Estimator",
            "Model Evaluation & Feature Importance",
            "Dataset Overview & EDA",
        ]
    )

    with tab_predict:
        render_estimator_tab(pipeline, metrics, df_clean)
    with tab_models:
        render_model_analysis_tab(metrics)
    with tab_data:
        render_dataset_overview_tab(metrics, df_clean)


if __name__ == "__main__":
    main()
