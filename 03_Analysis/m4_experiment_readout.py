import pandas as pd
import numpy as np
import json
import os

# ============================================================
# M4: FREE DELIVERY EXPERIMENT READOUT
# ============================================================

print("=" * 65)
print("ZIPTTO NIGHT OWL - M4 EXPERIMENT READOUT")
print("=" * 65)


# ============================================================
# STEP 1: LOAD DATA
# ============================================================

experiment = pd.read_csv("../01_Raw_Data/experiment_assignment.csv")

orders = pd.read_csv("../02_Cleaned_Data/orders_cleaned.csv")

rider_costs = pd.read_csv("../01_Raw_Data/cost_rider_by_hour.csv")

stores = pd.read_csv("../01_Raw_Data/stores.csv")

with open("../01_Raw_Data/cost_sheet.json", "r") as file:
    cost_settings = json.load(file)

print("\nSTEP 1 - DATA LOADED")
print("Experiment assignments:", len(experiment))
print("Cleaned order records:", len(orders))
print("Rider cost rows:", len(rider_costs))
print("Store records:", len(stores))


# ============================================================
# STEP 2: DATA TYPE CONVERSION AND ASSIGNMENT AUDIT
# ============================================================

orders["created_at_IST"] = pd.to_datetime(
    orders["created_at_IST"]
)

experiment["assigned_at"] = (
    pd.to_datetime(experiment["assigned_at"])
    .dt.tz_localize("Asia/Kolkata")
)

print("\nSTEP 2 - EXPERIMENT ASSIGNMENT AUDIT")

print("\nAssigned users by group:")
print(experiment["experiment_group"].value_counts())

print("\nUnique assigned customers:",
      experiment["customer_id"].nunique())

print("Assignment dates:")
print(experiment["assigned_at"].min())
print(experiment["assigned_at"].max())


# ============================================================
# STEP 3: MERGE ORDERS WITH EXPERIMENT ASSIGNMENTS
# ============================================================

experiment_orders = orders.merge(
    experiment,
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Keep only orders placed on or after assignment
experiment_orders = experiment_orders[
    experiment_orders["created_at_IST"]
    >= experiment_orders["assigned_at"]
].copy()

# Remove test orders
experiment_orders = experiment_orders[
    ~experiment_orders["is_test"]
].copy()

# Identify Night and Day
experiment_orders["period"] = np.where(
    experiment_orders["created_at_IST"].dt.hour.isin(
        [0, 1, 2, 3]
    ),
    "Night",
    "Day"
)

print("\nSTEP 3 - POST-ASSIGNMENT ORDER AUDIT")

print("\nOrders by experiment group and status:")
print(
    experiment_orders.groupby(
        ["experiment_group", "status"]
    ).size()
)

print("\nNight and Day records by group:")
print(
    experiment_orders.groupby(
        ["experiment_group", "period"]
    ).size()
)

print("Total post-assignment records:",
      len(experiment_orders))


# ============================================================
# STEP 4: NIGHT CONVERSION RATE
# ============================================================

night_delivered = experiment_orders[
    (experiment_orders["period"] == "Night")
    & (experiment_orders["status"] == "DELIVERED")
].copy()

assigned_users = (
    experiment.groupby("experiment_group")["customer_id"]
    .nunique()
)

night_converted = (
    night_delivered.groupby("experiment_group")["customer_id"]
    .nunique()
)

conversion_summary = pd.DataFrame({
    "assigned_users": assigned_users,
    "converted_customers": night_converted
}).fillna(0)

conversion_summary["conversion_rate_pct"] = (
    conversion_summary["converted_customers"]
    / conversion_summary["assigned_users"] * 100
)

print("\nSTEP 4 - NIGHT CONVERSION RATE")
print(conversion_summary.round(3))


# ============================================================
# STEP 5: NIGHT ORDER FREQUENCY
# ============================================================

frequency_summary = (
    night_delivered.groupby("experiment_group")
    .agg(
        total_night_orders=("order_id", "nunique")
    )
)

frequency_summary["assigned_users"] = assigned_users

frequency_summary["orders_per_assigned_user"] = (
    frequency_summary["total_night_orders"]
    / frequency_summary["assigned_users"]
)

print("\nSTEP 5 - NIGHT ORDER FREQUENCY")
print(frequency_summary.round(4))


# ============================================================
# STEP 6: NIGHT AVERAGE ORDER VALUE
# ============================================================

aov_summary = (
    night_delivered.groupby("experiment_group")
    .agg(
        total_orders=("order_id", "nunique"),
        total_gmv=("gmv", "sum")
    )
)

aov_summary["AOV"] = (
    aov_summary["total_gmv"]
    / aov_summary["total_orders"]
)

print("\nSTEP 6 - NIGHT AVERAGE ORDER VALUE")
print(aov_summary.round(2))


# ============================================================
# STEP 7: NIGHT CONTRIBUTION MARGIN
# ============================================================

gross_margin = cost_settings["gross_margin_on_goods"]

packaging_cost = (
    cost_settings["packaging_cost_per_order"]
)

store_night_cost = (
    cost_settings["night_store_cost_per_store_per_night_inr"]
)

# Map rider cost to each order using its IST hour
night_delivered["hour"] = (
    night_delivered["created_at_IST"].dt.hour
)

night_delivered = night_delivered.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

if night_delivered["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for one or more night orders.")

# Net revenue
night_delivered["net_revenue"] = (
    gross_margin
    * (night_delivered["gmv"] - night_delivered["discount"])
    + night_delivered["delivery_fee"]
)

# Variable costs
night_delivered["rider_cost"] = (
    night_delivered["rider_cost_per_order"]
)

night_delivered["packaging_cost"] = packaging_cost

# Variable contribution margin before fixed store costs
night_delivered["variable_cm"] = (
    night_delivered["net_revenue"]
    - night_delivered["rider_cost"]
    - night_delivered["packaging_cost"]
)

# Store-night identifier
night_delivered["night_date"] = (
    night_delivered["created_at_IST"].dt.date
)

# Aggregate by store, date and experiment group
store_group_summary = (
    night_delivered.groupby(
        ["store_id", "night_date", "experiment_group"]
    )
    .agg(
        order_count=("order_id", "nunique"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        variable_cm=("variable_cm", "sum")
    )
    .reset_index()
)

# Calculate total orders for each store-night
store_night_totals = (
    store_group_summary.groupby(
        ["store_id", "night_date"]
    )["order_count"]
    .sum()
    .reset_index(name="total_store_night_orders")
)

store_group_summary = store_group_summary.merge(
    store_night_totals,
    on=["store_id", "night_date"],
    how="left",
    validate="many_to_one"
)

# Allocate fixed cost by each group's share of orders
store_group_summary["allocated_store_cost"] = (
    store_night_cost
    * store_group_summary["order_count"]
    / store_group_summary["total_store_night_orders"]
)


# ============================================================
# STEP 8: BUILD COMPLETE STORE-NIGHT CALENDAR
# ============================================================

night_stores = stores.loc[
    stores["night_enabled"].astype(bool),
    "store_id"
].drop_duplicates()

# Experiment starts on 28 September.
# Dataset's final calendar date is 23 November.
# Include the final date because store cost applies to
# every calendar night, even when there are no night orders.

experiment_start = pd.Timestamp("2026-09-28").date()
dataset_end = pd.Timestamp("2026-11-23").date()

all_dates = pd.date_range(
    start=experiment_start,
    end=dataset_end,
    freq="D"
).date

all_store_nights = pd.MultiIndex.from_product(
    [night_stores, all_dates],
    names=["store_id", "night_date"]
).to_frame(index=False)

observed_store_nights = (
    store_group_summary[
        ["store_id", "night_date"]
    ].drop_duplicates()
)

store_night_audit = all_store_nights.merge(
    observed_store_nights,
    on=["store_id", "night_date"],
    how="left",
    indicator=True
)

zero_order_nights = store_night_audit[
    store_night_audit["_merge"] == "left_only"
].copy()

print("\nSTEP 8 - COMPLETE STORE-NIGHT AUDIT")

print("Night-enabled stores:", len(night_stores))
print("Calendar nights:", len(all_dates))
print("Expected store-nights:", len(all_store_nights))
print("Store-nights with orders:", len(observed_store_nights))
print("Zero-order store-nights:", len(zero_order_nights))


# ============================================================
# STEP 9: ALLOCATE ZERO-ORDER STORE-NIGHT COST
# ============================================================

group_proportions = (
    experiment.groupby("experiment_group")["customer_id"]
    .nunique()
    / experiment["customer_id"].nunique()
)

zero_order_total_cost = (
    len(zero_order_nights) * store_night_cost
)

zero_order_cost_by_group = (
    group_proportions * zero_order_total_cost
)

# Summarise costs allocated from store-nights with orders
allocated_cost_by_group = (
    store_group_summary.groupby("experiment_group")
    ["allocated_store_cost"].sum()
)

# Build final group-level cost summary
cm_summary = (
    night_delivered.groupby("experiment_group")
    .agg(
        night_orders=("order_id", "nunique"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        variable_cm=("variable_cm", "sum")
    )
)

cm_summary["allocated_store_cost"] = (
    allocated_cost_by_group
)

cm_summary["zero_order_store_cost"] = (
    zero_order_cost_by_group
)

cm_summary = cm_summary.fillna(0)

cm_summary["total_store_cost"] = (
    cm_summary["allocated_store_cost"]
    + cm_summary["zero_order_store_cost"]
)

cm_summary["contribution_margin"] = (
    cm_summary["variable_cm"]
    - cm_summary["total_store_cost"]
)

cm_summary["variable_cm_per_order"] = (
    cm_summary["variable_cm"]
    / cm_summary["night_orders"]
)

cm_summary["fully_allocated_cm_per_order"] = (
    cm_summary["contribution_margin"]
    / cm_summary["night_orders"]
)

print("\nSTEP 9 - NIGHT CONTRIBUTION MARGIN")
print(cm_summary.round(2))


# ============================================================
# STEP 10: COST RECONCILIATION
# ============================================================

expected_fixed_cost = (
    len(all_store_nights) * store_night_cost
)

allocated_fixed_cost = (
    cm_summary["total_store_cost"].sum()
)

print("\nSTEP 10 - FIXED COST RECONCILIATION")

print("Expected fixed store cost: ₹",
      round(expected_fixed_cost, 2))

print("Allocated fixed store cost: ₹",
      round(allocated_fixed_cost, 2))

print("Difference: ₹",
      round(expected_fixed_cost - allocated_fixed_cost, 2))

if not np.isclose(
    expected_fixed_cost,
    allocated_fixed_cost,
    atol=0.01
):
    raise ValueError(
        "Fixed store cost does not reconcile. Check store-night allocation."
    )


# ============================================================
# STEP 11: DELIVERY FEE AND COST AUDIT
# ============================================================

print("\nSTEP 11 - DELIVERY FEE BY GROUP")

print(
    night_delivered.groupby("experiment_group")
    ["delivery_fee"]
    .agg(["count", "mean", "sum", "min", "max"])
)

print("\nRIDER COST PER ORDER:")
print(rider_costs)

print("\nOFFICIAL COST SETTINGS:")
print(json.dumps(cost_settings, indent=4))


# ============================================================
# STEP 12: EXPERIMENT SUMMARY
# ============================================================

control_conversion = conversion_summary.loc[
    "control", "conversion_rate_pct"
]

treatment_conversion = conversion_summary.loc[
    "free_delivery", "conversion_rate_pct"
]

conversion_lift_pp = (
    treatment_conversion - control_conversion
)

control_frequency = frequency_summary.loc[
    "control", "orders_per_assigned_user"
]

treatment_frequency = frequency_summary.loc[
    "free_delivery", "orders_per_assigned_user"
]

frequency_lift_pct = (
    (treatment_frequency / control_frequency) - 1
) * 100

control_cm = cm_summary.loc[
    "control", "fully_allocated_cm_per_order"
]

treatment_cm = cm_summary.loc[
    "free_delivery", "fully_allocated_cm_per_order"
]

print("\nSTEP 12 - EXPERIMENT SUMMARY")

print(f"Night conversion lift: {conversion_lift_pp:.3f} percentage points")

print(f"Night order frequency lift: {frequency_lift_pct:.2f}%")

print(f"Control fully allocated CM/order: ₹{control_cm:.2f}")

print(f"Free delivery fully allocated CM/order: ₹{treatment_cm:.2f}")

print(
    "Difference in fully allocated CM/order: "
    f"₹{treatment_cm - control_cm:.2f}"
)

print("\n" + "=" * 65)
print("M4 BASELINE ANALYSIS COMPLETED")
print("=" * 65)

# ============================================================
# STEP 13: STATISTICAL SIGNIFICANCE - NIGHT CONVERSION
# ============================================================

from math import sqrt
from scipy.stats import norm

# Extract experiment group values
control_users = int(
    conversion_summary.loc["control", "assigned_users"]
)

treatment_users = int(
    conversion_summary.loc["free_delivery", "assigned_users"]
)

control_converted = int(
    conversion_summary.loc["control", "converted_customers"]
)

treatment_converted = int(
    conversion_summary.loc["free_delivery", "converted_customers"]
)

# Conversion proportions
p_control = control_converted / control_users
p_treatment = treatment_converted / treatment_users

# Difference in conversion
difference = p_treatment - p_control

# Pooled proportion for two-proportion z-test
pooled = (
    control_converted + treatment_converted
) / (
    control_users + treatment_users
)

# Standard error under null hypothesis
se_pooled = sqrt(
    pooled * (1 - pooled)
    * (1 / control_users + 1 / treatment_users)
)

# Z statistic
z_score = difference / se_pooled

# Two-tailed p-value
p_value = 2 * (1 - norm.cdf(abs(z_score)))

# Unpooled standard error for confidence interval
se_difference = sqrt(
    (p_control * (1 - p_control) / control_users)
    + (p_treatment * (1 - p_treatment) / treatment_users)
)

ci_lower = difference - 1.96 * se_difference
ci_upper = difference + 1.96 * se_difference

print("\nSTEP 13 - NIGHT CONVERSION SIGNIFICANCE")

print(f"Control conversion: {p_control * 100:.3f}%")
print(f"Free delivery conversion: {p_treatment * 100:.3f}%")

print(f"Difference: {difference * 100:.3f} percentage points")
print(f"95% CI: [{ci_lower * 100:.3f}, {ci_upper * 100:.3f}] percentage points")

print(f"Z-score: {z_score:.4f}")
print(f"P-value: {p_value:.6f}")

if p_value < 0.05:
    print("Result: Statistically significant at the 5% level.")
else:
    print("Result: Not statistically significant at the 5% level.")

# ============================================================
# STEP 14: STATISTICAL SIGNIFICANCE - NIGHT ORDER FREQUENCY
# ============================================================

from scipy.stats import ttest_ind, t

# Count night orders for each customer
customer_night_orders = (
    night_delivered.groupby(
        ["experiment_group", "customer_id"]
    )["order_id"]
    .nunique()
    .reset_index(name="night_orders")
)

# Include every assigned customer, including customers with zero orders
customer_frequency = experiment[
    ["customer_id", "experiment_group"]
].merge(
    customer_night_orders,
    on=["customer_id", "experiment_group"],
    how="left"
)

customer_frequency["night_orders"] = (
    customer_frequency["night_orders"].fillna(0)
)

# Separate customer-level observations
control_frequency = customer_frequency.loc[
    customer_frequency["experiment_group"] == "control",
    "night_orders"
]

treatment_frequency = customer_frequency.loc[
    customer_frequency["experiment_group"] == "free_delivery",
    "night_orders"
]

# Calculate group means
control_mean = control_frequency.mean()
treatment_mean = treatment_frequency.mean()

# Welch's independent two-sample t-test
test_result = ttest_ind(
    treatment_frequency,
    control_frequency,
    equal_var=False
)

# Calculate standard error and degrees of freedom
control_var = control_frequency.var(ddof=1)
treatment_var = treatment_frequency.var(ddof=1)

control_n = len(control_frequency)
treatment_n = len(treatment_frequency)

se = np.sqrt(
    control_var / control_n
    + treatment_var / treatment_n
)

df_num = (
    control_var / control_n
    + treatment_var / treatment_n
) ** 2

df_den = (
    (control_var / control_n) ** 2 / (control_n - 1)
    + (treatment_var / treatment_n) ** 2 / (treatment_n - 1)
)

degrees_freedom = df_num / df_den

critical_value = t.ppf(
    0.975,
    degrees_freedom
)

difference = treatment_mean - control_mean

ci_lower = difference - critical_value * se
ci_upper = difference + critical_value * se

lift_pct = (
    (treatment_mean / control_mean) - 1
) * 100

print("\nSTEP 14 - NIGHT ORDER FREQUENCY SIGNIFICANCE")

print("Control customers:", control_n)
print("Free delivery customers:", treatment_n)

print(f"Control orders per user: {control_mean:.4f}")
print(f"Free delivery orders per user: {treatment_mean:.4f}")

print(f"Relative frequency lift: {lift_pct:.2f}%")

print(f"Difference per user: {difference:.4f}")

print(
    f"95% CI: [{ci_lower:.4f}, {ci_upper:.4f}]"
)

print(f"T-statistic: {test_result.statistic:.4f}")
print(f"P-value: {test_result.pvalue:.8f}")

if test_result.pvalue < 0.05:
    print("Result: Statistically significant at 5%.")
else:
    print("Result: Not statistically significant at 5%.")

# ============================================================
# STEP 15: WEEKLY NOVELTY EFFECT ANALYSIS
# ============================================================

# Extract week of each delivered night order
night_delivered["experiment_week"] = (
    (
        night_delivered["created_at_IST"].dt.date
        - pd.Timestamp("2026-09-28").date()
    ).apply(lambda x: x.days // 7) + 1
)

# Count weekly night orders by customer and group
weekly_customer_orders = (
    night_delivered.groupby(
        ["experiment_group", "customer_id", "experiment_week"]
    )["order_id"]
    .nunique()
    .reset_index(name="night_orders")
)

# Create complete customer-week combinations.
# Customers with no orders in a week must remain in the analysis.
weeks = sorted(
    night_delivered["experiment_week"].unique()
)

customer_week_base = experiment[
    ["customer_id", "experiment_group"]
].assign(key=1).merge(
    pd.DataFrame({"experiment_week": weeks, "key": 1}),
    on="key"
).drop(columns="key")

weekly_customer_orders = customer_week_base.merge(
    weekly_customer_orders,
    on=[
        "experiment_group",
        "customer_id",
        "experiment_week"
    ],
    how="left"
)

weekly_customer_orders["night_orders"] = (
    weekly_customer_orders["night_orders"].fillna(0)
)

# Weekly orders per assigned customer
weekly_summary = (
    weekly_customer_orders.groupby(
        ["experiment_week", "experiment_group"]
    )["night_orders"]
    .mean()
    .unstack()
)

weekly_summary["absolute_lift"] = (
    weekly_summary["free_delivery"]
    - weekly_summary["control"]
)

weekly_summary["relative_lift_pct"] = (
    (
        weekly_summary["free_delivery"]
        / weekly_summary["control"]
    ) - 1
) * 100

print("\nSTEP 15 - WEEKLY NOVELTY EFFECT ANALYSIS")
print(weekly_summary.round(4))

# ============================================================
# STEP 16: TEST EARLY VS LATE TREATMENT EFFECT
# ============================================================

# Calculate early-period frequency per assigned customer
early_summary = (
    weekly_customer_orders[
        weekly_customer_orders["experiment_week"].isin([1, 2])
    ]
    .groupby("experiment_group")["night_orders"]
    .mean()
)

# Calculate late-period frequency per assigned customer
late_summary = (
    weekly_customer_orders[
        weekly_customer_orders["experiment_week"].isin([7, 8])
    ]
    .groupby("experiment_group")["night_orders"]
    .mean()
)

early_lift = (
    early_summary["free_delivery"]
    / early_summary["control"] - 1
) * 100

late_lift = (
    late_summary["free_delivery"]
    / late_summary["control"] - 1
) * 100

print("\nSTEP 16 - EARLY VS LATE TREATMENT EFFECT")

print("\nEarly period (Weeks 1-2):")
print(early_summary.round(5))
print(f"Relative lift: {early_lift:.2f}%")

print("\nLate period (Weeks 7-8):")
print(late_summary.round(5))
print(f"Relative lift: {late_lift:.2f}%")

print(
    f"\nChange in relative lift: "
    f"{late_lift - early_lift:.2f} percentage points"
)

# STEP 17: RANDOMISATION BALANCE CHECK

print("\nSTEP 17 - RANDOMISATION BALANCE CHECK")

experiment_start = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")

# Historical delivered orders before experiment
pre_experiment_orders = orders[
    (orders["created_at_IST"] < experiment_start) &
    (orders["status"] == "DELIVERED") &
    (~orders["is_test"])
].copy()

# Attach experiment group
pre_experiment_orders = pre_experiment_orders.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

# Count historical orders per customer
pre_customer_orders = (
    pre_experiment_orders
    .groupby(["customer_id", "experiment_group"])
    .size()
    .reset_index(name="pre_experiment_orders")
)

# Include customers with zero historical orders
pre_customer_orders = experiment[
    ["customer_id", "experiment_group"]
].merge(
    pre_customer_orders,
    on=["customer_id", "experiment_group"],
    how="left"
)

pre_customer_orders["pre_experiment_orders"] = (
    pre_customer_orders["pre_experiment_orders"].fillna(0)
)

# Compare previous ordering behaviour
balance_summary = (
    pre_customer_orders
    .groupby("experiment_group")["pre_experiment_orders"]
    .agg(["count", "mean", "std", "median"])
    .round(4)
)

print("\nPRE-EXPERIMENT CUSTOMER ORDER BEHAVIOUR:")
print(balance_summary)

# Compare historical city distribution
pre_city = (
    pre_experiment_orders
    .groupby("experiment_group")["city"]
    .value_counts(normalize=True)
    .mul(100)
    .round(2)
)

print("\nPRE-EXPERIMENT CITY DISTRIBUTION (%):")
print(pre_city)

# STEP 18: STATISTICAL RANDOMISATION BALANCE TEST

from scipy import stats

print("\nSTEP 18 - STATISTICAL BALANCE TEST")

control_history = pre_customer_orders.loc[
    pre_customer_orders["experiment_group"] == "control",
    "pre_experiment_orders"
]

treatment_history = pre_customer_orders.loc[
    pre_customer_orders["experiment_group"] == "free_delivery",
    "pre_experiment_orders"
]

# Welch's independent two-sample t-test
balance_test = stats.ttest_ind(
    treatment_history,
    control_history,
    equal_var=False
)

mean_difference = (
    treatment_history.mean() - control_history.mean()
)

print("Control historical average:", round(control_history.mean(), 4))
print("Free delivery historical average:", round(treatment_history.mean(), 4))
print("Mean difference:", round(mean_difference, 4))
print("T-statistic:", round(balance_test.statistic, 4))
print("P-value:", f"{balance_test.pvalue:.8f}")

if balance_test.pvalue < 0.05:
    print("Result: Statistically significant historical difference.")
else:
    print("Result: No statistically significant historical difference.")

# STEP 19: FINAL EXPERIMENT ECONOMICS

print("\nSTEP 19 - FINAL EXPERIMENT ECONOMICS")

# Calculate variable contribution margin per experiment group
# Variable CM = Net revenue - Rider cost - Packaging cost
# Excludes fixed night store cost

economic_summary = (
    night_delivered
    .groupby("experiment_group")
    .agg(
        night_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum")
    )
)

# Calculate variable contribution margin
economic_summary["variable_cm"] = (
    economic_summary["net_revenue"]
    - economic_summary["rider_cost"]
    - economic_summary["packaging_cost"]
)

# Add assigned customer count
assigned_users = (
    experiment["experiment_group"]
    .value_counts()
)

economic_summary["assigned_users"] = assigned_users

# Calculate per-customer economics
economic_summary["orders_per_user"] = (
    economic_summary["night_orders"]
    / economic_summary["assigned_users"]
)

economic_summary["variable_cm_per_user"] = (
    economic_summary["variable_cm"]
    / economic_summary["assigned_users"]
)

economic_summary["variable_cm_per_order"] = (
    economic_summary["variable_cm"]
    / economic_summary["night_orders"]
)

print("\nVARIABLE CONTRIBUTION MARGIN:")
print(economic_summary.round(2))

# Compare treatment against control
control_cm_user = economic_summary.loc[
    "control", "variable_cm_per_user"
]

treatment_cm_user = economic_summary.loc[
    "free_delivery", "variable_cm_per_user"
]

difference = treatment_cm_user - control_cm_user

print("\nTREATMENT VS CONTROL:")
print("Control variable CM per user:", round(control_cm_user, 2))
print("Free delivery variable CM per user:", round(treatment_cm_user, 2))
print("Difference per assigned user:", round(difference, 2))

# STEP 20: STATISTICAL TEST FOR CUSTOMER-LEVEL PROFITABILITY

from scipy import stats
import numpy as np

print("\nSTEP 20 - CUSTOMER-LEVEL PROFITABILITY TEST")

# Calculate variable contribution margin per customer
customer_cm = (
    night_delivered
    .groupby("customer_id")
    .agg(
        variable_cm=(
            "net_revenue",
            "sum"
        )
    )
    .reset_index()
)

# Subtract rider and packaging costs
customer_costs = (
    night_delivered
    .groupby("customer_id")
    .agg(
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum")
    )
    .reset_index()
)

customer_cm = customer_cm.merge(
    customer_costs,
    on="customer_id",
    how="left"
)

customer_cm["variable_cm"] = (
    customer_cm["variable_cm"]
    - customer_cm["rider_cost"]
    - customer_cm["packaging_cost"]
)

# Include every assigned customer, including zero-order customers
customer_cm = experiment[
    ["customer_id", "experiment_group"]
].merge(
    customer_cm[["customer_id", "variable_cm"]],
    on="customer_id",
    how="left"
)

customer_cm["variable_cm"] = (
    customer_cm["variable_cm"].fillna(0)
)

# Separate groups
control_cm = customer_cm.loc[
    customer_cm["experiment_group"] == "control",
    "variable_cm"
]

treatment_cm = customer_cm.loc[
    customer_cm["experiment_group"] == "free_delivery",
    "variable_cm"
]

# Welch's independent two-sample t-test
cm_test = stats.ttest_ind(
    treatment_cm,
    control_cm,
    equal_var=False
)

# Calculate mean difference and 95% confidence interval
mean_difference = treatment_cm.mean() - control_cm.mean()

var_treatment = treatment_cm.var(ddof=1)
var_control = control_cm.var(ddof=1)

n_treatment = len(treatment_cm)
n_control = len(control_cm)

se_difference = np.sqrt(
    var_treatment / n_treatment
    + var_control / n_control
)

degrees_freedom = (
    (var_treatment / n_treatment + var_control / n_control) ** 2
    /
    (
        (var_treatment / n_treatment) ** 2 / (n_treatment - 1)
        +
        (var_control / n_control) ** 2 / (n_control - 1)
    )
)

critical_value = stats.t.ppf(
    0.975,
    degrees_freedom
)

ci_lower = mean_difference - critical_value * se_difference
ci_upper = mean_difference + critical_value * se_difference

print("\nCUSTOMER-LEVEL VARIABLE CONTRIBUTION MARGIN:")
print("Control customers:", n_control)
print("Free delivery customers:", n_treatment)
print("Control average CM/user:", round(control_cm.mean(), 2))
print("Free delivery average CM/user:", round(treatment_cm.mean(), 2))

print("\nSTATISTICAL TEST:")
print("Mean difference (treatment - control):", round(mean_difference, 2))
print("95% Confidence Interval:", round(ci_lower, 2), "to", round(ci_upper, 2))
print("T-statistic:", round(cm_test.statistic, 4))
print("P-value:", f"{cm_test.pvalue:.8e}")

if cm_test.pvalue < 0.05:
    print("Result: Statistically significant difference in variable CM/user.")
else:
    print("Result: No statistically significant difference in variable CM/user.")

# STEP 21: FINAL EXPERIMENT CONCLUSION

print("\n" + "=" * 60)
print("STEP 21 - FINAL EXPERIMENT CONCLUSION")
print("=" * 60)

# Order frequency
control_frequency = (
    economic_summary.loc["control", "orders_per_user"]
)

treatment_frequency = (
    economic_summary.loc["free_delivery", "orders_per_user"]
)

frequency_lift = (
    treatment_frequency / control_frequency - 1
) * 100

# Variable contribution margin
control_variable_cm = (
    economic_summary.loc["control", "variable_cm_per_user"]
)

treatment_variable_cm = (
    economic_summary.loc["free_delivery", "variable_cm_per_user"]
)

cm_difference = treatment_variable_cm - control_variable_cm

# Fully allocated contribution margin
control_full_cm = cm_summary.loc[
    "control", "fully_allocated_cm_per_order"
]

treatment_full_cm = cm_summary.loc[
    "free_delivery", "fully_allocated_cm_per_order"
]

print("\n1. CUSTOMER ORDERING BEHAVIOUR")
print("Control orders/user:", round(control_frequency, 4))
print("Free delivery orders/user:", round(treatment_frequency, 4))
print("Relative frequency lift:", round(frequency_lift, 2), "%")

print("\n2. NOVELTY EFFECT")
print("Early relative lift:", round(early_lift, 2), "%")
print("Late relative lift:", round(late_lift, 2), "%")

print("\n3. VARIABLE PROFITABILITY")
print("Control variable CM/user: Rs.", round(control_variable_cm, 2))
print("Free delivery variable CM/user: Rs.", round(treatment_variable_cm, 2))
print("Difference per user: Rs.", round(cm_difference, 2))
print("Profitability test p-value:", f"{cm_test.pvalue:.8e}")

print("\n4. FULLY ALLOCATED PROFITABILITY")
print("Control fully allocated CM/order: Rs.", round(control_full_cm, 2))
print("Free delivery fully allocated CM/order: Rs.", round(treatment_full_cm, 2))

print("\n5. FINAL BUSINESS RECOMMENDATION")
print("Do not roll out the current free-delivery offer universally.")
print("Redesign the offer to protect contribution margin.")
print("Test targeted incentives and monitor long-term customer behaviour.")
print("=" * 60)

# M4 dashboard exports
dashboard_folder = "../04_Dashboard/data"
os.makedirs(dashboard_folder, exist_ok=True)

# 1. Night conversion
conversion_summary.reset_index().to_csv(
    f"{dashboard_folder}/m4_conversion_summary.csv",
    index=False
)

# 2. Night order frequency
frequency_summary.reset_index().to_csv(
    f"{dashboard_folder}/m4_frequency_summary.csv",
    index=False
)

# 3. Night AOV
aov_summary.reset_index().to_csv(
    f"{dashboard_folder}/m4_aov_summary.csv",
    index=False
)

# 4. Fully allocated contribution margin
cm_summary.reset_index().to_csv(
    f"{dashboard_folder}/m4_contribution_margin.csv",
    index=False
)

# 5. Weekly novelty effect
weekly_summary.reset_index().to_csv(
    f"{dashboard_folder}/m4_weekly_novelty.csv",
    index=False
)

# 6. Historical randomisation balance
balance_summary.reset_index().to_csv(
    f"{dashboard_folder}/m4_randomisation_balance.csv",
    index=False
)

# 7. Variable profitability
economic_summary.reset_index().to_csv(
    f"{dashboard_folder}/m4_economic_summary.csv",
    index=False
)

# 8. Customer-level profitability
customer_cm.to_csv(
    f"{dashboard_folder}/m4_customer_profitability.csv",
    index=False
)

# 9. Key experiment metrics
m4_kpis = pd.DataFrame({
    "metric": [
        "conversion_lift_percentage_points",
        "conversion_p_value",
        "frequency_lift_pct",
        "frequency_p_value",
        "early_lift_pct",
        "late_lift_pct",
        "novelty_lift_change_pp",
        "variable_cm_difference_per_user",
        "profitability_p_value"
    ],
    "value": [
        conversion_lift_pp,
        p_value,
        frequency_lift_pct,
        test_result.pvalue,
        early_lift,
        late_lift,
        late_lift - early_lift,
        difference,
        cm_test.pvalue
    ]
})

m4_kpis.to_csv(
    f"{dashboard_folder}/m4_experiment_kpis.csv",
    index=False
)

print("\nM4 DASHBOARD DATA EXPORT COMPLETED")

