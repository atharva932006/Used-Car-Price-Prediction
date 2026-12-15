# AutoValue 3.0

**Your car. Your value. Your next move.**

Estimates the asking price of a used car in India. A custom full-screen interface runs inside Streamlit, and every price comes from a scikit-learn pipeline in Python. Case Study No. 191, Used Car Price Prediction System Using Machine Learning.

![AutoValue home](screenshots/v3/01_home.png)

## Run it

Needs Python 3.11 or newer.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Retrain (about a minute): `python train_model.py`. Test: `python -m unittest discover tests`.

## Results

33,648 listings after cleaning, split 80/20. The winner is the best 5-fold cross-validated R² on the training split. The test split (6,730 cars) is scored once.

| Model | CV R² | Test R² | Test MAE | Test RMSE | Median error |
|---|---|---|---|---|---|
| **Random Forest (selected)** | **0.889** | **0.907** | **₹1,22,297** | **₹2,68,385** | **12.0%** |
| Decision Tree | 0.859 | 0.866 | ₹1,41,683 | ₹3,21,468 | 13.3% |
| Linear Regression | 0.841 | 0.882 | ₹1,28,253 | ₹3,01,685 | 12.5% |

The price range shown is an 80% range set from cross-validation errors. On the test split it held 80.4% of cars.

These scores are not directly comparable with version 2 (R² 0.707 on 185 cars): the data, features and prices all changed.

## What changed from version 2

| | Version 2 | Version 3 |
|---|---|---|
| Listings | 922, up to model year 2020 | 33,648, up to model year 2026 (11,511 built after 2020) |
| Car model used as an input | No | Yes, the strongest input |
| Winner picked on | Test split | Cross-validation |
| Price range | ± average error for every car | 80% range measured by price band |

Version 2 still runs: `pip install -r requirements-dev.txt`, then `streamlit run legacy/app_v2.py`.

## How it fits together

```
app.py              Streamlit entry: loads the model, answers valuation requests
valuation.py        Input checks, prediction, what-ifs, nearby listings
train_model.py      Cleaning, three models, cross-validation, metrics, chart data
frontend/           The interface (HTML, CSS, JavaScript; no build step)
models/             Saved pipeline, metrics and chart data
data/               Original and 2025-26 listings (see DATA_SOURCES.md)
notebooks/          Original notebook and the 3.0 notebook
legacy/             Version 2 app, training script and model
tests/              Checks on inference, validation and data
```

The interface is a Streamlit component. It sends the car's details to Python with `setComponentValue`; Streamlit reruns `app.py`, which validates them, predicts and passes the result back.

## Deploy

Push to the branch your Streamlit Community Cloud app watches and keep `app.py` as the main file. Choose Python 3.11 or newer in the app's advanced settings. If the installed scikit-learn can't load the saved model, the app retrains from the bundled data on first start.

## Limits

- Prices are asking prices, not final sale prices.
- Trim, city, condition, service history and accidents are not inputs.
- Errors are larger for cars under ₹3 lakh (median 19%) and over ₹20 lakh (15%).
- Small "what if" changes can wobble, so the app shows changes under 4% as "Little change".
- Very recent cars are thin in the data: 12 from 2026 before cleaning.
