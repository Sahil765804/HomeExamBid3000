# ETL for FactCustomerRFM to PostgreSQL

import pandas as pd
from sqlalchemy import create_engine, text
import numpy as np
from datetime import datetime

#Database Configuration
DB_USER = "postgres"
DB_PASS = "1234"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "online_retail_dw"
SCHEMA   = "public"    

CSV_PATH = r"C:\Users\maanm\OneDrive - USN\USN 3 året\BID3000\Hjemme eksamen\Eksamen codes\Online reatail.csv"

#Connecting to PostgreSQL
engine = create_engine(
    f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
    execution_options={"isolation_level": "AUTOCOMMIT"},
)
print(f"Connected to PostgreSQL database: {DB_NAME}")

#Reading CSV 
print("Reading CSV file...")
df = pd.read_csv(CSV_PATH, sep=None, engine="python", encoding="ISO-8859-1")
df.columns = [c.strip().replace(" ", "") for c in df.columns]
print(f"CSV loaded with {len(df)} rows and {len(df.columns)} columns")


#Cleaning & preparing data
print("Cleaning data for RFM computation...")

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce").astype("Int64")
df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce").fillna(0).astype(int)
df["UnitPrice"] = pd.to_numeric(df["Price"], errors="coerce").fillna(0).astype(float)
df["Revenue"] = df["Quantity"] * df["UnitPrice"]

df = df.dropna(subset=["CustomerID", "InvoiceDate"])

print(f"Valid transactions: {len(df)}")

#Calculate RFM metrics
print("Calculating RFM metrics...")

#Reference date = one day after last InvoiceDate
snapshot_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

rfm = (
    df.groupby("CustomerID")
    .agg({
        "InvoiceDate": lambda x: (snapshot_date - x.max()).days,  
        "Invoice": "nunique",                                     
        "Revenue": "sum"                                          
    })
    .reset_index()
)

rfm.columns = ["CustomerKey", "Recency", "Frequency", "Monetary"]

#Segment customers
def rfm_segment(row):
    if row["Recency"] <= rfm["Recency"].quantile(0.25) and row["Monetary"] >= rfm["Monetary"].quantile(0.75):
        return "Gold"
    elif row["Recency"] <= rfm["Recency"].quantile(0.50) and row["Monetary"] >= rfm["Monetary"].quantile(0.50):
        return "Silver"
    else:
        return "Bronze"

rfm["Segment"] = rfm.apply(rfm_segment, axis=1)

print("Segmentation completed:")
print(rfm["Segment"].value_counts())

#Map GeographyKey and DateKey from Dimensions
print("Loading Geography & Date dimension mappings...")

with engine.begin() as con:
    geo_rows = con.execute(text(f"SELECT GeographyKey, Country FROM {SCHEMA}.dimgeography")).fetchall()
    geography_map = {str(r[1]).strip(): int(r[0]) for r in geo_rows}
    date_rows = con.execute(text(f"SELECT MAX(DateKey) FROM {SCHEMA}.dimdate")).fetchone()

latest_datekey = int(date_rows[0]) if date_rows and date_rows[0] is not None else 0
default_geo_key = list(geography_map.values())[0] if geography_map else 0

rfm["DateKey"] = latest_datekey
rfm["GeographyKey"] = default_geo_key  

print(f"Using DateKey={latest_datekey}, GeographyKey={default_geo_key}")

#Create FactCustomerRFM table if needed
with engine.begin() as con:
    con.execute(text(f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.factcustomerrfm (
            RFMKey SERIAL PRIMARY KEY,
            CustomerKey INT REFERENCES {SCHEMA}.dimcustomer(CustomerKey),
            GeographyKey INT REFERENCES {SCHEMA}.dimgeography(GeographyKey),
            DateKey INT REFERENCES {SCHEMA}.dimdate(DateKey),
            Recency INT,
            Frequency INT,
            Monetary NUMERIC(12,2),
            Segment VARCHAR(20)
        );
    """))
print("Table factcustomerrfm ready")

#Insert into FactCustomerRFM
print("Inserting rows into FactCustomerRFM...")

rows = rfm.to_dict(orient="records")
insert_sql = text(f"""
    INSERT INTO {SCHEMA}.factcustomerrfm
    (CustomerKey, GeographyKey, DateKey, Recency, Frequency, Monetary, Segment)
    VALUES
    (:CustomerKey, :GeographyKey, :DateKey, :Recency, :Frequency, :Monetary, :Segment)
    ON CONFLICT DO NOTHING;
""")

with engine.begin() as con:
    con.execute(insert_sql, rows)

print(f"Inserted {len(rfm)} RFM records successfully")

#Verify record count
with engine.connect() as con:
    count = con.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.factcustomerrfm;")).scalar()
    print(f"PostgreSQL now has {count} rows in factcustomerrfm")

print("ETL process for FactCustomerRFM completed successfully!")
