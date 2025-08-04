from datetime import datetime
import logging

def get_watermark(clickhouse_client, table_name: str) -> datetime:
    """Retrieve the max(created_at) or max(updated_at) from a ClickHouse table."""
   
    # Determine the correct timestamp column based on table name
    if 'fact_events' in table_name:
        timestamp_col = 'event_time'
    elif 'dim' in table_name:
        timestamp_col = 'updated_at'
    else:
        timestamp_col = 'created_at'
    
    query = f"SELECT max({timestamp_col}) FROM {table_name}"
    try:
        result = clickhouse_client.query(query)
        
        # res.result_rows is a list of tuples, e.g., [(datetime.datetime(...),)]
        # or [(None,)] if the table is empty.
        if result.result_rows and result.result_rows[0][0] is not None:
            watermark = result.result_rows[0][0]
            logging.info(f"Found watermark: {watermark}")
            return watermark
        
    except Exception as e:
        logging.warning(f"Could not retrieve watermark for {table_name}: {e}. Defaulting to initial date.")

    # Return a very old date if the table is empty or an error occurred.
    logging.info("No watermark found. Defaulting to 1970-01-01.")
    return datetime(1970, 1, 1)