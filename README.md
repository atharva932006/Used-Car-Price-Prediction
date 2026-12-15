# AutoValue — Used Car Price Estimator
**Used Car Price Prediction System Using Machine Learning (Case Study No. 191)**

An end-to-end academic machine learning system that predicts Indian used car resale prices (in INR) from vehicle specifications, backed by a leak-free Scikit-learn preprocessing and regression pipeline and an interactive Streamlit web dashboard.

- **Live Deployed App:** [https://autovalue-used-car-price-estimator.streamlit.app/](https://autovalue-used-car-price-estimator.streamlit.app/)
- **GitHub Repository:** [https://github.com/atharva932006/Used-Car-Price-Prediction](https://github.com/atharva932006/Used-Car-Price-Prediction)

---

## 1. Problem Statement & Objectives
Estimating the fair resale value of a pre-owned vehicle is challenging due to non-linear depreciation across manufacturing year, odometer mileage, fuel powertrain, transmission type, brand equity, and ownership history. This project builds a reproducible regression pipeline and interactive decision-support web application (**AutoValue**) to:
1. Clean and explore ~980 real-world Indian used car records across key pricing dimensions.
2. Train and rigorously benchmark **Linear Regression**, **Decision Tree Regressor**, and **Random Forest Regressor** on identical train/test splits using **MAE**, **RMSE**, and **R²**.
3. Analyse feature importance to quantify the primary drivers of used car valuation.
4. Persist the best preprocessing-plus-model pipeline using **Joblib** (`models/best_model.pkl`).
5. Serve real-time INR valuations, input validation, model metrics, and EDA insights via a modern **Streamlit** dashboard (`app.py`).

---

## 2. Dataset Provenance, Cleaning & Limitations
- **Source:** Curated 980-record reproducible sample (`random_state=42`) extracted from the publicly available **CarDekho Used Cars Dataset** (`CAR DETAILS FROM CAR DEKHO.csv`, Indian used-car listings in INR). No synthetic records were fabricated.
- **Schema:**
  - Input features (6): `brand`, `year` (manufacturing year), `km_driven` (kilometres driven), `fuel`, `transmission`, `owner` (ownership history).
  - Target: `selling_price` (INR).
  - Reference column preserved in CSV: `name` (full vehicle listing title, excluded from model inputs to match the 6-feature UI schema).
- **Data Cleaning Summary (`train_model.py` & Notebook):**
  - Raw sampled records: **980**
  - Missing values dropped: **0**
  - Exact duplicate records removed: **51**
  - Extreme/invalid outliers removed (`selling_price` outside ₹30,000–₹35,00,000 or `km_driven` outside 500–350,000 km): **7**
  - Final cleaned modeling dataset: **922 vehicles** (1996–2020; ₹35,000 to ₹28,00,000; Median ₹3,50,000; Mean ₹4,62,076).
- **Limitations:**
  - The 6-feature schema omits granular trim/model-line details (e.g., *Maruti Alto* vs *Maruti Vitara Brezza*), engine displacement (cc), accident history, and city/state demand.
  - Historical listings span 1996–2020 and reflect past Indian market pricing rather than post-2020 inflation.
  - Ultra-rare brands (< 5 records, e.g., Jaguar, Land Rover, Volvo) are grouped by `OneHotEncoder(min_frequency=5)` and therefore carry wider prediction uncertainty.

---

## 3. Preprocessing, EDA & Methodology
- **Exploratory Data Analysis (`notebooks/EDA_and_Model_Training.ipynb`):**
  - Selling prices are strongly right-skewed (median ₹3.50L vs mean ₹4.62L).
  - Newer manufacturing years (`year`), `Automatic` transmission, `Diesel` fuel, and premium brands (`Toyota`, `Audi`, `BMW`) command substantially higher median resale prices.
  - Higher `km_driven` and multiple prior owners (`Second`/`Third`/`Fourth & Above Owner`) correlate with lower resale valuation.
- **Leak-Free Pipeline:**
  - Stratified/reproducible 80/20 split (`737` training / `185` test records, `random_state=42`) performed **before** fitting any scaler or encoder.
  - `ColumnTransformer`:
    - Numerical (`year`, `km_driven`): `StandardScaler()`.
    - Categorical (`brand`, `fuel`, `transmission`, `owner`): `OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=5, sparse_output=False)`.
  - Hyperparameter tuning performed via **5-fold GridSearchCV** exclusively on the 737 training rows.

---

## 4. Measured Model Comparison & Selection
All three models were evaluated on the exact same 185-vehicle held-out test set:

| Algorithm | Best Tuned Hyperparameters | 5-Fold CV R² | Test MAE (INR) | Test RMSE (INR) | Test R² |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Random Forest Regressor** | `n_estimators=200, max_depth=10, min_samples_split=5, min_samples_leaf=1` | **0.6531** | **₹1,42,461** | **₹2,16,536** | **0.7072** |
| Linear Regression (OLS) | Default | N/A | ₹1,55,184 | ₹2,41,397 | 0.6361 |
| Decision Tree Regressor | `max_depth=7, min_samples_split=2, min_samples_leaf=6` | 0.5190 | ₹1,65,791 | ₹2,53,290 | 0.5993 |

### Why Random Forest Regressor Was Selected
- Achieved the **highest Test R² (0.7072)** and **lowest MAE (₹1,42,461)** and **RMSE (₹2,16,536)** across all candidates.
- Captures non-linear vehicle depreciation and brand × fuel × transmission interactions that Linear Regression misses, while bagging across 200 trees eliminates the overfitting/high variance seen in a single Decision Tree.

### Feature Importance Findings (Permutation Importance on Test Set)
1. **`year`** (Mean R² drop: `0.4002`) — Dominant depreciation driver.
2. **`fuel`** (`0.3143`) — Diesel vs Petrol/CNG segment separation.
3. **`transmission`** (`0.2989`) — Automatic vehicles command a substantial price premium.
4. **`brand`** (`0.1482`) — Brand tier separation (mass-market vs SUV/luxury).
5. **`km_driven`** (`0.0709`) — Usage wear adjustment.
6. **`owner`** (`0.0072`) — Minor secondary depreciation signal once year and mileage are controlled.

---

## 5. Project Structure
```text
Used-Car-Price-Prediction/
├── .streamlit/
│   └── config.toml
├── app.py
├── train_model.py
├── requirements.txt
├── README.md
├── REPORT.md
├── data/
│   └── used_cars.csv
├── notebooks/
│   └── EDA_and_Model_Training.ipynb
├── models/
│   ├── best_model.pkl
│   └── model_metrics.json
└── screenshots/
```

---

## 6. Installation & Local Execution

1. **Clone / open the project folder:**
   ```bash
   cd Used-Car-Price-Prediction
   ```
2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # macOS / Linux
   # .venv\Scripts\activate         # Windows PowerShell
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Train & evaluate models (regenerates `models/best_model.pkl` & `models/model_metrics.json`):**
   ```bash
   python train_model.py
   ```
5. **Run the Streamlit application:**
   ```bash
   streamlit run app.py
   ```
6. **Open the Jupyter Notebook (optional):**
   ```bash
   jupyter notebook notebooks/EDA_and_Model_Training.ipynb
   ```

---

## 7. Deployment on Streamlit Community Cloud
- **Verified Live URL:** [https://autovalue-used-car-price-estimator.streamlit.app/](https://autovalue-used-car-price-estimator.streamlit.app/)
- **Repository:** `atharva932006/Used-Car-Price-Prediction` (`main` branch, main file `app.py`)

To redeploy or fork your own instance:
1. Push the `Used-Car-Price-Prediction` folder contents to a GitHub repository (`main` branch) including `models/best_model.pkl`, `models/model_metrics.json`, `data/used_cars.csv`, `requirements.txt`, and `app.py`.
2. Sign in to [share.streamlit.io](https://share.streamlit.io/) with your GitHub account.
3. Click **New app**, select your repository and branch (`main`), and set **Main file path** to `app.py`.
4. Click **Deploy** — Streamlit Cloud installs `requirements.txt` and launches **AutoValue** at your public `*.streamlit.app` URL. (If the cloud runtime uses a newer `scikit-learn` version than the pickled model, `app.py` automatically rebuilds the pipeline on cold start via `train_model.py`.)
