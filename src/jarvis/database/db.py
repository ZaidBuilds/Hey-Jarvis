import sqlite3

con = sqlite3.connect("data/database/jarvis.db")
cursor = con.cursor()

# Create all required tables if they don't exist
cursor.execute("""
    CREATE TABLE IF NOT EXISTS sys_command (
        id INTEGER PRIMARY KEY,
        name VARCHAR(100),
        path VARCHAR(1000)
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS web_command (
        id INTEGER PRIMARY KEY,
        name VARCHAR(100),
        url VARCHAR(1000)
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY,
        name VARCHAR(200),
        mobile_no VARCHAR(255),
        email VARCHAR(255),
        address VARCHAR(255)
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS info (
        name VARCHAR(100),
        designation VARCHAR(50),
        mobileno VARCHAR(40),
        email VARCHAR(200),
        city VARCHAR(300)
    )
""")

# Performance optimization: indices for fast lookups by name
cursor.execute("CREATE INDEX IF NOT EXISTS idx_sys_command_name ON sys_command(name)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_web_command_name ON web_command(name)")

con.commit()
print("✅ Database tables ready!")
con.close()
