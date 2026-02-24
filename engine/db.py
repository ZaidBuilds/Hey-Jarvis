import sqlite3
import os

class DatabaseManager:
    def __init__(self, db_path="jarvis.db"):
        self.db_path = db_path

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def initialize(self):
        with self.get_connection() as con:
            cursor = con.cursor()

            # System Commands
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sys_command(
                    id integer primary key,
                    name VARCHAR(100),
                    path VARCHAR(1000)
                )
            """)

            # Web Commands
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS web_command(
                    id integer primary key,
                    name VARCHAR(100),
                    url VARCHAR(1000)
                )
            """)

            # Contacts
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS contacts(
                    id integer primary key,
                    name VARCHAR(200),
                    mobile_no VARCHAR(255),
                    email VARCHAR(255) NULL,
                    address VARCHAR(255) NULL
                )
            """)

            # Personal Info
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS info(
                    name VARCHAR(100),
                    designation VARCHAR(50),
                    mobileno VARCHAR(40),
                    email VARCHAR(200),
                    city VARCHAR(300)
                )
            """)

            con.commit()

    def execute_query(self, query, params=(), fetch_one=False, fetch_all=False):
        with self.get_connection() as con:
            cursor = con.cursor()
            cursor.execute(query, params)
            if fetch_one:
                return cursor.fetchone()
            if fetch_all:
                return cursor.fetchall()
            con.commit()
            return cursor.lastrowid

# Global instance
db = DatabaseManager()
