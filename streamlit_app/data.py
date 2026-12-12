"""
Snowflake connection and queries for the dashboard.

The app only reads from the dbt MARTS (and the SNAPSHOTS schema for plan history).
Results are cached, so moving a filter in the app never runs a new Snowflake query.
"""

import os
from decimal import Decimal

import pandas as pd
import snowflake.connector
import streamlit as st

DATABASE = "FOOD_DELIVERY"


@st.cache_resource
def get_connection():
    """One Snowflake connection, reused by every query."""
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT", "RXNEYFV-JZ27496"),
        user=os.getenv("SNOWFLAKE_USER", "SMQUADRI"),
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role="TRANSFORMER",
        warehouse="FOOD_WH",
        database=DATABASE,
    )


def run_query(sql: str) -> pd.DataFrame:
    """Run a query and return a DataFrame with lower-case columns and proper types."""
    cur = get_connection().cursor()
    try:
        cur.execute(sql)
        columns = [c[0].lower() for c in cur.description]
        df = pd.DataFrame(cur.fetchall(), columns=columns)
    finally:
        cur.close()

    # Snowflake NUMBER columns arrive as Python Decimals: turn them into normal numbers
    for col in df.columns:
        first = df[col].dropna().head(1)
        if not first.empty and isinstance(first.iloc[0], Decimal):
            df[col] = pd.to_numeric(df[col])
    return df


@st.cache_data(ttl=600, show_spinner="Loading orders from Snowflake...")
def load_orders() -> pd.DataFrame:
    """fct_orders joined with restaurant details (star schema: fact + dimension)."""
    df = run_query("""
        SELECT
            f.*,
            r.restaurant_name,
            r.city AS restaurant_city,
            r.cuisine,
            r.plan
        FROM MARTS.FCT_ORDERS f
        LEFT JOIN MARTS.DIM_RESTAURANTS r
            ON f.restaurant_id = r.restaurant_id
    """)
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["order_month"] = pd.to_datetime(df["order_month"])
    return df


@st.cache_data(ttl=600)
def load_restaurants() -> pd.DataFrame:
    return run_query("SELECT * FROM MARTS.DIM_RESTAURANTS")


@st.cache_data(ttl=600)
def load_customers() -> pd.DataFrame:
    return run_query("SELECT * FROM MARTS.DIM_CUSTOMERS")


@st.cache_data(ttl=600)
def load_plan_history() -> pd.DataFrame:
    """Restaurants with more than one version in the SCD2 snapshot."""
    return run_query("""
        SELECT
            restaurant_id,
            restaurant_name,
            plan,
            dbt_valid_from AS valid_from,
            dbt_valid_to   AS valid_to
        FROM SNAPSHOTS.RESTAURANTS_SNAPSHOT
        WHERE restaurant_id IN (
            SELECT restaurant_id
            FROM SNAPSHOTS.RESTAURANTS_SNAPSHOT
            GROUP BY restaurant_id
            HAVING COUNT(*) > 1
        )
        ORDER BY restaurant_id, dbt_valid_from
    """)