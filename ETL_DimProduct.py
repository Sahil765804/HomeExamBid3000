# ================================================================
# BID3000 - Online Retail II (UCI)
# ETL for FactSales → PostgreSQL
# ================================================================

import pandas as pd
from sqlalchemy import create_engine, text
import numpy as np

# ---------------------------------------------------------------
# 1️⃣ Database Configuration
# ---------------------------------------------------------------
DB_USER = "postgres"       # pgAdmin username
DB_PASS = "1234"           # pgAdmin password
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "online_retail_dw"   # database name (ikke skjema)
SCHEMA   = "public"            # ⬅️ bytt til "online_retail_dw" hvis dims/tabeller ligger der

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
# 3️⃣ Read CSV Safely
# ---------------------------------------------------------------
print("📥 Reading CSV file...")
df = pd.read_csv(CSV_PATH, sep=None, engine="python", encoding="ISO-8859-1")
# Normaliser kolonnenavn (fjern mellomrom)
df.columns = [c.strip().replace(" ", "") for c in df.columns]
print(f"✅ CSV loaded with {len(df)} rows and {len(df.columns)} columns")
# Forventede kolonner etter normalisering:
# Invoice, StockCode, Description, Quantity, InvoiceDate, Price, CustomerID, Country

# ---------------------------------------------------------------
# 4️⃣ Validate required columns
# ---------------------------------------------------------------
required = {"Invoice", "StockCode", "Quantity", "InvoiceDate", "Price", "CustomerID", "Country"}
missing = required - set(df.columns)
if missing:
    raise ValueError(f"❌ Missing required columns in CSV: {missing}")

# ---------------------------------------------------------------
# 5️⃣ Clean & prepare base fields
# ---------------------------------------------------------------
print("🧹 Cleaning base fields...")

# Typer og trimming
df["Invoice"]    = df["Invoice"].astype(str).str.strip()
df["StockCode"]  = df["StockCode"].astype(str).str.strip()
df["Country"]    = df["Country"].astype(str).str.strip()
df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce").astype("Int64")

# Quantity og Price
df["Quantity"]   = pd.to_numeric(df["Quantity"], errors="coerce").fillna(0).astype(int)
df["UnitPrice"]  = pd.to_numeric(df["Price"], errors="coerce")
df.drop(columns=["Price"], inplace=True)

# Dato
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df = df.dropna(subset=["InvoiceDate"])  # dropp rader uten gyldig dato

# Kalkuler Revenue
df["Revenue"] = (df["Quantity"] * df["UnitPrice"]).astype(float)

# Konstruer DateKey (YYYYMMDD) for join mot DimDate
df["DateKey"] = df["InvoiceDate"].dt.strftime("%Y%m%d").astype(int)

# ---------------------------------------------------------------
# 6️⃣ Load dimension lookups from DB
# ---------------------------------------------------------------
print("📚 Loading dimension keys from database...")

with engine.begin() as con:
    # DimCustomer: antagelse: CustomerKey = CustomerID (vanlig i denne oppgaven)
    cust_rows = con.execute(text(f"SELECT CustomerKey FROM {SCHEMA}.dimcustomer")).fetchall()
    customer_keys = set([r[0] for r in cust_rows])

    # DimProduct: map StockCode -> ProductKey
    prod_rows = con.execute(text(f"SELECT ProductKey, StockCode FROM {SCHEMA}.dimproduct")).fetchall()
    product_map = {str(r[1]).strip(): int(r[0]) for r in prod_rows}

    # DimDate: map DateKey -> DateKey (eksisterer allerede)
    date_rows = con.execute(text(f"SELECT DateKey FROM {SCHEMA}.dimdate")).fetchall()
    date_keys = set([int(r[0]) for r in date_rows])

    # DimGeography: map Country -> GeographyKey
    geo_rows = con.execute(text(f"SELECT GeographyKey, Country FROM {SCHEMA}.dimgeography")).fetchall()
    geography_map = {str(r[1]).strip(): int(r[0]) for r in geo_rows}

print(f"👥 DimCustomer keys loaded: {len(customer_keys)}")
print(f"📦 DimProduct map entries : {len(product_map)}")
print(f"📅 DimDate keys loaded    : {len(date_keys)}")
print(f"🗺️  DimGeography entries  : {len(geography_map)}")

# ---------------------------------------------------------------
# 7️⃣ Map foreign keys
# ---------------------------------------------------------------
print("🗝️ Mapping foreign keys...")

# CustomerKey (direkte fra CustomerID hvis finnes i dim)
df["CustomerKey"] = df["CustomerID"].astype("Int64")

# ProductKey via StockCode
df["ProductKey"] = df["StockCode"].map(product_map)

# GeographyKey via Country
df["GeographyKey"] = df["Country"].map(geography_map)

# Valider at nøkler finnes
before = len(df)

missing_customer = df["CustomerKey"].isna() | (~df["CustomerKey"].astype("Int64").isin(pd.Series(list(customer_keys), dtype="Int64")))
missing_product  = df["ProductKey"].isna()
missing_date     = ~df["DateKey"].isin(date_keys)
missing_geo      = df["GeographyKey"].isna()

df_invalid = df[missing_customer | missing_product | missing_date | missing_geo].copy()
df_valid   = df[~(missing_customer | missing_product | missing_date | missing_geo)].copy()

print(f"🧪 Total rows: {before}")
print(f"✅ Valid rows for insert: {len(df_valid)}")
print(f"⚠️  Dropped rows (missing FK): {len(df_invalid)}")

if len(df_invalid) > 0:
    # Oppgi noen årsaker
    print("🔎 Missing breakdown:")
    print(f"  - Missing CustomerKey : {missing_customer.sum()}")
    print(f"  - Missing ProductKey  : {missing_product.sum()}")
    print(f"  - Missing DateKey     : {missing_date.sum()}")
    print(f"  - Missing GeographyKey: {missing_geo.sum()}")

# ---------------------------------------------------------------
# 8️⃣ Prepare FactSales payload
# ---------------------------------------------------------------
print("📦 Preparing FactSales rows...")

facts = df_valid[[
    "Invoice", "CustomerKey", "ProductKey", "DateKey", "GeographyKey",
    "Quantity", "UnitPrice", "Revenue"
]].copy()

facts.rename(columns={
    "Invoice": "InvoiceNr"
}, inplace=True)

# Sikre riktige typer
facts["InvoiceNr"]   = facts["InvoiceNr"].astype(str)
facts["CustomerKey"] = facts["CustomerKey"].astype(int)
facts["ProductKey"]  = facts["ProductKey"].astype(int)
facts["DateKey"]     = facts["DateKey"].astype(int)
facts["GeographyKey"]= facts["GeographyKey"].astype(int)
facts["Quantity"]    = facts["Quantity"].astype(int)
facts["UnitPrice"]   = facts["UnitPrice"].astype(float)
facts["Revenue"]     = facts["Revenue"].astype(float)

# ---------------------------------------------------------------
# 9️⃣ Create FactSales table if needed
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
# 🔟 Insert rows in batches
# ---------------------------------------------------------------
print("⬆️ Inserting rows into factsales...")

BATCH_SIZE = 5000
rows = facts.to_dict(orient="records")
total = len(rows)
inserted = 0

insert_sql = text(f"""
    INSERT INTO {SCHEMA}.factsales
    (InvoiceNr, CustomerKey, ProductKey, DateKey, GeographyKey, Quantity, UnitPrice, Revenue)
    VALUES
    (:InvoiceNr, :CustomerKey, :ProductKey, :DateKey, :GeographyKey, :Quantity, :UnitPrice, :Revenue)
""")

with engine.begin() as con:
    for i in range(0, total, BATCH_SIZE):
        chunk = rows[i:i+BATCH_SIZE]
        con.execute(insert_sql, chunk)
        inserted += len(chunk)
        print(f"   → Inserted {inserted}/{total}")

print(f"✅ Inserted {inserted} FactSales rows successfully")

# ---------------------------------------------------------------
# 1️⃣1️⃣ Verify counts
# ---------------------------------------------------------------
with engine.connect() as con:
    cnt = con.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.factsales")).scalar()
    print(f"📊 PostgreSQL now has {cnt} rows in factsales")

print("🎉 ETL process for FactSales completed successfully!")
