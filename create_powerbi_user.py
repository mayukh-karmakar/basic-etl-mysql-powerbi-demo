import pymysql

# Use the SAME root credentials that worked in your Python scripts
ROOT_USER = "root"
ROOT_PASSWORD = "Iammayukh@123"   # <-- put your real password here
HOST = "localhost"                     # if this fails later, Power BI will use 127.0.0.1
PORT = 3306

# New Power BI user (you can change password if you want)
PBI_USER = "pbi_user"
PBI_PASSWORD = "PbiDemo@123"  # easy temp password for this project

try:
    conn = pymysql.connect(
        host=HOST,
        user=ROOT_USER,
        password=ROOT_PASSWORD,
        port=PORT
    )

    with conn.cursor() as cur:
        # Create user for localhost and 127.0.0.1 (to avoid hostname mismatch issues)
        cur.execute(f"""
            CREATE USER IF NOT EXISTS '{PBI_USER}'@'localhost'
            IDENTIFIED WITH mysql_native_password BY '{PBI_PASSWORD}';
        """)
        cur.execute(f"""
            CREATE USER IF NOT EXISTS '{PBI_USER}'@'127.0.0.1'
            IDENTIFIED WITH mysql_native_password BY '{PBI_PASSWORD}';
        """)

        # Give read access to your project database
        cur.execute(f"GRANT SELECT ON analytics_demo.* TO '{PBI_USER}'@'localhost';")
        cur.execute(f"GRANT SELECT ON analytics_demo.* TO '{PBI_USER}'@'127.0.0.1';")

        cur.execute("FLUSH PRIVILEGES;")

    conn.commit()
    conn.close()

    print("✅ Power BI user created")
    print(f"Username: {PBI_USER}")
    print(f"Password: {PBI_PASSWORD}")

except Exception as e:
    print("❌ Error creating Power BI user:")
    print(e)