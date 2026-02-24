import sqlite3
from engine.config import DB_NAME

def create_connection():
    return sqlite3.connect(DB_NAME)
