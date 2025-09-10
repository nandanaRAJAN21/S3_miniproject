# app_ai_polished.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
import numpy as np

# -------------------------------
# Load datasets
# -------------------------------
users = pd.read_csv("user_profile_synthetic.csv")
groceries = pd.read_csv("grocery_items.csv")

st.title("🤖 AI-based Grocery Optimization — Optimized User Mode")

# ---- User selection ----
user_id = st.selectbox("Select User ID", users["user_id"].unique())
budget = st.slider("Select Budget (₹)", 10, 20000, 4000, step=1)

user = users[users["user_id"] == user_id].iloc[0]
st.subheader("User Profile")
st.write(user)

fitness_goal = user["fitness_goal"]
cardiac_history = user["cardiac_history"]
allergy = user["allergies"] if user["allergen_status"] == "Allergic" else None

# ---- Defensive cleaning ----
g = groceries.copy()
for c in ["price_inr", "calories_kcal", "protein_g", "carbs_g", "fats_g"]:
    if c in g.columns:
        g[c] = pd.to_numeric(g[c], errors="coerce")
g = g.dropna(subset=["price_inr", "calories_kcal", "protein_g", "carbs_g", "fats_g"]).reset_index(drop=True)

# ---- Filtering ----
groceries_filtered = g.copy()

# Allergy filtering (safe for multiple allergens)
if allergy:
    groceries_filtered = groceries_filtered[~groceries_filtered["allergen_type"].str.contains(allergy, na=False)]

# Cardiac restrictions
if cardiac_history == "Hypertension":
    groceries_filtered = groceries_filtered[groceries_filtered["fats_g"] < 15]
elif cardiac_history == "Heart Disease":
    groceries_filtered = groceries_filtered[groceries_filtered["fats_g"] < 10]
elif cardiac_history == "Arrhythmia":
    groceries_filtered = groceries_filtered[groceries_filtered["category"] != "Seafood"]

# Budget filter
groceries_filtered = groceries_filtered[groceries_filtered["price_inr"] <= budget]

st.write(f"Groceries left after filtering: {len(groceries_filtered)} items")

if len(groceries_filtered) < 20:
    st.error("Not enough items to create a basket of 20 items. Try increasing budget or removing restrictions.")
else:
    # ---- Deduplicate similar items ----
    # Assume items with same 'name' but different brands are duplicates
    groceries_filtered["name_simple"] = groceries_filtered["name"].str.replace(r"\s*Brand.*$", "", regex=True)
    groceries_filtered = groceries_filtered.drop_duplicates(subset=["name_simple"]).reset_index(drop=True)

    # ---- Clustering for fitness goal ----
    n_clusters = min(4, max(1, len(groceries_filtered)))
    features = groceries_filtered[["calories_kcal", "protein_g", "carbs_g", "fats_g"]].values
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    groceries_filtered["cluster"] = kmeans.fit_predict(features)

    if fitness_goal == "Muscle Gain":
        preferred_cluster = groceries_filtered.groupby("cluster")["protein_g"].mean().idxmax()
    elif fitness_goal == "Weight Loss":
        preferred_cluster = groceries_filtered.groupby("cluster")["calories_kcal"].mean().idxmin()
    else:
        cluster_means = groceries_filtered.groupby("cluster")["calories_kcal"].mean()
        median_val = groceries_filtered["calories_kcal"].median()
        preferred_cluster = (cluster_means - median_val).abs().idxmin()

    recommendations = groceries_filtered[groceries_filtered["cluster"] == preferred_cluster].copy()
    if recommendations.empty:
        recommendations = groceries_filtered.copy()

    # ---- Score items based on fitness goal ----
    eps = 1e-6
    if fitness_goal == "Muscle Gain":
        recommendations["score"] = recommendations["protein_g"] / (recommendations["price_inr"] + eps)
    elif fitness_goal == "Weight Loss":
        recommendations["score"] = -recommendations["calories_kcal"] / (recommendations["price_inr"] + eps)
    else:
        recommendations["score"] = (recommendations["protein_g"] + recommendations["carbs_g"]) / (recommendations["price_inr"] + eps)

    recommendations = recommendations.sort_values("score", ascending=False).reset_index(drop=True)

    # ---- Optimized basket selection ----
    basket_rows = []
    category_counts = {}
    max_per_category = 3
    remaining_budget = float(budget)

    # Try to pick at least 20 items and utilize ~50% of budget
    for _, row in recommendations.iterrows():
        price = float(row["price_inr"])
        cat = row["category"]
        if category_counts.get(cat, 0) < max_per_category and price <= remaining_budget:
            basket_rows.append(row)
            remaining_budget -= price
            category_counts[cat] = category_counts.get(cat, 0) + 1
        if len(basket_rows) >= 20 and (budget - remaining_budget) >= budget * 0.5:
            break

    # Fill remaining if <20 items using cheapest items
    if len(basket_rows) < 20:
        remaining_items = recommendations.drop([r.name for r in basket_rows])
        remaining_items = remaining_items.sort_values("price_inr").reset_index(drop=True)
        for _, row in remaining_items.iterrows():
            price = float(row["price_inr"])
            cat = row["category"]
            if category_counts.get(cat, 0) < max_per_category and price <= remaining_budget:
                basket_rows.append(row)
                remaining_budget -= price
                category_counts[cat] = category_counts.get(cat, 0) + 1
            if len(basket_rows) >= 20:
                break

    basket = pd.DataFrame(basket_rows).reset_index(drop=True)

    # ---- Summary ----
    total_cost = basket["price_inr"].sum()
    total_cal = basket["calories_kcal"].sum()
    total_protein = basket["protein_g"].sum()
    total_carbs = basket["carbs_g"].sum()
    total_fats = basket["fats_g"].sum()

    st.subheader(f"Recommended Basket — {len(basket)} items")
    st.dataframe(basket[["name", "category", "price_inr", "calories_kcal",
                         "protein_g", "carbs_g", "fats_g", "allergen_type"]])

    st.write(f"**Total Cost:** ₹{total_cost:.2f} (Budget: ₹{budget}, Remaining: ₹{remaining_budget:.2f})")
    st.write(f"Calories: {total_cal:.1f} kcal | Protein: {total_protein:.1f} g | Carbs: {total_carbs:.1f} g | Fats: {total_fats:.1f} g")

    # ---- Pie chart ----
    if total_protein + total_carbs + total_fats > 0:
        fig, ax = plt.subplots()
        ax.pie([total_protein, total_carbs, total_fats],
               labels=["Protein", "Carbs", "Fats"], autopct="%1.1f%%")
        st.pyplot(fig)
