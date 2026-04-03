import sqlite3

con = sqlite3.connect("jarvis.db")
cursor = con.cursor()

# Create sys_command table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS sys_command(
        id integer primary key,
        name VARCHAR(100),
        path VARCHAR(1000)
    )
''')

# Create web_command table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS web_command(
        id integer primary key,
        name VARCHAR(100),
        url VARCHAR(1000)
    )
''')

# Create contacts table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS contacts (
        id integer primary key,
        name VARCHAR(200),
        mobile_no VARCHAR(255),
        email VARCHAR(255) NULL,
        address VARCHAR(255) NULL
    )
''')

# Create info table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS info(
        name VARCHAR(100),
        designation VARCHAR(50),
        mobileno VARCHAR(40),
        email VARCHAR(200),
        city VARCHAR(300)
    )
''')

con.commit()
