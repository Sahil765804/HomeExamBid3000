# ================================================================
# BID3000 - Online Retail II (UCI)
# ETL for DimGeography → PostgreSQL (online_retail_dw)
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
DB_NAME = "online_retail_dw"   # your actual database name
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
# 3️⃣ Read CSV Safely
# ---------------------------------------------------------------
print("📥 Reading CSV file...")
df = pd.read_csv(CSV_PATH, sep=None, engine="python", encoding="ISO-8859-1")
df.columns = [c.strip().replace(" ", "") for c in df.columns]
print(f"✅ CSV loaded with {len(df)} rows and {len(df.columns)} columns")

# ---------------------------------------------------------------
# 4️⃣ Validate required columns
# ---------------------------------------------------------------
if "Country" not in df.columns:
    raise ValueError("❌ 'Country' column not found in CSV file.")

# ---------------------------------------------------------------
# 5️⃣ Clean and prepare data
# ---------------------------------------------------------------
print("🧹 Preparing DimGeography data...")

df["Country"] = df["Country"].astype(str).str.strip()
df = df.dropna(subset=["Country"])

# Create unique country list
dim_geo = df[["Country"]].drop_duplicates().reset_index(drop=True)

# Add Region logic (simple classification)
dim_geo["Region"] = np.where(
    dim_geo["Country"].isin([
        "United Kingdom", "Ireland", "France", "Germany", "Spain", 
        "Portugal", "Italy", "Norway", "Sweden", "Denmark", "Finland"
    ]),
    "Europe",
    "Other"
)

# Generate GeographyKey
dim_geo["GeographyKey"] = range(1, len(dim_geo) + 1)

print(f"🧱 Prepared DimGeography with {len(dim_geo)} unique countries")

# ---------------------------------------------------------------
# 6️⃣ Create table if it doesn’t exist
# ---------------------------------------------------------------
with engine.begin() as con:
    con.execute(text(f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.dimgeography (
            GeographyKey INT PRIMARY KEY,
            Country VARCHAR(50),
            Region VARCHAR(50)
        );
    """))
print("📁 Table dimgeography ready")

# ---------------------------------------------------------------
# 7️⃣ Insert or update rows
# ---------------------------------------------------------------
with engine.begin() as con:
    for _, row in dim_geo.iterrows():
        con.execute(
            text(f"""
                INSERT INTO {SCHEMA}.dimgeography (GeographyKey, Country, Region)
                VALUES (:GeographyKey, :Country, :Region)
                ON CONFLICT (GeographyKey)
                DO UPDATE SET 
                    Country = EXCLUDED.Country,
                    Region = EXCLUDED.Region;
            """),
            {
                "GeographyKey": int(row["GeographyKey"]),
                "Country": row["Country"],
                "Region": row["Region"]
            }
        )

print(f"✅ Transferred {len(dim_geo)} geography records successfully")

# ---------------------------------------------------------------
# 8️⃣ Verify in database
# ---------------------------------------------------------------
with engine.connect() as con:
    count = con.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.dimgeography;")).scalar()
    print(f"📊 PostgreSQL now has {count} rows in dimgeography")

print("🎉 ETL process for DimGeography completed successfully!")
