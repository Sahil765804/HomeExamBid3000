# ================================================================
# BID3000 - Online Retail II (UCI)
# ETL for DimDate → PostgreSQL (online_retail_dw)
# ================================================================

import pandas as pd
from sqlalchemy import create_engine, text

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
if "InvoiceDate" not in df.columns:
    raise ValueError("❌ 'InvoiceDate' column not found in CSV file.")

# ---------------------------------------------------------------
# 5️⃣ Clean and prepare DimDate data
# ---------------------------------------------------------------
print("🧹 Preparing date dimension...")

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df = df.dropna(subset=["InvoiceDate"])

# Extract unique dates
dim_date = (
    df[["InvoiceDate"]]
    .drop_duplicates()
    .rename(columns={"InvoiceDate": "FullDate"})
    .reset_index(drop=True)
)

# Create DateKey in YYYYMMDD format
dim_date["DateKey"] = dim_date["FullDate"].dt.strftime("%Y%m%d").astype(int)
dim_date["Day"] = dim_date["FullDate"].dt.day
dim_date["Month"] = dim_date["FullDate"].dt.month
dim_date["Quarter"] = dim_date["FullDate"].dt.quarter
dim_date["Year"] = dim_date["FullDate"].dt.year

print(f"🧱 Prepared DimDate with {len(dim_date)} unique dates")

# ---------------------------------------------------------------
# 6️⃣ Create table if it doesn’t exist
# ---------------------------------------------------------------
with engine.begin() as con:
    con.execute(text(f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA}.dimdate (
            DateKey INT PRIMARY KEY,
            FullDate DATE,
            Day INT,
            Month INT,
            Quarter INT,
            Year INT
        );
    """))
print("📁 Table dimdate ready")

# ---------------------------------------------------------------
# 7️⃣ Insert or update rows
# ---------------------------------------------------------------
with engine.begin() as con:
    for _, row in dim_date.iterrows():
        con.execute(
            text(f"""
                INSERT INTO {SCHEMA}.dimdate (DateKey, FullDate, Day, Month, Quarter, Year)
                VALUES (:DateKey, :FullDate, :Day, :Month, :Quarter, :Year)
                ON CONFLICT (DateKey)
                DO UPDATE SET 
                    FullDate = EXCLUDED.FullDate,
                    Day = EXCLUDED.Day,
                    Month = EXCLUDED.Month,
                    Quarter = EXCLUDED.Quarter,
                    Year = EXCLUDED.Year;
            """),
            {
                "DateKey": int(row["DateKey"]),
                "FullDate": row["FullDate"].date(),
                "Day": int(row["Day"]),
                "Month": int(row["Month"]),
                "Quarter": int(row["Quarter"]),
                "Year": int(row["Year"]),
            }
        )

print(f"✅ Transferred {len(dim_date)} date records successfully")

# ---------------------------------------------------------------
# 8️⃣ Verify in database
# ---------------------------------------------------------------
with engine.connect() as con:
    count = con.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.dimdate;")).scalar()
    print(f"📊 PostgreSQL now has {count} rows in dimdate")

print("🎉 ETL process for DimDate completed successfully!")
