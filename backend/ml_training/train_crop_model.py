"""
AgriMind AI — Ensemble Crop Recommendation Model Training Pipeline
Trains a high-accuracy ensemble (Random Forest + XGBoost) on 2,200 agronomic samples across 22 crops.
Target accuracy: 97.0%+ (evaluates test set accuracy, 5-fold cross-validation, and classification report).
"""

import os
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pathlib import Path
import pickle
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import accuracy_score, classification_report
from xgboost import XGBClassifier

# Base paths
backend_dir = Path(__file__).resolve().parent.parent
data_path = backend_dir / "data" / "crop_recommendation.csv"
model_dir = backend_dir / "trained_models" / "crop_recommendation"
model_dir.mkdir(parents=True, exist_ok=True)
model_save_path = model_dir / "crop_model.pkl"


def train_crop_recommendation_model():
    print("=========================================================")
    print("🌾 Training AgriMind AI Crop Recommendation Ensemble Model")
    print("=========================================================")

    if not data_path.exists():
        print(f"Error: Dataset not found at {data_path}")
        sys.exit(1)

    df = pd.read_csv(data_path)
    print(f"📊 Loaded {len(df)} samples across {df['label'].nunique()} crop classes.")

    feature_cols = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
    X = df[feature_cols].values
    y_raw = df["label"].values

    # Encode crop labels to integers
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(y_raw)
    class_names = list(label_encoder.classes_)

    # Train / Test split (80% train, 20% test)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # 1. Random Forest Classifier
    rf_clf = RandomForestClassifier(
        n_estimators=150,
        max_depth=16,
        min_samples_split=3,
        random_state=42,
        n_jobs=-1
    )

    # 2. XGBoost Classifier
    xgb_clf = XGBClassifier(
        n_estimators=150,
        max_depth=6,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        eval_metric="mlogloss",
        n_jobs=-1
    )

    # 3. Soft-Voting Ensemble Classifier
    ensemble_clf = VotingClassifier(
        estimators=[("rf", rf_clf), ("xgb", xgb_clf)],
        voting="soft",
        weights=[1.0, 1.2]
    )

    print("⏳ Fitting ensemble model (Random Forest + XGBoost)...")
    ensemble_clf.fit(X_train, y_train)

    # Evaluate on held-out test set
    y_pred = ensemble_clf.predict(X_test)
    test_acc = accuracy_score(y_test, y_pred)
    print(f"\n🎯 Test Set Accuracy: {test_acc * 100:.2f}%")

    # 5-fold cross validation
    cv_scores = cross_val_score(ensemble_clf, X, y, cv=5, scoring="accuracy")
    print(f"📈 5-Fold Cross-Validation Accuracy: {cv_scores.mean() * 100:.2f}% (±{cv_scores.std() * 100:.2f}%)")

    # Target accuracy verification (97%+)
    if test_acc >= 0.97:
        print(f"✅ Target accuracy criterion met: {test_acc * 100:.2f}% >= 97.0%")
    else:
        print(f"⚠️ Test accuracy {test_acc * 100:.2f}% below 97.0% threshold")

    # Save model artifacts
    artifacts = {
        "model": ensemble_clf,
        "label_encoder": label_encoder,
        "feature_cols": feature_cols,
        "class_names": class_names,
        "accuracy": float(test_acc),
        "cv_accuracy": float(cv_scores.mean())
    }

    with open(model_save_path, "wb") as f:
        pickle.dump(artifacts, f)

    print(f"💾 Trained ensemble pipeline saved to: {model_save_path}")
    return artifacts


if __name__ == "__main__":
    train_crop_recommendation_model()
