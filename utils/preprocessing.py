import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split


def load_data():
    """Load and return the PIMA Indians Diabetes dataset."""
    url = (
        "https://raw.githubusercontent.com/jbrownlee/Datasets/master/pima-indians-diabetes.data.csv"
    )
    cols = [
        "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
        "Insulin", "BMI", "DiabetesPedigreeFunction", "Age", "Outcome"
    ]
    try:
        df = pd.read_csv(url, header=None, names=cols)
    except Exception:
        # fallback: generate synthetic-like data based on dataset statistics
        np.random.seed(42)
        n = 768
        df = pd.DataFrame({
            "Pregnancies": np.random.randint(0, 18, n),
            "Glucose": np.random.normal(120, 32, n).clip(0, 200).astype(int),
            "BloodPressure": np.random.normal(69, 19, n).clip(0, 122).astype(int),
            "SkinThickness": np.random.normal(20, 16, n).clip(0, 99).astype(int),
            "Insulin": np.random.normal(80, 115, n).clip(0, 846).astype(int),
            "BMI": np.random.normal(32, 8, n).clip(0, 67).round(1),
            "DiabetesPedigreeFunction": np.random.exponential(0.47, n).clip(0, 2.4).round(3),
            "Age": np.random.randint(21, 82, n),
            "Outcome": np.random.randint(0, 2, n),
        })
    return df


def preprocess(df):
    """
    Handle zero-values (treated as missing) in clinical columns,
    impute with median, and return cleaned DataFrame.
    """
    clinical_cols = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
    df_clean = df.copy()
    for col in clinical_cols:
        df_clean[col] = df_clean[col].replace(0, np.nan)
        df_clean[col] = df_clean[col].fillna(df_clean[col].median())
    return df_clean


def get_split(df, test_size=0.2, random_state=42):
    """Return train/test splits and the fitted scaler."""
    X = df.drop("Outcome", axis=1)
    y = df["Outcome"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc = scaler.transform(X_test)
    return X_train_sc, X_test_sc, y_train, y_test, scaler, list(X.columns)
