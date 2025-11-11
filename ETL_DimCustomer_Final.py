# File for transfering DimCustomer to postgres

import pandas as pd
from sqlalchemy import create_engine, text

# Database Configuration
DB_USER = "postgres"       
DB_PASS = "1234"           
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "online_retail_dw"   
SCHEMA   = "public"

CSV_PATH = r"C:\Users\maanm\OneDrive - USN\USN 3 året\BID3000\Hjemme eksamen\Eksamen codes\Online reatail.csv"

#Connecting it to PostgreSQL
engine = create_engine(
    f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
    execution_options={"isolation_level": "AUTOCOMMIT"},
)
print(f"Connected to PostgreSQL database: {DB_NAME}")

# Reading CSV 
print("Reading CSV file...")
df = pd.read_csv(CSV_PATH, sep=None, engine="python", encoding="ISO-8859-1")
df.columns = [c.strip().replace(" ", "") for c in df.columns]
print(f"CSV loaded with {len(df)} rows and {len(df.columns)} columns")

#Confirming required columns
if "CustomerID" not in df.columns:
    raise ValueError("'CustomerID' column not found in CSV file.")
if "Country" not in df.columns:
    raise ValueError("'Country' column not found in CSV file.")

#Cleaning and preparing data
df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce")
df = df.dropna(subset=["CustomerID", "Country"])
df["CustomerKey"] = df["CustomerID"].astype(int)
df["Country"] = df["Country"].astype(str).str.strip()

#Remove duplicates
dim_customer = df[["CustomerKey", "Country"]].drop_duplicates().reset_index(drop=True)
dim_customer["Segment"] = "Unknown"

print(f"Prepared DimCustomer with {len(dim_customer)} unique customers")

#Create table if it does not exist
with engine.begin() as con:
    con.execute(text(f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.dimcustomer (
            CustomerKey INT PRIMARY KEY,
            Country VARCHAR(50),
            Segment VARCHAR(20)
        );
    """))
print("Table dimcustomer ready")

#Insert or update rows
with engine.begin() as con:
    for _, row in dim_customer.iterrows():
        con.execute(
            text(f"""
                INSERT INTO {SCHEMA}.dimcustomer (CustomerKey, Country, Segment)
                VALUES (:CustomerKey, :Country, :Segment)
                ON CONFLICT (CustomerKey)
                DO UPDATE SET Country = EXCLUDED.Country;
            """),
            {
                "CustomerKey": int(row["CustomerKey"]),
                "Country": row["Country"],
                "Segment": row["Segment"]
            }
        )

print(f"Transferred {len(dim_customer)} customer records successfully")

#Verify in database
with engine.connect() as con:
    count = con.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.dimcustomer;")).scalar()
    print(f"PostgreSQL now has {count} rows in dimcustomer")

print("ETL process for DimCustomer completed successfully!")
