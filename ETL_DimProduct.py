# ================================================================
# BID3000 - Online Retail II (UCI)
# ETL for DimProduct → PostgreSQL
# ================================================================

import pandas as pd
from sqlalchemy import create_engine, text
import numpy as np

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
# 3️⃣ Read CSV File
# ---------------------------------------------------------------
print("📥 Reading CSV file...")
df = pd.read_csv(CSV_PATH, sep=None, engine="python", encoding="ISO-8859-1")
df.columns = [c.strip().replace(" ", "") for c in df.columns]
print(f"✅ CSV loaded with {len(df)} rows and {len(df.columns)} columns")

# ---------------------------------------------------------------
# 4️⃣ Validate and Clean Data
# ---------------------------------------------------------------
print("🧹 Cleaning product data...")

if "StockCode" not in df.columns or "Description" not in df.columns:
    raise ValueError("❌ Missing required columns 'StockCode' or 'Description' in CSV.")

df["StockCode"] = df["StockCode"].astype(str).str.strip()
df["Description"] = df["Description"].fillna("Unknown Product").astype(str).str.strip()

# ---------------------------------------------------------------
# 5️⃣ Create Unique DimProduct Table
# ---------------------------------------------------------------
dim_product = df[["StockCode", "Description"]].drop_duplicates().reset_index(drop=True)

# ---------------------------------------------------------------
# 6️⃣ Derive Product Category
# ---------------------------------------------------------------
def derive_category(desc: str) -> str:
    desc = desc.lower()
    if any(word in desc for word in ["bag", "wallet", "purse"]):
        return "Accessories"
    elif any(word in desc for word in ["mug", "cup", "plate", "bowl", "glass"]):
        return "Houseware"
    elif any(word in desc for word in ["toy", "game", "puzzle"]):
        return "Toys"
    elif any(word in desc for word in ["candle", "lamp", "light"]):
        return "Home Decor"
    elif any(word in desc for word in ["christmas", "xmas", "tree", "ornament"]):
        return "Seasonal"
    else:
        return "General"

dim_product["Category"] = dim_product["Description"].apply(derive_category)

# ---------------------------------------------------------------
# 7️⃣ Add Surrogate Key
# ---------------------------------------------------------------
dim_product["ProductKey"] = range(1, len(dim_product) + 1)

print(f"🧱 Prepared DimProduct with {len(dim_product)} unique products")

# ---------------------------------------------------------------
# 8️⃣ Create Table in PostgreSQL
# ---------------------------------------------------------------
with engine.begin() as con:
    con.execute(text(f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.dimproduct (
            ProductKey INT PRIMARY KEY,
            StockCode VARCHAR(20),
            Description TEXT,
            Category VARCHAR(50)
        );
    """))
print("📁 Table dimproduct ready in PostgreSQL")

# ---------------------------------------------------------------
# 9️⃣ Insert or Update Records
# ---------------------------------------------------------------
insert_sql = text(f"""
    INSERT INTO {SCHEMA}.dimproduct (ProductKey, StockCode, Description, Category)
    VALUES (:ProductKey, :StockCode, :Description, :Category)
    ON CONFLICT (ProductKey)
    DO UPDATE SET
        StockCode = EXCLUDED.StockCode,
        Description = EXCLUDED.Description,
        Category = EXCLUDED.Category;
""")

with engine.begin() as con:
    con.execute(insert_sql, dim_product.to_dict(orient="records"))

print(f"✅ Transferred {len(dim_product)} records to DimProduct successfully")

# ---------------------------------------------------------------
# 🔍 Verify in Database
# ---------------------------------------------------------------
with engine.connect() as con:
    count = con.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.dimproduct;")).scalar()
    print(f"📊 PostgreSQL now has {count} rows in dimproduct")

print("🎉 ETL process for DimProduct completed successfully!")
