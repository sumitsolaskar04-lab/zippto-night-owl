import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="ZIPPTO | Night Owl",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAVY = "#0B1220"
PANEL = "#111C2E"
TEAL = "#14B8A6"
RED = "#F87171"
GREEN = "#34D399"
MUTED = "#9AA8BC"

st.markdown("""
<style>
    .stApp { background: #0B1220; color: #F8FAFC; }
    [data-testid="stSidebar"] { background: #101B2B; }
    [data-testid="stMetric"] {
        background: #111C2E; border: 1px solid #243449;
        padding: 16px 18px; border-radius: 12px;
    }
    [data-testid="stMetricLabel"] { color: #A9B8CC; }
    [data-testid="stMetricValue"] { color: #F8FAFC; }
    .eyebrow { color: #14B8A6; font-size: .78rem; letter-spacing: .14em; font-weight: 700; }
    .hero { font-size: 2.25rem; font-weight: 800; line-height: 1.1; color: #F8FAFC; margin: .25rem 0 .5rem 0; }
    .subtle { color: #A9B8CC; }
    .section { font-size: 1.25rem; font-weight: 750; margin: 1.2rem 0 .5rem 0; }
    .callout { background: #13263A; border-left: 4px solid #14B8A6; padding: 14px 16px; border-radius: 8px; }
    .warning { background: #321D26; border-left: 4px solid #F87171; padding: 14px 16px; border-radius: 8px; }
    div[data-testid="stDataFrame"] { border: 1px solid #243449; border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

# Verified M1-M4 snapshot values from the completed project analysis.
cities = pd.DataFrame([
    {"City":"Hyderabad","Night orders":5061,"Night CM":-273096.17,"CM / order":-53.96,"Net GMV":16775099.24},
    {"City":"Gurugram","Night orders":5239,"Night CM":-274579.95,"CM / order":-52.41,"Net GMV":16988364.42},
    {"City":"Mumbai","Night orders":8973,"Night CM":-93621.58,"CM / order":-10.43,"Net GMV":29137953.11},
    {"City":"Bengaluru","Night orders":10070,"Night CM":-27015.72,"CM / order":-2.68,"Net GMV":32091202.91},
])
hourly = pd.DataFrame([
    {"Hour":"00:00–00:59","Orders":12281,"CM":-260846.40,"CM / order":-21.24},
    {"Hour":"01:00–01:59","Orders":8796,"CM":-192128.45,"CM / order":-21.84},
    {"Hour":"02:00–02:59","Orders":5303,"CM":-114295.30,"CM / order":-21.55},
    {"Hour":"03:00–03:59","Orders":2963,"CM":-64243.27,"CM / order":-21.68},
])
weekly = pd.DataFrame([
    {"Week":"W1","Frequency lift":36.57},
    {"Week":"W2","Frequency lift":27.19},
    {"Week":"W3","Frequency lift":12.05},
    {"Week":"W4","Frequency lift":14.42},
    {"Week":"W5","Frequency lift":10.19},
    {"Week":"W6","Frequency lift":12.51},
    {"Week":"W7","Frequency lift":7.47},
    {"Week":"W8","Frequency lift":-0.03},
])
city_options = ["All cities"] + cities["City"].tolist()
selected_city = st.sidebar.selectbox("City filter", city_options)
st.sidebar.markdown("---")
st.sidebar.markdown("**ZIPPTO / NIGHT OWL**")
st.sidebar.caption("Executive business intelligence · India · IST")
st.sidebar.caption("Analysis period: 03 Aug – 22 Nov 2026")
st.sidebar.caption("Night window: 00:00–03:59 IST")

st.markdown('<div class="eyebrow">BUSINESS INTELLIGENCE · M1–M4</div>', unsafe_allow_html=True)
st.markdown('<div class="hero">Night-time economics,<br>under the microscope.</div>', unsafe_allow_html=True)
st.markdown('<div class="subtle">Executive performance, city-level profitability and free-delivery experiment readout.</div>', unsafe_allow_html=True)
st.markdown("")

tab1, tab2, tab3, tab4 = st.tabs([
    "01 · Executive overview",
    "02 · Night profitability",
    "03 · Experiment impact",
    "04 · Methodology",
])

def inr(x, decimals=0):
    return f"₹{x:,.{decimals}f}"

with tab1:
    st.markdown('<div class="section">Executive overview</div>', unsafe_allow_html=True)
    k1,k2,k3,k4 = st.columns(4)
    k1.metric("Delivered orders · all 16 weeks", "316,981")
    k2.metric("Night order share · since launch", "16.89%", "29,343 / 173,726")
    k3.metric("Day AOV", "₹575.30", "144,383 orders")
    k4.metric("Night AOV", "₹475.08", "29,343 orders")
    k5,k6,k7,k8 = st.columns(4)
    k5.metric("Day CM / order", "+₹97.17")
    k6.metric("Night CM / order", "−₹22.78")
    k7.metric("Day on-time delivery", "66.58%")
    k8.metric("Night on-time delivery", "80.31%")

    st.markdown('<div class="section">Contribution margin · fully allocated</div>', unsafe_allow_html=True)
    cmc1, cmc2 = st.columns(2)
    cmc1.metric("Day contribution margin / order", "+₹97.17")
    cmc2.metric("Night contribution margin / order", "−₹22.78")
    st.markdown('<div class="warning"><b>Core finding:</b> Night orders are lower-value and loss-making after rider, packaging and all night store operating costs, despite better on-time delivery.</div>', unsafe_allow_html=True)

    st.markdown('<div class="section">Service and refund quality</div>', unsafe_allow_html=True)
    q1,q2,q3,q4,q5 = st.columns(5)
    q1.metric("Day on-time", "66.58%")
    q2.metric("Night on-time", "80.31%")
    q3.metric("Day refund rate", "1.81%")
    q4.metric("Night refund rate", "2.72%")
    q5.metric("Night repeat customer rate", "85.72%")

    st.markdown('<div class="section">Net GMV by city · since launch</div>', unsafe_allow_html=True)
    gmv = cities.sort_values("Net GMV", ascending=False)
    fig = px.bar(gmv, x="City", y="Net GMV", text=gmv["Net GMV"].map(lambda x: f"₹{x/1e6:.2f}M"))
    fig.update_traces(marker_color=TEAL, textposition="outside")
    fig.update_layout(template="plotly_dark", paper_bgcolor=NAVY, plot_bgcolor=NAVY,
                      font_color="#F8FAFC", yaxis_title="Net GMV (₹)", xaxis_title="",
                      showlegend=False, margin=dict(l=10,r=10,t=30,b=10))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Net GMV is GMV less discounts. Refunds are reported separately using original-order attribution.")

with tab2:
    st.markdown('<div class="section">Night profitability analysis</div>', unsafe_allow_html=True)
    n1,n2,n3,n4 = st.columns(4)
    n1.metric("Night delivered orders", "29,343")
    n2.metric("Total night contribution margin", "−₹6.68L")
    n3.metric("Night-enabled stores", "16")
    n4.metric("Store-night coverage", "912", "57 nights × 16 stores")
    st.markdown('<div class="callout"><b>Store-night treatment:</b> 896 store-nights had orders; 16 had zero orders. The additional ₹36,800 fixed cost is included in total night contribution margin.</div>', unsafe_allow_html=True)

    st.markdown('<div class="section">Night cost structure</div>', unsafe_allow_html=True)
    cost = pd.DataFrame({
        "Component":["Net revenue","Rider cost","Packaging cost","Allocated store cost on order-bearing store-nights","Zero-order store cost"],
        "Amount":[3336581.57,-1701894,-205401,-2060800,-36800]
    })
    cost["Display"] = cost["Amount"].map(lambda x: inr(x,2))
    st.dataframe(cost[["Component","Display"]], hide_index=True, use_container_width=True)
    st.metric("Total night contribution margin after all store-night costs", "−₹6,68,313.43")

    st.markdown('<div class="section">City profitability detail</div>', unsafe_allow_html=True)
    view = cities.copy()
    if selected_city != "All cities":
        view = view[view["City"] == selected_city]
    view["Night CM"] = view["Night CM"].map(lambda x: inr(x,2))
    view["CM / order"] = view["CM / order"].map(lambda x: inr(x,2))
    view["Net GMV"] = view["Net GMV"].map(lambda x: inr(x,2))
    st.dataframe(view[["City","Night orders","Night CM","CM / order","Net GMV"]], hide_index=True, use_container_width=True)
    st.caption("City night CM includes ₹9,200 per city for the allocation of zero-order store-night costs. City CM/order is based on delivered night orders.")

    st.markdown('<div class="section">Night economics by hour</div>', unsafe_allow_html=True)
    fig2 = px.bar(hourly, x="Hour", y="CM", text=hourly["CM"].map(lambda x: f"−₹{abs(x)/1000:.1f}K"))
    fig2.update_traces(marker_color=RED, textposition="outside")
    fig2.update_layout(template="plotly_dark", paper_bgcolor=NAVY, plot_bgcolor=NAVY,
                       font_color="#F8FAFC", yaxis_title="Contribution margin (₹)", xaxis_title="",
                       showlegend=False, margin=dict(l=10,r=10,t=30,b=10))
    st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(hourly.assign(CM=hourly["CM"].map(lambda x: inr(x,2)),
                               **{"CM / order":hourly["CM / order"].map(lambda x:inr(x,2))}),
                 hide_index=True, use_container_width=True)
    st.caption("Hourly CM sums to −₹631,513.43 before the additional ₹36,800 zero-order store-night cost.")

with tab3:
    st.markdown('<div class="section">Experiment impact · free delivery vs control</div>', unsafe_allow_html=True)
    e1,e2,e3,e4 = st.columns(4)
    e1.metric("Night order frequency lift", "+14.85%")
    e2.metric("Conversion lift", "+0.35 pp", "Not significant · p = 0.377")
    e3.metric("Variable CM / user · control", "₹40.30")
    e4.metric("Variable CM / user · free delivery", "₹27.82", "₹12.48 lower")
    st.markdown('<div class="section">Experiment assignment and conversion</div>', unsafe_allow_html=True)
    exp = pd.DataFrame([
        {"Group":"Control","Assigned users":20902,"Night converters":4426,"Conversion":21.175,"Orders / user":0.6501,"Variable CM / user":40.30},
        {"Group":"Free delivery","Assigned users":21098,"Night converters":4542,"Conversion":21.528,"Orders / user":0.7467,"Variable CM / user":27.82},
    ])
    st.dataframe(exp.assign(Conversion=exp["Conversion"].map(lambda x:f"{x:.3f}%"),
                            **{"Variable CM / user":exp["Variable CM / user"].map(lambda x:inr(x,2))}),
                 hide_index=True, use_container_width=True)
    st.markdown('<div class="section">Weekly night-order frequency lift</div>', unsafe_allow_html=True)
    fig3 = px.bar(weekly, x="Week", y="Frequency lift", text=weekly["Frequency lift"].map(lambda x:f"{x:+.2f}%"))
    fig3.update_traces(marker_color=TEAL, textposition="outside")
    fig3.update_layout(template="plotly_dark", paper_bgcolor=NAVY, plot_bgcolor=NAVY,
                       font_color="#F8FAFC", yaxis_title="Relative lift (%)", xaxis_title="",
                       showlegend=False, margin=dict(l=10,r=10,t=30,b=10))
    st.plotly_chart(fig3, use_container_width=True)
    st.caption("Relative lift declines from +31.90% in weeks 1–2 to +3.67% in weeks 7–8. This is descriptive evidence of novelty fade, not a formal interaction test.")

    st.markdown('<div class="section">Statistical and economic readout</div>', unsafe_allow_html=True)
    st.markdown("""
    - Night conversion: control **21.175%**, free delivery **21.528%**; difference **+0.353 percentage points**, 95% CI **[−0.431, +1.137] pp**, p = **0.377279**. Not statistically significant.
    - Night order frequency: **0.6501** vs **0.7467** orders per assigned user; **+14.85%**. Statistically significant (Welch test, p < 0.001).
    - Variable contribution margin per assigned user: **₹40.30** vs **₹27.82**; difference **−₹12.48**, 95% CI **[−₹14.16, −₹10.80]**, p = **5.50 × 10⁻⁴⁸**.
    - Variable contribution margin per order: control **₹61.99**, free delivery **₹37.26**.
    - AOV: control **₹474.54**, free delivery **₹475.54**.
    """)
    st.markdown('<div class="warning"><b>Management recommendation:</b> Do not universally roll out the current free-delivery offer. It increases night-order frequency, but the increase does not translate into better customer-level economics. Redesign the offer, target incentives selectively, and monitor long-term incremental contribution margin rather than order frequency alone.</div>', unsafe_allow_html=True)

with tab4:
    st.markdown('<div class="section">Methodology and interpretation notes</div>', unsafe_allow_html=True)
    methodology = [
        ("Night window","00:00–03:59 IST"),
        ("Launch date","28 Sep 2026"),
        ("Business-question population","Delivered, non-test orders"),
        ("Night fixed cost","₹2,300 per night-enabled store-night"),
        ("Net revenue","22% × (GMV − discount) + delivery fee"),
        ("Packaging cost","₹7 per order"),
        ("Store-night coverage","16 stores × 57 nights = 912 store-nights"),
        ("Store-night outcomes","896 store-nights with orders; 16 zero-order store-nights"),
        ("Total night store cost","₹2,097,600"),
        ("Experiment economics","Variable CM/user excludes fixed store costs"),
        ("Refund attribution","Refunds matched to original orders by order ID and attributed to original order period"),
        ("City allocation","₹9,200 zero-order fixed cost allocated to each city"),
    ]
    st.table(pd.DataFrame(methodology, columns=["Definition","Treatment"]))
    st.markdown("""
    **Important interpretation distinctions**
    - The night total CM includes all 912 store-night costs, including the 16 store-nights with no orders.
    - Hourly CM sums to the order-bearing store-night result before zero-order store costs.
    - City CM includes the ₹9,200 per-city allocation of zero-order store-night costs.
    - Fixed store cost is an accounting allocation, not a direct causal effect of the free-delivery treatment. Use variable CM/user for treatment economics and fully allocated CM for total business profitability.
    - Refund rates use the original order's time period, not the time the refund was processed.
    """)
    st.caption("ZIPPTO NIGHT OWL · M1–M4 analytical snapshot · INR · IST")

st.markdown("---")
st.caption("ZIPPTO NIGHT OWL | Executive Business Intelligence Dashboard · Snapshot of completed M1–M4 analysis. Not a live connection to source systems.")
