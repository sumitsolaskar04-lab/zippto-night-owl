import pandas as pd

file_path = "../01_Raw_Data/orders.csv"

df = pd.read_csv(file_path)

print("Dataset loaded successfully!")
print("Shape:", df.shape)
print("\nFirst 5 rows:")
print(df.head())

print("\nColumn Names:")
print(df.columns.tolist())

print("\nDataset Information:")
df.info()

print("\nMissing Values:")
print(df.isnull().sum())

print("\nDuplicate Audit")

print("Exact duplicate rows:", df.duplicated().sum())

print("Duplicate Order IDs:", df["order_id"].duplicated().sum())

print("Unique Order IDs:", df["order_id"].nunique())

duplicate_orders = df[df.duplicated("order_id", keep=False)]

print("\nRepeated Order ID Analysis")
print("Rows involved:", len(duplicate_orders))
print("Distinct repeated Order IDs:",
      duplicate_orders["order_id"].nunique())

print("\nSample repeated records:")
print(duplicate_orders.sort_values("order_id").head(10).to_string(index=False))

duplicate_orders = df[df.duplicated("order_id", keep=False)]

comparison_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "gmv",
    "discount",
    "delivery_fee",
    "status",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

consistency = (
    duplicate_orders.groupby("order_id")[comparison_columns]
    .nunique()
)

print("\nRepeated Order ID Consistency")
print("Groups with identical business details:",
      (consistency.max(axis=1) == 1).sum())

print("Groups with conflicting business details:",
      (consistency.max(axis=1) > 1).sum())

print("\nDuplicate Group Sizes:")
print(
    df[df.duplicated("order_id", keep=False)]
    .groupby("order_id")
    .size()
    .value_counts()
    .sort_index()
)

# Create cleaned dataset
df_clean = df.drop_duplicates(subset="order_id", keep="first").copy()

print("\nAfter Duplicate Removal")
print("Original rows:", len(df))
print("Cleaned rows:", len(df_clean))
print("Rows removed:", len(df) - len(df_clean))
print("Remaining duplicate IDs:", df_clean["order_id"].duplicated().sum())

print("\nCity Audit")
print("Unique city values:", df_clean["city"].nunique())

print("\nCity names and counts:")
print(df_clean["city"].value_counts().to_string())

# Standardise city names
city_mapping = {
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",

    "Bengaluru": "Bengaluru",
    "bengaluru": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",

    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",

    "Hyderabad": "Hyderabad",
    "hyderabad": "Hyderabad",
    "Hyd": "Hyderabad"
}

df_clean["city"] = df_clean["city"].map(city_mapping)

print("\nAfter City Standardisation")
print("Unique cities:", df_clean["city"].nunique())
print(df_clean["city"].value_counts().to_string())

print("\nCity Validation")
print("Total cleaned rows:", len(df_clean))
print("Missing city values:", df_clean["city"].isna().sum())
print("City count total:", df_clean["city"].value_counts().sum())

print("\nUnmatched Original City Values:")

unmatched = set(df["city"].unique()) - set(city_mapping.keys())

for city in unmatched:
    print(repr(city), ":", (df["city"] == city).sum())

# Fix city names using original values
city_mapping_clean = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

df_clean["city"] = (
    df.loc[df_clean.index, "city"]
    .str.strip()
    .str.lower()
    .map(city_mapping_clean)
)

print("\nFinal City Validation")
print("Unique cities:", df_clean["city"].nunique())
print("Missing cities:", df_clean["city"].isna().sum())
print("Total rows:", len(df_clean))
print(df_clean["city"].value_counts().to_string())

print("\nSource System Audit")
print(df_clean["source_system"].value_counts().to_string())

# Convert timestamps to IST
legacy_mask = df_clean["source_system"] == "legacy_pos"
app_mask = df_clean["source_system"] == "app"

legacy_time = (
    pd.to_datetime(
        df_clean.loc[legacy_mask, "created_at"],
        utc=True
    ).dt.tz_convert("Asia/Kolkata")
)

app_time = (
    pd.to_datetime(
        df_clean.loc[app_mask, "created_at"]
    ).dt.tz_localize("Asia/Kolkata")
)

df_clean["created_at_IST"] = pd.Series(
    pd.NaT, index=df_clean.index, dtype="datetime64[ns, Asia/Kolkata]"
)

df_clean.loc[legacy_mask, "created_at_IST"] = legacy_time
df_clean.loc[app_mask, "created_at_IST"] = app_time

print("\nTimestamp Conversion Audit")
print("Missing timestamps:", df_clean["created_at_IST"].isna().sum())

print("\nSample records:")
print(
    df_clean[["source_system", "created_at", "created_at_IST"]]
    .head(10).to_string(index=False)
)

print("\nOrder Status Audit")
print(df_clean["status"].value_counts().to_string())

print("\nTest Order Audit")
print(df_clean["is_test"].value_counts().to_string())

print("\nGMV Audit")
print("Negative GMV rows:", (df_clean["gmv"] < 0).sum())
print("Zero GMV rows:", (df_clean["gmv"] == 0).sum())

# Create final analysis dataset
df_analysis = df_clean[
    (df_clean["status"] == "DELIVERED") &
    (df_clean["is_test"] == False)
].copy()

print("\nFinal Analysis Dataset")
print("Total analysis orders:", len(df_analysis))
print("Test orders:", df_analysis["is_test"].sum())
print("Statuses:", df_analysis["status"].unique())
print("Missing timestamps:", df_analysis["created_at_IST"].isna().sum())
print("Unique cities:", df_analysis["city"].nunique())

# Save cleaned datasets
df_clean.to_csv(
    "../02_Cleaned_Data/orders_cleaned.csv",
    index=False
)

df_analysis.to_csv(
    "../02_Cleaned_Data/orders_analysis.csv",
    index=False
)

print("\nDatasets saved successfully!")