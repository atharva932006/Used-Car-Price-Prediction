"""AutoValue 3.0: Streamlit entry point.

Streamlit hosts the page, holds the Joblib pipeline and runs every prediction.
The interface in frontend/ is a Streamlit component: it sends the car's details
here and draws whatever this script returns.
"""
from __future__ import annotations

import json
import logging
import warnings
from pathlib import Path

import joblib
import streamlit as st
import streamlit.components.v1 as components

from train_model import (
    MARKET_PATH,
    METRICS_PATH,
    MODEL_PATH,
    load_and_clean,
    rebuild_best_pipeline,
    train_and_evaluate,
)
from valuation import validate, value_car

BASE_DIR = Path(__file__).resolve().parent
log = logging.getLogger("autovalue")

st.set_page_config(page_title="AutoValue | What is your car really worth?", page_icon="🟧", layout="wide",
                   initial_sidebar_state="collapsed")

# Hand the whole window to the component and stop Streamlit dimming it while Python works.
st.markdown("""
<style>
html, body, .stApp { background:#080808 !important; overflow:hidden !important; }
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stSidebar"], footer { display:none !important; }
.block-container { padding:0 !important; max-width:100% !important; }
.stApp iframe { position:fixed !important; inset:0 !important; width:100vw !important;
  height:100vh !important; height:100dvh !important; border:0 !important; z-index:10; }
.stApp :has(iframe) { transform:none !important; contain:none !important; container-type:normal !important;
  filter:none !important; }
[data-stale="true"], .stale-element { opacity:1 !important; transition:none !important; }
</style>
""", unsafe_allow_html=True)

autovalue = components.declare_component("autovalue", path=str(BASE_DIR / "frontend"))


@st.cache_resource(show_spinner="Starting AutoValue…")
def load_pipeline():
    """Load the saved pipeline; rebuild fast if scikit-learn's version differs."""
    if MODEL_PATH.exists() and METRICS_PATH.exists() and MARKET_PATH.exists():
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                pipeline = joblib.load(MODEL_PATH)
            if not any(w.category.__name__ == "InconsistentVersionWarning" for w in caught):
                return pipeline
        except Exception:
            log.exception("Saved pipeline could not be loaded; rebuilding")
        return rebuild_best_pipeline()
    train_and_evaluate(verbose=False)
    return joblib.load(MODEL_PATH)


@st.cache_data(show_spinner=False)
def load_page_data() -> dict:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return {"metrics": metrics, "market": json.loads(MARKET_PATH.read_text(encoding="utf-8"))}


@st.cache_data(show_spinner=False)
def load_listings():
    return load_and_clean()[0]


pipeline = load_pipeline()      # first: a retrain refreshes the two JSON files read next
page = load_page_data()

# The component's latest message is already in session state when the rerun starts.
request = st.session_state.get("autovalue")
if isinstance(request, dict) and request.get("id") and request["id"] != st.session_state.get("answered"):
    reply: dict = {"id": request["id"]}
    car, errors = validate(request.get("car"), page["metrics"])
    if errors:
        reply["errors"] = errors
    else:
        try:
            reply["valuation"] = value_car(car, pipeline, page["metrics"], load_listings())
        except Exception:
            log.exception("Valuation failed")
            reply["errors"] = {"form": "The valuation didn't finish. Try again."}
    st.session_state["answered"] = request["id"]
    st.session_state["reply"] = reply

autovalue(page=page, reply=st.session_state.get("reply"), key="autovalue", default=None)
