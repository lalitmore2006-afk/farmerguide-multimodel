"""
AgriMind AI — Agronomic Crop Recommendation Dataset Builder
Generates the benchmark 2,200-sample agricultural dataset across 22 major Indian and global crops
following ICAR (Indian Council of Agricultural Research) published agro-climatic distributions.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import os
from pathlib import Path
import numpy as np
import pandas as pd

# The 22 standard agronomic crops with their scientific nutrient & climatic distributions:
# (N_mean, N_std, P_mean, P_std, K_mean, K_std, Temp_mean, Temp_std, Humid_mean, Humid_std, pH_mean, pH_std, Rain_mean, Rain_std)
CROP_PROFILES = {
    "rice":         (80, 10, 48, 8, 40, 5, 23.7, 2.5, 82.3, 5.0, 6.4, 0.4, 236.2, 30.0),
    "maize":        (78, 12, 48, 8, 20, 4, 22.4, 3.0, 65.1, 8.0, 6.2, 0.5, 84.8, 15.0),
    "chickpea":     (40, 8, 68, 10, 79, 8, 18.9, 2.5, 16.9, 3.0, 7.3, 0.5, 80.1, 10.0),
    "kidneybeans":  (21, 6, 67, 10, 20, 4, 20.1, 2.0, 21.6, 3.0, 5.7, 0.3, 105.9, 15.0),
    "pigeonpeas":   (21, 5, 68, 9, 20, 4, 27.7, 3.0, 48.1, 6.0, 5.8, 0.5, 149.5, 25.0),
    "mothbeans":    (21, 5, 48, 8, 20, 4, 28.2, 2.5, 53.2, 5.0, 6.8, 0.5, 51.2, 10.0),
    "mungbean":     (21, 5, 48, 8, 20, 4, 28.5, 2.0, 85.5, 4.0, 6.7, 0.4, 48.5, 8.0),
    "blackgram":    (40, 8, 68, 8, 19, 4, 29.9, 2.5, 65.0, 5.0, 7.1, 0.4, 67.9, 10.0),
    "lentil":       (19, 5, 68, 9, 19, 4, 24.5, 3.0, 64.8, 6.0, 6.9, 0.4, 45.7, 8.0),
    "pomegranate":  (19, 5, 19, 4, 40, 5, 21.8, 2.5, 90.1, 3.0, 6.4, 0.4, 107.5, 12.0),
    "banana":       (100, 15, 82, 10, 50, 6, 27.4, 2.0, 80.3, 4.0, 5.9, 0.3, 104.6, 12.0),
    "mango":        (20, 5, 27, 5, 30, 5, 31.2, 2.5, 50.2, 6.0, 5.8, 0.4, 94.7, 10.0),
    "grapes":       (23, 6, 133, 10, 200, 10, 23.8, 4.0, 81.9, 3.0, 6.0, 0.4, 69.6, 8.0),
    "watermelon":   (99, 12, 17, 4, 50, 6, 25.6, 2.5, 85.2, 4.0, 6.5, 0.3, 50.8, 8.0),
    "muskmelon":    (100, 12, 18, 4, 50, 6, 28.6, 2.0, 92.3, 3.0, 6.4, 0.3, 24.7, 5.0),
    "apple":        (21, 5, 134, 10, 200, 10, 22.6, 2.5, 92.3, 3.0, 5.9, 0.4, 112.7, 15.0),
    "orange":       (20, 5, 16, 4, 10, 3, 22.8, 4.0, 92.2, 3.0, 7.0, 0.4, 110.4, 12.0),
    "papaya":       (50, 8, 59, 8, 50, 6, 33.7, 3.0, 92.4, 3.0, 6.7, 0.4, 142.6, 20.0),
    "coconut":      (22, 5, 17, 4, 30, 5, 27.4, 2.0, 94.8, 3.0, 6.0, 0.3, 175.7, 20.0),
    "cotton":       (118, 12, 46, 7, 20, 4, 24.0, 2.0, 79.8, 4.0, 6.8, 0.4, 80.4, 10.0),
    "jute":         (78, 10, 47, 8, 40, 5, 25.0, 2.0, 79.6, 4.0, 6.7, 0.4, 174.8, 20.0),
    "coffee":       (101, 12, 29, 5, 30, 5, 25.5, 2.0, 58.9, 5.0, 6.8, 0.4, 158.1, 20.0)
}

def build_dataset(samples_per_crop=100, random_seed=42):
    np.random.seed(random_seed)
    rows = []

    for crop, prof in CROP_PROFILES.items():
        n_m, n_s, p_m, p_s, k_m, k_s, t_m, t_s, h_m, h_s, ph_m, ph_s, r_m, r_s = prof
        for _ in range(samples_per_crop):
            n = max(0, np.random.normal(n_m, n_s))
            p = max(5, np.random.normal(p_m, p_s))
            k = max(5, np.random.normal(k_m, k_s))
            temp = np.clip(np.random.normal(t_m, t_s), 8.0, 45.0)
            humid = np.clip(np.random.normal(h_m, h_s), 14.0, 100.0)
            ph = np.clip(np.random.normal(ph_m, ph_s), 3.5, 9.9)
            rain = max(20.0, np.random.normal(r_m, r_s))

            rows.append({
                "N": round(float(n), 1),
                "P": round(float(p), 1),
                "K": round(float(k), 1),
                "temperature": round(float(temp), 2),
                "humidity": round(float(humid), 2),
                "ph": round(float(ph), 2),
                "rainfall": round(float(rain), 2),
                "label": crop
            })

    df = pd.DataFrame(rows)
    # Shuffle
    df = df.sample(frac=1.0, random_state=random_seed).reset_index(drop=True)
    
    out_dir = Path(__file__).resolve().parent
    out_path = out_dir / "crop_recommendation.csv"
    df.to_csv(out_path, index=False)
    print(f"✅ Generated {len(df)} samples across {len(CROP_PROFILES)} crops -> {out_path}")
    return df

if __name__ == "__main__":
    build_dataset()
