-- =====================================================================
-- Phase 2: load the raw CSV files into FOOD_DELIVERY.RAW
-- Run in Snowsight as ACCOUNTADMIN, one part at a time.
-- =====================================================================

USE ROLE ACCOUNTADMIN;
USE WAREHOUSE FOOD_WH;
USE SCHEMA FOOD_DELIVERY.RAW;


-- ---------------------------------------------------------------------
-- PART 1: file format + stage
-- ---------------------------------------------------------------------

-- How to read our CSV files
CREATE OR REPLACE FILE FORMAT csv_format
  TYPE = CSV
  SKIP_HEADER = 1                       -- first line is column names
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  EMPTY_FIELD_AS_NULL = TRUE            -- empty value -> NULL
  NULL_IF = ('')
  TRIM_SPACE = FALSE;                   -- keep raw data exactly as it is

-- Landing area for the files (internal stage = storage inside Snowflake)
CREATE STAGE IF NOT EXISTS raw_stage
  FILE_FORMAT = csv_format;

-- >>> Now upload the 3 CSV files to RAW_STAGE in the Snowsight UI <<<
-- Then check they arrived:
LIST @raw_stage;


-- ---------------------------------------------------------------------
-- PART 2: raw tables (columns match the CSV files 1:1)
-- ---------------------------------------------------------------------

CREATE OR REPLACE TABLE restaurants (
  restaurant_id    NUMBER,
  restaurant_name  VARCHAR,
  city             VARCHAR,
  cuisine          VARCHAR,
  plan             VARCHAR,
  rating           NUMBER(2,1),
  opened_date      DATE,
  updated_at       TIMESTAMP_NTZ
);

CREATE OR REPLACE TABLE customers (
  customer_id  NUMBER,
  first_name   VARCHAR,
  last_name    VARCHAR,
  email        VARCHAR,
  city         VARCHAR,
  signup_date  DATE
);

CREATE OR REPLACE TABLE orders (
  order_id            NUMBER,
  customer_id         NUMBER,
  restaurant_id       NUMBER,
  order_status        VARCHAR,
  amount_cents        NUMBER,
  delivery_fee_cents  NUMBER,
  tip_cents           NUMBER,
  created_at_utc      TIMESTAMP_NTZ,
  delivered_at_utc    TIMESTAMP_NTZ
);


-- ---------------------------------------------------------------------
-- PART 3: load the files into the tables
-- ---------------------------------------------------------------------

COPY INTO restaurants FROM @raw_stage/restaurants.csv;
COPY INTO customers   FROM @raw_stage/customers.csv;
COPY INTO orders      FROM @raw_stage/orders.csv;


-- ---------------------------------------------------------------------
-- PART 4: check the load
-- ---------------------------------------------------------------------

-- Expected: restaurants 30, customers 504, orders 5040
SELECT 'restaurants' AS table_name, COUNT(*) AS row_count FROM restaurants
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'orders',    COUNT(*) FROM orders;

-- Look at the mess dbt will clean up in Phase 3
SELECT order_status, COUNT(*) FROM orders GROUP BY 1 ORDER BY 2 DESC;
SELECT city, COUNT(*) FROM restaurants GROUP BY 1 ORDER BY 1;

-- Can the dbt role read the raw data? (should return 5040)
USE ROLE TRANSFORMER;
SELECT COUNT(*) FROM FOOD_DELIVERY.RAW.ORDERS;
USE ROLE ACCOUNTADMIN;