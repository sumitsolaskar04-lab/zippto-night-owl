import pandas as pd
import json

# STEP 1: Read official cost files

with open("../01_Raw_Data/cost_sheet.json", "r") as file:
    cost_data = json.load(file)

rider_cost = pd.read_csv("../01_Raw_Data/cost_rider_by_hour.csv")
stores = pd.read_csv("../01_Raw_Data/stores.csv")

# STEP 2: Load cleaned orders

orders = pd.read_csv("../02_Cleaned_Data/orders_cleaned.csv")

orders["created_at_IST"] = pd.to_datetime(
    orders["created_at_IST"]
)

# STEP 3: Select orders since launch

launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

since_launch = orders[
    orders["created_at_IST"] >= launch_date
].copy()

# STEP 4: Identify night-enabled stores

night_stores = stores[
    stores["night_enabled"] == True
]

# STEP 5: Generate ALL calendar nights since launch

first_date = launch_date.date()
last_date = since_launch["created_at_IST"].max().date()

night_dates = pd.date_range(
    start=first_date,
    end=last_date,
    freq="D"
)

# STEP 6: Calculate store-nights and fixed cost

total_store_nights = len(night_stores) * len(night_dates)

store_night_cost = cost_data[
    "night_store_cost_per_store_per_night_inr"
]

total_fixed_night_cost = total_store_nights * store_night_cost

# STEP 7: Display audit results

print("\n===== STORE-NIGHT AUDIT =====")

print("Total stores:", len(stores))
print("Night-enabled stores:", len(night_stores))
print("Orders since launch:", len(since_launch))

print("First date:", since_launch["created_at_IST"].min())
print("Last date:", since_launch["created_at_IST"].max())

print("Calendar nights:", len(night_dates))
print("Total store-nights:", total_store_nights)

print("Cost per store-night: ₹", store_night_cost)
print("Total fixed night store cost: ₹", total_fixed_night_cost)

# STEP 8: Audit delivered night orders

night_orders = since_launch[
    (since_launch["status"] == "DELIVERED") &
    (since_launch["is_test"] == False) &
    (since_launch["created_at_IST"].dt.hour < 4)
].copy()

# Add calendar date
night_orders["night_date"] = (
    night_orders["created_at_IST"].dt.date
)

# Count delivered night orders per store per night
store_night_orders = (
    night_orders.groupby(["store_id", "night_date"])
    .size()
    .reset_index(name="night_order_count")
)

print("\n===== NIGHT ORDER AUDIT =====")
print("Total delivered night orders:", len(night_orders))
print("Stores receiving night orders:",
      night_orders["store_id"].nunique())
print("Store-nights receiving orders:", len(store_night_orders))
print("Average orders per active store-night:",
      round(store_night_orders["night_order_count"].mean(), 2))
print("Zero-order store-nights:",
      total_store_nights - len(store_night_orders))

# STEP 9: Allocate night store cost to each order

# Merge each store-night's order count into the night orders
night_orders = night_orders.merge(
    store_night_orders,
    on=["store_id", "night_date"],
    how="left"
)

# Calculate fixed store cost per order
night_orders["store_cost_per_order"] = (
    store_night_cost / night_orders["night_order_count"]
)

# Calculate total allocated cost
total_allocated_store_cost = (
    night_orders["store_cost_per_order"].sum()
)

# Calculate zero-order store-night cost
zero_order_store_nights = (
    total_store_nights - len(store_night_orders)
)

unallocated_store_cost = (
    zero_order_store_nights * store_night_cost
)

print("\n===== STORE COST ALLOCATION =====")

print("Delivered night orders:", len(night_orders))

print("Total fixed store cost: ₹",
      total_fixed_night_cost)

print("Allocated store cost: ₹",
      round(total_allocated_store_cost, 2))

print("Zero-order store-nights:", zero_order_store_nights)

print("Unallocated zero-order store cost: ₹",
      unallocated_store_cost)

print("Total accounted store cost: ₹",
      round(total_allocated_store_cost + unallocated_store_cost, 2))

# STEP 10: Calculate contribution margin for every delivered order

# Select genuine delivered orders since launch
analysis_orders = since_launch[
    (since_launch["status"] == "DELIVERED") &
    (since_launch["is_test"] == False)
].copy()

# Extract order hour
analysis_orders["hour"] = (
    analysis_orders["created_at_IST"].dt.hour
)

# Classify orders as Night or Day
analysis_orders["period"] = analysis_orders["hour"].apply(
    lambda hour: "Night" if hour < 4 else "Day"
)

# STEP 11: Calculate net revenue

gross_margin = cost_data["gross_margin_on_goods"]

analysis_orders["food_revenue"] = (
    (analysis_orders["gmv"] - analysis_orders["discount"])
    * gross_margin
)

analysis_orders["net_revenue"] = (
    analysis_orders["food_revenue"]
    + analysis_orders["delivery_fee"]
)

# STEP 12: Add rider cost according to order hour

analysis_orders = analysis_orders.merge(
    rider_cost,
    on="hour",
    how="left"
)

# STEP 13: Add packaging cost

packaging_cost = cost_data["packaging_cost_per_order"]

analysis_orders["packaging_cost"] = packaging_cost

# STEP 14: Add allocated night store cost

store_cost_lookup = night_orders[
    ["order_id", "store_cost_per_order"]
]

analysis_orders = analysis_orders.merge(
    store_cost_lookup,
    on="order_id",
    how="left"
)

analysis_orders["store_cost_per_order"] = (
    analysis_orders["store_cost_per_order"].fillna(0)
)

# STEP 15: Calculate order-level contribution margin

analysis_orders["contribution_margin"] = (
    analysis_orders["net_revenue"]
    - analysis_orders["rider_cost_per_order"]
    - analysis_orders["packaging_cost"]
    - analysis_orders["store_cost_per_order"]
)

# STEP 16: Summarise Day and Night performance

summary = analysis_orders.groupby("period").agg(
    total_orders=("order_id", "count"),
    total_revenue=("net_revenue", "sum"),
    total_rider_cost=("rider_cost_per_order", "sum"),
    total_packaging_cost=("packaging_cost", "sum"),
    allocated_store_cost=("store_cost_per_order", "sum"),
    contribution_margin=("contribution_margin", "sum")
)

# Include zero-order store-night expenses in Night CM
summary.loc["Night", "contribution_margin"] -= (
    unallocated_store_cost
)

# Calculate contribution margin per order
summary["cm_per_order"] = (
    summary["contribution_margin"] / summary["total_orders"]
)

print("\n===== DAY VS NIGHT CONTRIBUTION MARGIN =====")
print(summary.round(2).to_string())

print("\n===== FINAL ORDER COUNTS =====")
print("Total delivered orders:", len(analysis_orders))
print("Night orders:", len(night_orders))
print("Day orders:", len(analysis_orders) - len(night_orders))

# STEP 17: Calculate zero-order store-night cost city-wise

all_store_nights = (
    night_stores[["store_id", "city"]]
    .assign(key=1)
    .merge(
        pd.DataFrame({"night_date": list(night_dates.date), "key": 1}),
        on="key"
    )
    .drop(columns="key")
)

# Attach delivered night order counts
all_store_nights = all_store_nights.merge(
    store_night_orders,
    on=["store_id", "night_date"],
    how="left"
)

all_store_nights["night_order_count"] = (
    all_store_nights["night_order_count"].fillna(0)
)

# Find zero-order store-nights for each city
zero_cost_by_city = (
    all_store_nights[
        all_store_nights["night_order_count"] == 0
    ]
    .groupby("city")
    .size()
    .mul(store_night_cost)
)

# STEP 18: Calculate city-wise Day and Night CM

city_summary = (
    analysis_orders.groupby(["city", "period"])
    .agg(
        total_orders=("order_id", "count"),
        total_revenue=("net_revenue", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
    .reset_index()
)

# Add zero-order store-night costs to Night CM
night_mask = city_summary["period"] == "Night"

city_summary.loc[night_mask, "contribution_margin"] -= (
    city_summary.loc[night_mask, "city"]
    .map(zero_cost_by_city)
    .fillna(0)
)

# Calculate CM per order
city_summary["cm_per_order"] = (
    city_summary["contribution_margin"]
    / city_summary["total_orders"]
)

print("\n===== CITY-WISE CONTRIBUTION MARGIN =====")

print(
    city_summary.sort_values(
        ["period", "cm_per_order"]
    ).round(2).to_string(index=False)
)

print("\n===== ZERO-ORDER STORE COST BY CITY =====")
print(zero_cost_by_city.to_string())

print("\nTotal zero-order store cost by city: ₹",
      zero_cost_by_city.sum())

# STEP 19: Hour-wise night contribution margin

# Select night orders from the analysis dataset
night_analysis_orders = analysis_orders[
    analysis_orders["period"] == "Night"
].copy()

# Group night orders by hour
hourly_summary = (
    night_analysis_orders.groupby("hour")
    .agg(
        total_orders=("order_id", "count"),
        total_revenue=("net_revenue", "sum"),
        total_rider_cost=("rider_cost_per_order", "sum"),
        total_packaging_cost=("packaging_cost", "sum"),
        allocated_store_cost=("store_cost_per_order", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
)

# Calculate contribution margin per order
hourly_summary["cm_per_order"] = (
    hourly_summary["contribution_margin"]
    / hourly_summary["total_orders"]
)

print("\n===== HOUR-WISE NIGHT PROFITABILITY =====")
print(hourly_summary.round(2).to_string())

print("\n===== ORDER COUNT VERIFICATION =====")
print("Total hourly night orders:", hourly_summary["total_orders"].sum())
print("Expected night orders:", len(night_orders))

print("\nZero-order store-night cost (not assigned to an hour): ₹",
      unallocated_store_cost)

# STEP 20: Save M2 analysis results

summary.to_csv("m2_day_night_summary.csv")
city_summary.to_csv("m2_city_summary.csv", index=False)
hourly_summary.to_csv("m2_hourly_summary.csv")

print("\nM2 analysis files saved successfully!")
