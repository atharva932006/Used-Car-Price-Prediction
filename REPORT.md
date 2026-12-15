# Project Report — Case Study No. 191
## Used Car Price Prediction System Using Machine Learning (*AutoValue*)

### 1. Executive Summary & Objective
**AutoValue** is an end-to-end supervised regression system built to estimate Indian used-car resale prices (in INR) from six vehicle attributes: `brand`, `year`, `km_driven`, `fuel`, `transmission`, and `owner`. Accurate used-car valuation reduces information asymmetry between buyers and sellers by replacing subjective heuristics with data-driven depreciation modeling.

### 2. Dataset & Preprocessing
- **Dataset:** Reproducible 980-record sample (`random_state=42`) from the public **CarDekho Used Cars Dataset** (`CAR DETAILS FROM CAR DEKHO.csv`).
- **Cleaning:** Zero missing values were found; **51 exact duplicates** and **7 extreme/invalid outliers** (`selling_price` outside ₹30,000–₹35,00,000 or `km_driven` outside 500–350,000 km) were removed, yielding **922 clean records** (1996–2020; median price ₹3,50,000; mean price ₹4,62,076).
- **Pipeline Architecture (Zero Leakage):** After an 80/20 split (`737` train / `185` test, `random_state=42`), a Scikit-learn `ColumnTransformer` applied `StandardScaler` to numerical features (`year`, `km_driven`) and `OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=5)` to categorical features (`brand`, `fuel`, `transmission`, `owner`).

### 3. Exploratory Data Analysis & Feature Drivers
EDA revealed strong right-skew in resale prices, rapid non-linear depreciation with vehicle age, substantial valuation premiums for `Automatic` transmissions and `Diesel` powertrains, and sharp tier separation across brands (`Toyota`, `Audi`, `BMW` vs mass-market hatchbacks). Permutation importance on the held-out test set confirmed **`year` (0.4002)**, **`fuel` (0.3143)**, **`transmission` (0.2989)**, and **`brand` (0.1482)** as the top predictors, followed by `km_driven` (0.0709) and `owner` (0.0072).

### 4. Model Comparison & Final Selection
Three regression algorithms were trained on identical preprocessed splits, with Decision Tree and Random Forest tuned via 5-fold cross-validation (`GridSearchCV` on training data only):

| Model | Test MAE (INR) | Test RMSE (INR) | Test R² |
| :--- | :---: | :---: | :---: |
| **Random Forest Regressor (Selected)** | **₹1,42,461** | **₹2,16,536** | **0.7072** |
| Linear Regression | ₹1,55,184 | ₹2,41,397 | 0.6361 |
| Decision Tree Regressor | ₹1,65,791 | ₹2,53,290 | 0.5993 |

**Selection Justification:** **Random Forest Regressor** (`n_estimators=200`, `max_depth=10`, `min_samples_split=5`, `min_samples_leaf=1`) outperformed both Linear Regression and Decision Tree Regressor on every evaluation metric by modeling non-linear depreciation and feature interactions while avoiding single-tree overfitting. The complete preprocessing-plus-model pipeline was persisted via Joblib (`models/best_model.pkl`).

### 5. Application Delivery & Limitations
The **AutoValue** Streamlit web application (`app.py`) loads `models/best_model.pkl` for real-time INR predictions, validates user inputs against training schema bounds, displays entered vehicle details alongside estimated valuation and MAE error band, and presents model metrics, feature importance, and EDA charts with an explicit market-estimate disclaimer.

**Key Limitations:** Because the 6-feature schema excludes specific car model/trim names (e.g., *Alto* vs *Vitara Brezza*), engine capacity, and physical condition, intra-brand variance caps R² at ~0.71, and historical listings (1996–2020) require periodic retraining for current market inflation.
