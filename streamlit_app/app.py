"""
Food Delivery Analytics dashboard.

Reads the dbt marts in Snowflake (fct_orders, dim_restaurants, dim_customers)
and the restaurants snapshot.

Run from the project root:
    source .venv/bin/activate && source .env
    streamlit run streamlit_app/app.py
"""

import os
from datetime import timedelta

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Food Delivery Analytics", page_icon="🍕", layout="wide")

if "SNOWFLAKE_PASSWORD" not in os.environ:
    st.error("SNOWFLAKE_PASSWORD is not set. Run `source .env` in your terminal, then restart the app.")
    st.stop()

from data import load_customers, load_orders, load_plan_history, load_restaurants  # noqa: E402

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
# XING design colours
PETROL_DARK = "#006567"
PETROL = "#007575"
PETROL_SMART = "#7FBABA"
PETROL_LIGHT = "#BFDCDC"
LIME = "#B0D400"
LIME_LIGHT = "#D7E97F"

ACCENT = PETROL                 # bars and lines on filtered data
ALL_TIME = PETROL_SMART         # charts from pre-aggregated, all-time dbt data
CITY_COLORS = [PETROL_DARK, LIME, PETROL_SMART, LIME_LIGHT, PETROL_LIGHT]


def euro(value: float, decimals: int = 0) -> str:
    return f"€{value:,.{decimals}f}"


# ------------------------------------------------------------------ load data

orders = load_orders()
restaurants = load_restaurants()
customers = load_customers()
plan_history = load_plan_history()

orders["is_delivered"] = orders["is_delivered"].astype(bool)

# -------------------------------------------------------------------- filters

st.sidebar.header("Filters")

min_date = orders["order_date"].min().date()
max_date = orders["order_date"].max().date()
date_range = st.sidebar.date_input(
    "Order date", value=(min_date, max_date), min_value=min_date, max_value=max_date
)
if not isinstance(date_range, tuple) or len(date_range) != 2:
    st.info("Pick an end date for the date range.")
    st.stop()
start, end = date_range

all_cities = sorted(orders["restaurant_city"].dropna().unique())
all_cuisines = sorted(orders["cuisine"].dropna().unique())
# empty selection = all
selected_cities = st.sidebar.multiselect("City", all_cities, placeholder="All cities") or all_cities
selected_cuisines = st.sidebar.multiselect("Cuisine", all_cuisines, placeholder="All cuisines") or all_cuisines

st.sidebar.divider()
st.sidebar.caption(
    "Data: Snowflake marts built with dbt  \n"
    "`fct_orders` · `dim_restaurants` · `dim_customers`"
)


def apply_filters(df: pd.DataFrame, date_from, date_to) -> pd.DataFrame:
    mask = (
        df["order_date"].between(pd.Timestamp(date_from), pd.Timestamp(date_to))
        & df["restaurant_city"].isin(selected_cities)
        & df["cuisine"].isin(selected_cuisines)
    )
    return df[mask]


filtered = apply_filters(orders, start, end)

# previous period of the same length, for the KPI deltas
period_days = (end - start).days + 1
previous = apply_filters(orders, start - timedelta(days=period_days), start - timedelta(days=1))

if filtered.empty:
    st.warning("No orders match these filters.")
    st.stop()

delivered = filtered[filtered["is_delivered"]]

# ----------------------------------------------------------------------- KPIs


def calc_kpis(df: pd.DataFrame) -> dict:
    done = df[df["is_delivered"]]
    revenue = done["total_paid_eur"].sum()
    count = len(done)
    return {
        "revenue": revenue,
        "orders": count,
        "aov": revenue / count if count else 0,
        "delivery": done["delivery_minutes"].mean(),
        "cancel_rate": (~df["is_delivered"]).mean() * 100,
    }


current = calc_kpis(filtered)
before = calc_kpis(previous) if not previous.empty else None


def pct_change(key: str):
    if before is None or not before[key]:
        return None
    return f"{(current[key] - before[key]) / before[key] * 100:+.1f}%"


def abs_change(key: str, unit: str):
    if before is None or pd.isna(before[key]):
        return None
    return f"{current[key] - before[key]:+.1f} {unit}"


st.title("🍕 Food Delivery Analytics")
st.caption(f"{start:%d %b %Y} – {end:%d %b %Y}  ·  {len(filtered):,} orders")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Revenue", euro(current["revenue"]), pct_change("revenue"), border=True)
k2.metric("Delivered orders", f"{current['orders']:,}", pct_change("orders"), border=True)
k3.metric("Avg order value", euro(current["aov"], 2), pct_change("aov"), border=True)
k4.metric("Avg delivery time", f"{current['delivery']:.1f} min",
          abs_change("delivery", "min"), delta_color="inverse", border=True)
k5.metric("Cancellation rate", f"{current['cancel_rate']:.1f}%",
          abs_change("cancel_rate", "pp"), delta_color="inverse", border=True)

if before is None:
    st.caption("Arrows compare with the previous period of the same length. "
               "Pick a shorter date range to see them.")

overview_tab, restaurants_tab, customers_tab = st.tabs(["Overview", "Restaurants", "Customers"])

# ------------------------------------------------------------------- overview

with overview_tab:
    left, right = st.columns([2, 1])

    with left:
        st.subheader("Revenue over time")
        split_by_city = st.toggle("Split by city")

        # weekly for longer ranges (full weeks only, so partial weeks don't look like drops),
        # daily for short ranges
        trend = delivered.copy()
        if period_days >= 28:
            trend["period"] = trend["order_date"].dt.to_period("W").dt.start_time
            full_weeks = (trend["period"] >= pd.Timestamp(start)) & (
                trend["period"] + pd.Timedelta(days=6) <= pd.Timestamp(end))
            trend = trend[full_weeks]
            period_label = "Week"
        else:
            trend["period"] = trend["order_date"]
            period_label = "Day"

        group_cols = ["period", "restaurant_city"] if split_by_city else ["period"]
        trend = trend.groupby(group_cols, as_index=False)["total_paid_eur"].sum()

        line = alt.Chart(trend).mark_line(point=True).encode(
            x=alt.X("period:T", title=period_label),
            y=alt.Y("total_paid_eur:Q", title="Revenue (€)"),
            tooltip=[alt.Tooltip("period:T", title=period_label),
                     alt.Tooltip("total_paid_eur:Q", title="Revenue", format=",.0f")]
            + ([alt.Tooltip("restaurant_city:N", title="City")] if split_by_city else []),
        )
        if split_by_city:
            line = line.encode(color=alt.Color("restaurant_city:N", title="City",
                                                scale=alt.Scale(range=CITY_COLORS)))
        else:
            line = line.encode(color=alt.value(ACCENT))
        st.altair_chart(line, width="stretch")

    with right:
        st.subheader("Revenue by city")
        by_city = delivered.groupby("restaurant_city", as_index=False)["total_paid_eur"].sum()
        st.altair_chart(
            alt.Chart(by_city).mark_bar(color=ACCENT).encode(
                x=alt.X("total_paid_eur:Q", title="Revenue (€)"),
                y=alt.Y("restaurant_city:N", sort="-x", title=None),
                tooltip=[alt.Tooltip("restaurant_city:N", title="City"),
                         alt.Tooltip("total_paid_eur:Q", title="Revenue", format=",.0f")],
            ),
            width="stretch",
        )

    left, right = st.columns(2)

    with left:
        st.subheader("Orders by hour of day")
        by_hour = (filtered.groupby("order_hour").size()
                   .reindex(range(24), fill_value=0)
                   .rename_axis("order_hour").reset_index(name="orders"))
        st.altair_chart(
            alt.Chart(by_hour).mark_bar(color=ACCENT).encode(
                x=alt.X("order_hour:O", title="Hour"),
                y=alt.Y("orders:Q", title="Orders"),
                tooltip=["order_hour", "orders"],
            ),
            width="stretch",
        )

    with right:
        st.subheader("Busiest time slots")
        slots = filtered.groupby(["order_weekday", "order_hour"], as_index=False).size()
        st.altair_chart(
            alt.Chart(slots).mark_rect().encode(
                x=alt.X("order_hour:O", title="Hour"),
                y=alt.Y("order_weekday:O", sort=WEEKDAYS, title=None),
                color=alt.Color("size:Q", title="Orders",
                                scale=alt.Scale(range=[LIME_LIGHT, PETROL_SMART, PETROL_DARK])),
                tooltip=[alt.Tooltip("order_weekday:N", title="Day"),
                         alt.Tooltip("order_hour:O", title="Hour"),
                         alt.Tooltip("size:Q", title="Orders")],
            ),
            width="stretch",
        )

# ---------------------------------------------------------------- restaurants

with restaurants_tab:
    stats = (
        filtered.groupby("restaurant_id")
        .agg(
            delivered_orders=("is_delivered", "sum"),
            all_orders=("order_id", "count"),
            revenue_eur=("total_paid_eur", "sum"),
            avg_delivery_minutes=("delivery_minutes", "mean"),
        )
        .reset_index()
        .merge(restaurants[["restaurant_id", "restaurant_name", "city", "cuisine", "plan", "rating"]],
               on="restaurant_id")
    )
    stats["cancellation_rate"] = (1 - stats["delivered_orders"] / stats["all_orders"]) * 100

    left, right = st.columns(2)

    with left:
        st.subheader("Top 10 restaurants")
        top10 = stats.nlargest(10, "revenue_eur")
        st.altair_chart(
            alt.Chart(top10).mark_bar().encode(
                x=alt.X("revenue_eur:Q", title="Revenue (€)"),
                y=alt.Y("restaurant_name:N", sort="-x", title=None),
                color=alt.Color("plan:N", title="Plan",
                                scale=alt.Scale(domain=["Basic", "Premium"],
                                                range=[PETROL_SMART, PETROL_DARK])),
                tooltip=[alt.Tooltip("restaurant_name:N", title="Restaurant"),
                         alt.Tooltip("city:N", title="City"),
                         alt.Tooltip("cuisine:N", title="Cuisine"),
                         alt.Tooltip("revenue_eur:Q", title="Revenue", format=",.0f")],
            ),
            width="stretch",
        )

    with right:
        st.subheader("Revenue by cuisine")
        by_cuisine = delivered.groupby("cuisine", as_index=False)["total_paid_eur"].sum()
        st.altair_chart(
            alt.Chart(by_cuisine).mark_bar(color=ACCENT).encode(
                x=alt.X("total_paid_eur:Q", title="Revenue (€)"),
                y=alt.Y("cuisine:N", sort="-x", title=None),
                tooltip=[alt.Tooltip("cuisine:N", title="Cuisine"),
                         alt.Tooltip("total_paid_eur:Q", title="Revenue", format=",.0f")],
            ),
            width="stretch",
        )

    st.subheader("Average delivery time by hour")
    # skip quiet night hours: with only a handful of orders, the average jumps around
    delivery_by_hour = (delivered.groupby("order_hour")["delivery_minutes"]
                        .agg(["mean", "count"]).reset_index()
                        .rename(columns={"mean": "delivery_minutes"}))
    delivery_by_hour = delivery_by_hour[delivery_by_hour["count"] >= 20]
    st.altair_chart(
        alt.Chart(delivery_by_hour).mark_line(color=PETROL_DARK, point=alt.OverlayMarkDef(color=PETROL_DARK)).encode(
            x=alt.X("order_hour:O", title="Hour"),
            y=alt.Y("delivery_minutes:Q", title="Minutes", scale=alt.Scale(zero=False)),
            tooltip=[alt.Tooltip("order_hour:O", title="Hour"),
                     alt.Tooltip("delivery_minutes:Q", title="Avg minutes", format=".1f")],
        ),
        width="stretch",
    )
    st.caption("Deliveries are slower at the lunch and dinner peaks. Hours with fewer than 20 orders are hidden.")

    st.subheader("All restaurants")
    st.dataframe(
        stats.sort_values("revenue_eur", ascending=False)[
            ["restaurant_name", "city", "cuisine", "plan", "rating", "delivered_orders",
             "revenue_eur", "avg_delivery_minutes", "cancellation_rate"]
        ],
        hide_index=True,
        column_config={
            "restaurant_name": "Restaurant",
            "city": "City",
            "cuisine": "Cuisine",
            "plan": "Plan",
            "rating": st.column_config.NumberColumn("Rating", format="%.1f ⭐"),
            "delivered_orders": st.column_config.NumberColumn("Orders"),
            "revenue_eur": st.column_config.NumberColumn("Revenue", format="euro"),
            "avg_delivery_minutes": st.column_config.NumberColumn("Avg delivery", format="%.1f min"),
            "cancellation_rate": st.column_config.NumberColumn("Cancelled", format="%.1f%%"),
        },
    )

    st.subheader("Plan change history")
    st.caption("From the dbt snapshot `restaurants_snapshot` (SCD Type 2). Not affected by filters.")
    if plan_history.empty:
        st.info("No plan changes recorded yet.")
    else:
        history = plan_history.copy()
        for col in ["valid_from", "valid_to"]:
            history[col] = history[col].apply(
                lambda v: "current" if pd.isna(v) else pd.Timestamp(v).strftime("%Y-%m-%d %H:%M")
            )
        st.dataframe(
            history[["restaurant_name", "plan", "valid_from", "valid_to"]],
            hide_index=True,
            column_config={
                "restaurant_name": "Restaurant",
                "plan": "Plan",
                "valid_from": "Valid from",
                "valid_to": "Valid to",
            },
        )

# ------------------------------------------------------------------ customers

with customers_tab:
    st.info(
        "Charts marked **all-time** come from `dim_customers`, which dbt pre-aggregates. "
        "They ignore the filters. The first chart is calculated from the filtered orders."
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Orders per customer")
        st.caption("Selected period, delivered orders")
        per_customer = delivered.groupby("customer_id").size()
        buckets = ["1", "2", "3", "4", "5", "6-10", "11-20", "21+"]
        bucketed = pd.cut(per_customer, bins=[0, 1, 2, 3, 4, 5, 10, 20, float("inf")], labels=buckets)
        distribution = (bucketed.value_counts().reindex(buckets, fill_value=0)
                        .rename_axis("orders").reset_index(name="customers"))
        st.altair_chart(
            alt.Chart(distribution).mark_bar(color=ACCENT).encode(
                x=alt.X("orders:O", sort=buckets, title="Orders per customer", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("customers:Q", title="Customers"),
                tooltip=["orders", "customers"],
            ),
            width="stretch",
        )

    with right:
        st.subheader("Top 10 customers")
        st.caption("All-time lifetime value")
        st.dataframe(
            customers.nlargest(10, "lifetime_value_eur")[
                ["full_name", "city", "total_orders", "lifetime_value_eur", "favourite_cuisine"]
            ],
            hide_index=True,
            column_config={
                "full_name": "Customer",
                "city": "City",
                "total_orders": "Orders",
                "lifetime_value_eur": st.column_config.NumberColumn("Lifetime value", format="euro"),
                "favourite_cuisine": "Favourite cuisine",
            },
        )

    left, right = st.columns(2)

    with left:
        st.subheader("Favourite cuisines")
        st.caption("All-time")
        favourites = (customers["favourite_cuisine"].dropna().value_counts()
                      .rename_axis("cuisine").reset_index(name="customers"))
        st.altair_chart(
            alt.Chart(favourites).mark_bar(color=ALL_TIME).encode(
                x=alt.X("customers:Q", title="Customers"),
                y=alt.Y("cuisine:N", sort="-x", title=None),
                tooltip=["cuisine", "customers"],
            ),
            width="stretch",
        )

    with right:
        st.subheader("Customers by city")
        st.caption("All-time")
        by_customer_city = (customers["city"].value_counts()
                            .rename_axis("city").reset_index(name="customers"))
        st.altair_chart(
            alt.Chart(by_customer_city).mark_bar(color=ALL_TIME).encode(
                x=alt.X("customers:Q", title="Customers"),
                y=alt.Y("city:N", sort="-x", title=None),
                tooltip=["city", "customers"],
            ),
            width="stretch",
        )

st.divider()
st.caption("Pipeline: CSV → Snowflake (RAW) → dbt (staging → intermediate → marts) → Streamlit")