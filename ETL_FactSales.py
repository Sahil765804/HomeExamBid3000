# ================================================================
# BID3000 - Online Retail II (UCI)
# ETL for FactSales → PostgreSQL (online_retail_dw)
# ================================================================

import pandas as pd
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------
# 1️⃣ Database Configuration
# ---------------------------------------------------------------
DB_USER = "postgres"
DB_PASS = "1234"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "online_retail_dw"
SCHEMA   = "public"

CSV_PATH = r"C:\Users\maanm\OneDrive - USN\USN 3 året\BID3000\Hjemme eksamen\Eksamen codes\Online reatail.csv"

# ---------------------------------------------------------------
# 2️⃣ Connect to PostgreSQL
# ---------------------------------------------------------------
engine = create_engine(
    f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
    execution_options={"isolation_level": "AUTOCOMMIT"},
)
print(f"✅ Connected to PostgreSQL database: {DB_NAME}")

# ---------------------------------------------------------------
# 3️⃣ Read CSV safely (semicolon-separated!)
# ---------------------------------------------------------------
print("📥 Reading CSV file...")
df = pd.read_csv(CSV_PATH, sep=";", encoding="ISO-8859-1")
df.columns = [c.strip().replace(" ", "").replace("Invoice", "InvoiceNr") for c in df.columns]
print(f"✅ CSV loaded with {len(df)} rows and {len(df.columns)} columns")

# ---------------------------------------------------------------
# 4️⃣ Validate required columns
# ---------------------------------------------------------------
required_cols = ["InvoiceNr", "StockCode", "Quantity", "InvoiceDate", "Price", "CustomerID", "Country"]
for col in required_cols:
    if col not in df.columns:
        raise ValueError(f"❌ Missing required column: {col}")

# ---------------------------------------------------------------
# 5️⃣ Clean and prepare data
# ---------------------------------------------------------------
print("🧹 Cleaning data...")

df = df.dropna(subset=["InvoiceNr", "StockCode", "CustomerID", "Country"])
df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce").fillna(0).astype(int)
df["Price"] = pd.to_numeric(df["Price"], errors="coerce").fillna(0.0)
df = df[df["Quantity"] > 0]
df["Revenue"] = (df["Quantity"] * df["Price"]).round(2)

# Clean dates
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce", dayfirst=True)
df = df.dropna(subset=["InvoiceDate"])
df["DateKey"] = df["InvoiceDate"].dt.strftime("%Y%m%d").astype(int)

# ---------------------------------------------------------------
# 6️⃣ Load Dimension Tables for Key Mapping
# ---------------------------------------------------------------
print("🔑 Loading dimension tables...")

dim_customer = pd.read_sql(f"SELECT CustomerKey, Country FROM {SCHEMA}.dimcustomer", engine)
dim_product = pd.read_sql(f"SELECT ProductKey, StockCode FROM {SCHEMA}.dimproduct", engine)
dim_date = pd.read_sql(f"SELECT DateKey FROM {SCHEMA}.dimdate", engine)
dim_geo = pd.read_sql(f"SELECT GeographyKey, Country FROM {SCHEMA}.dimgeography", engine)

# ---------------------------------------------------------------
# 7️⃣ Map surrogate keys
# ---------------------------------------------------------------
df["CustomerKey"] = pd.to_numeric(df["CustomerID"], errors="coerce").astype("Int64")
df = df.merge(dim_product, on="StockCode", how="left")
df = df.merge(dim_geo, on="Country", how="left")

# Keep relevant columns
fact_sales = df[[
    "InvoiceNr", "CustomerKey", "ProductKey", "DateKey",
    "GeographyKey", "Quantity", "Price", "Revenue"
]].dropna(subset=["CustomerKey", "ProductKey", "GeographyKey"])

print(f"🧱 Prepared FactSales with {len(fact_sales)} valid records")

# ---------------------------------------------------------------
# 8️⃣ Create FactSales table if not exists
# ---------------------------------------------------------------
with engine.begin() as con:
    con.execute(text(f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.factsales (
            SalesKey SERIAL PRIMARY KEY,
            InvoiceNr VARCHAR(20),
            CustomerKey INT REFERENCES {SCHEMA}.dimcustomer(CustomerKey),
            ProductKey INT REFERENCES {SCHEMA}.dimproduct(ProductKey),
            DateKey INT REFERENCES {SCHEMA}.dimdate(DateKey),
            GeographyKey INT REFERENCES {SCHEMA}.dimgeography(GeographyKey),
            Quantity INT,
            UnitPrice NUMERIC(10,2),
            Revenue NUMERIC(12,2)
        );
    """))
print("📁 Table factsales ready")

# ---------------------------------------------------------------
# 9️⃣ Insert data
# ---------------------------------------------------------------
print("🚀 Inserting FactSales records...")
with engine.begin() as con:
    for _, row in fact_sales.iterrows():
        con.execute(
            text(f"""
                INSERT INTO {SCHEMA}.factsales
                (InvoiceNr, CustomerKey, ProductKey, DateKey, GeographyKey, Quantity, UnitPrice, Revenue)
                VALUES (:InvoiceNr, :CustomerKey, :ProductKey, :DateKey, :GeographyKey, :Quantity, :UnitPrice, :Revenue);
            """),
            {
                "InvoiceNr": str(row["InvoiceNr"]),
                "CustomerKey": int(row["CustomerKey"]),
                "ProductKey": int(row["ProductKey"]),
                "DateKey": int(row["DateKey"]),
                "GeographyKey": int(row["GeographyKey"]),
                "Quantity": int(row["Quantity"]),
                "UnitPrice": float(row["Price"]),
                "Revenue": float(row["Revenue"])
            }
        )

print(f"✅ Successfully inserted {len(fact_sales)} FactSales records")

# ---------------------------------------------------------------
# 🔎 Verification
# ---------------------------------------------------------------
with engine.connect() as con:
    count = con.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.factsales;")).scalar()
    print(f"📊 PostgreSQL now has {count} rows in factsales")

print("🎉 ETL process for FactSales completed successfully!")
