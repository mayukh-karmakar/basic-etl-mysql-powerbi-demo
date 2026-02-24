import os
from urllib.parse import quote_plus

import pandas as pd
import requests
from sqlalchemy import create_engine, text

# =====================================
# 1) SETTINGS (CHANGE THESE)
# =====================================
MYSQL_USER = "root"
MYSQL_PASSWORD = "Iammayukh@123"  # <-- CHANGE THIS
MYSQL_HOST = "localhost"
MYSQL_PORT = "3306"
MYSQL_DB = "analytics_demo"

DATA_URL = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/tips.csv"
DATA_DIR = "data"
CSV_PATH = os.path.join(DATA_DIR, "tips.csv")

os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = (
    f"mysql+pymysql://{MYSQL_USER}:{quote_plus(MYSQL_PASSWORD)}@"
    f"{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
)

def download_csv():
    print("Downloading CSV...")
    r = requests.get(DATA_URL, timeout=30)
    r.raise_for_status()
    with open(CSV_PATH, "wb") as f:
        f.write(r.content)
    print(f"Saved file to {CSV_PATH}")

def extract():
    download_csv()
    df = pd.read_csv(CSV_PATH)
    print(f"Rows downloaded: {len(df)}")
    return df

def transform(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip().lower() for c in df.columns]

    for col in ["sex", "smoker", "day", "time"]:
        df[col] = df[col].astype(str).str.strip().str.title()

    df = df[df["total_bill"] > 0].copy()
    df = df[df["tip"] >= 0].copy()
    df["size"] = df["size"].astype(int)

    df["tip_pct"] = ((df["tip"] / df["total_bill"]) * 100).round(2)
    df.insert(0, "row_id", range(1, len(df) + 1))

    print("Transform completed.")
    print(df.head())
    return df

def create_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS fact_tips;"))
        conn.execute(text("DROP TABLE IF EXISTS dim_customer;"))
        conn.execute(text("DROP TABLE IF EXISTS dim_visit;"))
        conn.execute(text("DROP TABLE IF EXISTS tips_staging;"))

        conn.execute(text("""
            CREATE TABLE dim_customer (
                customer_key INT AUTO_INCREMENT PRIMARY KEY,
                sex VARCHAR(20) NOT NULL,
                smoker VARCHAR(20) NOT NULL,
                UNIQUE KEY uk_customer (sex, smoker)
            );
        """))

        conn.execute(text("""
            CREATE TABLE dim_visit (
                visit_key INT AUTO_INCREMENT PRIMARY KEY,
                day VARCHAR(20) NOT NULL,
                time VARCHAR(20) NOT NULL,
                UNIQUE KEY uk_visit (day, time)
            );
        """))

        conn.execute(text("""
            CREATE TABLE fact_tips (
                tip_id INT PRIMARY KEY,
                customer_key INT NOT NULL,
                visit_key INT NOT NULL,
                total_bill DECIMAL(10,2) NOT NULL,
                tip DECIMAL(10,2) NOT NULL,
                tip_pct DECIMAL(10,2) NOT NULL,
                party_size INT NOT NULL,
                CONSTRAINT fk_fact_customer FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
                CONSTRAINT fk_fact_visit FOREIGN KEY (visit_key) REFERENCES dim_visit(visit_key)
            );
        """))

    print("Tables created.")

def load_staging(df: pd.DataFrame, engine):
    df.to_sql("tips_staging", con=engine, if_exists="replace", index=False)
    print("Loaded table: tips_staging")

def load_normalized_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO dim_customer (sex, smoker)
            SELECT DISTINCT sex, smoker
            FROM tips_staging
            ORDER BY sex, smoker;
        """))

        conn.execute(text("""
            INSERT INTO dim_visit (day, time)
            SELECT DISTINCT day, time
            FROM tips_staging
            ORDER BY day, time;
        """))

        conn.execute(text("""
            INSERT INTO fact_tips (
                tip_id, customer_key, visit_key, total_bill, tip, tip_pct, party_size
            )
            SELECT
                s.row_id,
                c.customer_key,
                v.visit_key,
                ROUND(s.total_bill, 2),
                ROUND(s.tip, 2),
                ROUND(s.tip_pct, 2),
                s.size
            FROM tips_staging s
            JOIN dim_customer c
              ON s.sex = c.sex AND s.smoker = c.smoker
            JOIN dim_visit v
              ON s.day = v.day AND s.time = v.time;
        """))

    print("Normalized tables loaded.")

def validate(engine):
    queries = [
        ("tips_staging rows", "SELECT COUNT(*) FROM tips_staging"),
        ("dim_customer rows", "SELECT COUNT(*) FROM dim_customer"),
        ("dim_visit rows", "SELECT COUNT(*) FROM dim_visit"),
        ("fact_tips rows", "SELECT COUNT(*) FROM fact_tips"),
        ("total sales", "SELECT ROUND(SUM(total_bill), 2) FROM fact_tips"),
        ("total tips", "SELECT ROUND(SUM(tip), 2) FROM fact_tips"),
        ("avg tip pct", "SELECT ROUND(AVG(tip_pct), 2) FROM fact_tips"),
    ]

    with engine.connect() as conn:
        print("\nValidation results:")
        for label, q in queries:
            value = conn.execute(text(q)).scalar()
            print(f"- {label}: {value}")

def main():
    try:
        print("Starting ETL...")
        engine = create_engine(DATABASE_URL)

        df = extract()
        df = transform(df)

        create_tables(engine)
        load_staging(df, engine)
        load_normalized_tables(engine)
        validate(engine)

        print("\nETL finished successfully ✅")
    except Exception as e:
        print("\n❌ Error happened:")
        print(e)

if __name__ == "__main__":
    main()