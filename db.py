# db.py
import mysql.connector
from mysql.connector import pooling
import os

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "mealuser"),
    "password": os.getenv("DB_PASS", "Meal@12345"),
    "database": os.getenv("DB_NAME", "MealGenieAI"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "autocommit": True,
    "use_pure": True
}

_pool = None

def init_pool(pool_size=8):
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="mealgenie_pool",
            pool_size=pool_size,
            pool_reset_session=True,
            **DB_CONFIG
        )
    return _pool

def get_connection(pool_size=8):
    try:
        pool = init_pool(pool_size=pool_size)
        return pool.get_connection()
    except mysql.connector.Error as e:
        raise RuntimeError(f"Could not connect to DB: {e}")