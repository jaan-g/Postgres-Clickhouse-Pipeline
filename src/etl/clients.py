import psycopg
import clickhouse_connect
import logging
from etl.config import (
    POSTGRES_DB,
    POSTGRES_PASSWORD,
    POSTGRES_USER,
    POSTGRES_HOST,
    CLICKHOUSE_HOST,
    CLICKHOUSE_PORT,
    CLICKHOUSE_USER,
    CLICKHOUSE_PASSWORD,
    CLICKHOUSE_DB,
)

def get_postgres_connection():
    """Establishes and returns a connection to PostgreSQL."""
    try:
        logging.info("Connecting to Postgres...")
        conn_str = f"host={POSTGRES_HOST} dbname={POSTGRES_DB} user={POSTGRES_USER} password={POSTGRES_PASSWORD}"
        conn = psycopg.connect(conn_str)
        logging.info("Postgres connection established.")
        return conn
    except psycopg.OperationalError as e:
        logging.error(f"Failed to connect to PostgreSQL: {e}")
        raise

def get_clickhouse_client():
    """Establishes a connection to ClickHouse, ensuring the database exists."""
    try:
        logging.info("Connecting to ClickHouse server...")
        client = clickhouse_connect.get_client(
            host=CLICKHOUSE_HOST,
            port=CLICKHOUSE_PORT,
            user=CLICKHOUSE_USER,
            password=CLICKHOUSE_PASSWORD
        )
        client.command(f"CREATE DATABASE IF NOT EXISTS {CLICKHOUSE_DB}")
        client.database = CLICKHOUSE_DB
        logging.info("ClickHouse client established and database is ready.")
        return client
    except Exception as e:
        logging.error(f"Failed to connect to ClickHouse: {e}")
        raise