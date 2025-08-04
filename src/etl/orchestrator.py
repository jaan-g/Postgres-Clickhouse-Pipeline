import logging
import pathlib
from .clients import get_postgres_connection, get_clickhouse_client
from .extract import extract_updated_dimensions
from .transform import get_watermark
from .load import upsert_dimensions, load_raw, build_fact_events_incrementally


def generate_clickhouse_schema(ch_client):
    """
    Reads the schema.sql file and executes CREATE TABLE statements
    to ensure all required tables exist in ClickHouse.
    """

    # Build a path relative to the current file
    script_path = pathlib.Path(__file__).parent
    schema_file = script_path / "assets" / "clickhouse_schema.sql"
    logging.info("Ensuring ClickHouse schema exists...")
    with open(schema_file, 'r') as f:
        # Split the file into individual SQL statements
        sql_statements = f.read().split(';')
    
    for statement in sql_statements:
        # Execute each statement, ignoring any empty strings from the split
        if statement.strip():
            ch_client.command(statement)
    
    logging.info("ClickHouse schema is up to date.")


def run():
    """Main ETL orchestration function with efficient connection management."""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logging.info("=== ETL run started ===")

    pg_conn = None
    try:
        pg_conn = get_postgres_connection()
        ch_client = get_clickhouse_client()


        generate_clickhouse_schema(ch_client)

        last_adv = get_watermark(ch_client, 'ads.advertiser_dim')
        last_camp = get_watermark(ch_client, 'ads.campaign_dim')
        advs, camps = extract_updated_dimensions(pg_conn, last_adv, last_camp)
        
        upsert_dimensions(ch_client, advs, camps)
        logging.info(f"Dimensions upserted: {len(advs[1])} advertisers, {len(camps[1])} campaigns.")

        for tbl in ["impressions", "clicks"]:
            count = load_raw(pg_conn, ch_client, tbl)
            logging.info(f"Loaded {count} rows into raw_{tbl}")

        build_fact_events_incrementally(ch_client)
        logging.info("Fact events built incrementally.")

    except Exception as e:
        logging.critical(f"ETL run failed due to a critical error: {e}", exc_info=True)
    finally:        
        if pg_conn:
            pg_conn.close()
            logging.info("PostgreSQL connection closed.")

    logging.info("=== ETL run completed ===")