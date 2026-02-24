import pymysql

MYSQL_USER = "root"
MYSQL_PASSWORD = "Iammayukh@123"
MYSQL_HOST = "localhost"   # if this fails, try "127.0.0.1"
MYSQL_PORT = 3306

try:
    conn = pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        port=MYSQL_PORT
    )

    with conn.cursor() as cur:
        cur.execute("CREATE DATABASE IF NOT EXISTS analytics_demo;")

    conn.commit()
    conn.close()

    print("✅ Database 'analytics_demo' is ready")

except Exception as e:
    print("❌ Error creating database:")
    print(e)