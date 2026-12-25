import pandas as pd
import os

# Load cleaned analysis dataset
orders = pd.read_csv("../02_Cleaned_Data/orders_analysis.csv")

# Q1: Total delivered orders across all 16 weeks
print("\nQ1 – TOTAL DELIVERED ORDERS")
print("Total orders:", len(orders))
print("Unique order IDs:", orders["order_id"].nunique())
print("Statuses:", orders["status"].unique())
print("Test orders:", orders["is_test"].sum())

# Q2: Net GMV by city since launch

orders["created_at_IST"] = pd.to_datetime(orders["created_at_IST"])

launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

orders_since_launch = orders[
    orders["created_at_IST"] >= launch_date
].copy()

orders_since_launch["net_gmv"] = (
    orders_since_launch["gmv"] - orders_since_launch["discount"]
)

city_net_gmv = (
    orders_since_launch.groupby("city")
    .agg(
        total_orders=("order_id", "nunique"),
        net_gmv=("net_gmv", "sum")
    )
    .sort_values("net_gmv", ascending=False)
)

print("\nQ2 – NET GMV BY CITY SINCE LAUNCH")
print(city_net_gmv.to_string())

print("\nTotal orders since launch:", len(orders_since_launch))

# Q3: Night order share since launch

night_orders = orders_since_launch[
    orders_since_launch["created_at_IST"].dt.hour.isin([0, 1, 2, 3])
]

night_order_count = night_orders["order_id"].nunique()
total_order_count = orders_since_launch["order_id"].nunique()

night_order_share = (
    night_order_count / total_order_count
) * 100

print("\nQ3 – NIGHT ORDER SHARE SINCE LAUNCH")
print("Night orders:", night_order_count)
print("Total orders:", total_order_count)
print("Night order share:", round(night_order_share, 2), "%")

# Q4: Night vs Day Average Order Value

orders_since_launch["period"] = (
    orders_since_launch["created_at_IST"].dt.hour
    .isin([0, 1, 2, 3])
    .map({True: "Night", False: "Day"})
)

aov_summary = (
    orders_since_launch.groupby("period")
    .agg(
        total_orders=("order_id", "nunique"),
        total_gmv=("gmv", "sum")
    )
)

aov_summary["AOV"] = (
    aov_summary["total_gmv"] / aov_summary["total_orders"]
)

print("\nQ4 – NIGHT VS DAY AOV")
print(aov_summary.to_string())

# Q5: Night vs Day on-time delivery percentage

orders_since_launch["on_time"] = (
    orders_since_launch["delivered_minutes"]
    <= orders_since_launch["promised_minutes"]
)

on_time_summary = (
    orders_since_launch.groupby("period")
    .agg(
        total_orders=("order_id", "nunique"),
        on_time_orders=("on_time", "sum")
    )
)

on_time_summary["on_time_percentage"] = (
    on_time_summary["on_time_orders"]
    / on_time_summary["total_orders"] * 100
)

print("\nQ5 – NIGHT VS DAY ON-TIME DELIVERY")
print(on_time_summary.to_string())

# Q6: Night vs Day Contribution Margin per Order

m2_summary = pd.read_csv("m2_day_night_summary.csv")

print("\nQ6 – NIGHT VS DAY CONTRIBUTION MARGIN")
print(
    m2_summary[
        ["period", "total_orders", "contribution_margin", "cm_per_order"]
    ].to_string(index=False)
)

# Q7: City with most negative night contribution margin per order

city_summary = pd.read_csv("m2_city_summary.csv")

night_city_cm = city_summary[
    city_summary["period"] == "Night"
].sort_values("cm_per_order")

print("\nQ7 – NIGHT CM PER ORDER BY CITY")
print(
    night_city_cm[
        ["city", "total_orders", "contribution_margin", "cm_per_order"]
    ].to_string(index=False)
)

print("\nWorst-performing city:",
      night_city_cm.iloc[0]["city"])

# Q8: Night repeat customer rate

night_customer_orders = (
    night_orders.groupby("customer_id")["order_id"]
    .nunique()
)

total_night_customers = len(night_customer_orders)

repeat_night_customers = (
    night_customer_orders >= 2
).sum()

night_repeat_rate = (
    repeat_night_customers / total_night_customers
) * 100

print("\nQ8 – NIGHT REPEAT CUSTOMER RATE")
print("Customers with night orders:", total_night_customers)
print("Customers with 2+ night orders:", repeat_night_customers)
print("Night repeat rate:", round(night_repeat_rate, 2), "%")

# Q9: Refund rate – Night vs Day

all_orders = pd.read_csv("../02_Cleaned_Data/orders_cleaned.csv")

all_orders["created_at_IST"] = pd.to_datetime(
    all_orders["created_at_IST"]
)

all_orders = all_orders[
    (~all_orders["is_test"]) &
    (all_orders["created_at_IST"] >= launch_date)
].copy()

all_orders["period"] = (
    all_orders["created_at_IST"].dt.hour
    .isin([0, 1, 2, 3])
    .map({True: "Night", False: "Day"})
)

refund_summary = (
    all_orders.groupby(["period", "status"])
    .agg(
        gmv=("gmv", "sum"),
        orders=("order_id", "nunique")
    )
    .reset_index()
)

print("\nQ9 – REFUND DATA BY PERIOD")
print(refund_summary.to_string(index=False))

# Calculate refund rate using delivered GMV as denominator

refund_gmv = (
    all_orders[all_orders["status"] == "REFUNDED"]
    .groupby("period")["gmv"]
    .sum()
    .abs()
)

delivered_gmv = (
    all_orders[all_orders["status"] == "DELIVERED"]
    .groupby("period")["gmv"]
    .sum()
)

refund_rate = (
    refund_gmv / delivered_gmv * 100
)

print("\nQ9 – NIGHT VS DAY REFUND RATE")
print("Refunded GMV:")
print(refund_gmv)

print("\nDelivered GMV:")
print(delivered_gmv)

print("\nRefund Rate (%):")
print(refund_rate.round(2))

# Q10: Duplicate rows removed during cleaning

raw_orders = pd.read_csv("../01_Raw_Data/orders.csv")

duplicate_order_rows = raw_orders.duplicated(
    subset="order_id"
).sum()

exact_duplicate_rows = raw_orders.duplicated().sum()

print("\nQ10 – DUPLICATE ROWS REMOVED")
print("Duplicate order-ID rows removed:", duplicate_order_rows)
print("Exact full-row duplicates:", exact_duplicate_rows)

# Q11: Raw rows with UTC timestamps

utc_rows = raw_orders[
    raw_orders["source_system"] == "legacy_pos"
]

print("\nQ11 – RAW UTC TIMESTAMP ROWS")
print("Raw rows with UTC timestamps:", len(utc_rows))
print("Source system:", utc_rows["source_system"].unique())

# Q12: Inspect experiment assignment data

experiment = pd.read_csv(
    "../01_Raw_Data/experiment_assignment.csv"
)

print("\nQ12 – EXPERIMENT DATA INSPECTION")
print("Shape:", experiment.shape)
print("Columns:", experiment.columns.tolist())
print("\nFirst 5 rows:")
print(experiment.head().to_string(index=False))

# Q12: Night orders per assigned user – Experiment analysis

# Convert assignment dates to IST
experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"]
).dt.tz_localize("Asia/Kolkata")

# Merge night orders with experiment groups
experiment_orders = night_orders.merge(
    experiment,
    on="customer_id",
    how="inner"
)

# Count only orders placed after customer assignment
experiment_orders = experiment_orders[
    experiment_orders["created_at_IST"] >=
    experiment_orders["assigned_at"]
]

# Count night orders for each assigned customer
customer_night_orders = (
    experiment_orders.groupby("customer_id")
    .size()
    .reset_index(name="night_orders")
)

# Include customers with zero night orders
experiment_results = experiment.merge(
    customer_night_orders,
    on="customer_id",
    how="left"
)

experiment_results["night_orders"] = (
    experiment_results["night_orders"].fillna(0)
)

# Summarise both experiment groups
experiment_summary = (
    experiment_results.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        total_night_orders=("night_orders", "sum")
    )
)

experiment_summary["night_orders_per_user"] = (
    experiment_summary["total_night_orders"] /
    experiment_summary["assigned_users"]
)

# Calculate percentage lift
control_rate = experiment_summary.loc[
    "control", "night_orders_per_user"
]

treatment_rate = experiment_summary.loc[
    "free_delivery", "night_orders_per_user"
]

lift = ((treatment_rate - control_rate) / control_rate) * 100

print("\nQ12 – FREE DELIVERY EXPERIMENT")
print(experiment_summary.to_string())

print("\nFree delivery lift:", round(lift, 2), "%")

# Create dashboard data folder
dashboard_folder = "../04_Dashboard/data"
os.makedirs(dashboard_folder, exist_ok=True)

# Q2 – City-wise net GMV
city_net_gmv.reset_index().to_csv(
    f"{dashboard_folder}/m3_city_net_gmv.csv",
    index=False
)

# Q4 – Day vs Night AOV
aov_summary.reset_index().to_csv(
    f"{dashboard_folder}/m3_aov_summary.csv",
    index=False
)

# Q5 – On-time delivery
on_time_summary.reset_index().to_csv(
    f"{dashboard_folder}/m3_on_time_summary.csv",
    index=False
)

# Q7 – Night contribution margin by city
night_city_cm.to_csv(
    f"{dashboard_folder}/m3_night_city_cm.csv",
    index=False
)

# Q9 – Refund details
refund_summary.to_csv(
    f"{dashboard_folder}/m3_refund_summary.csv",
    index=False
)

# Q12 – Experiment group summary
experiment_summary.reset_index().to_csv(
    f"{dashboard_folder}/m3_experiment_summary.csv",
    index=False
)

# Executive KPIs – Scalar results
executive_kpis = pd.DataFrame({
    "metric": [
        "total_delivered_orders",
        "total_orders_since_launch",
        "night_orders",
        "night_order_share_pct",
        "night_customers",
        "repeat_night_customers",
        "night_repeat_rate_pct",
        "duplicate_order_id_rows",
        "exact_duplicate_rows",
        "raw_utc_rows",
        "free_delivery_lift_pct"
    ],
    "value": [
        len(orders),
        total_order_count,
        night_order_count,
        night_order_share,
        total_night_customers,
        repeat_night_customers,
        night_repeat_rate,
        duplicate_order_rows,
        exact_duplicate_rows,
        len(utc_rows),
        lift
    ]
})

executive_kpis.to_csv(
    f"{dashboard_folder}/m3_executive_kpis.csv",
    index=False
)

print("\nM3 DASHBOARD DATA EXPORT COMPLETED")
