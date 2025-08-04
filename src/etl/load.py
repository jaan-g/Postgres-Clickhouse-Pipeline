import logging
from .extract import extract_table

def upsert_dimensions(ch_client, advs, camps):
    """
    Upserts dimension data using a provided ClickHouse client.
    """
    adv_cols, adv_rows = advs
    camp_cols, camp_rows = camps

    try:
        if adv_rows:
            ch_client.insert("ads.advertiser_dim", adv_rows, column_names=adv_cols)
        if camp_rows:
            ch_client.insert("ads.campaign_dim", camp_rows, column_names=camp_cols)
    except Exception as e:
        logging.error(f"Failed to upsert dimensions: {e}", exc_info=True)
        raise

def load_raw(pg_conn, ch_client, table_name: str) -> int:
    """
    Extracts new raw data from PostgreSQL and loads it into ClickHouse
    using provided database connections.
    """
    from .transform import get_watermark # Local import to avoid circular dependency    
    try:        
        last_loaded = get_watermark(ch_client, f"ads.raw_{table_name}")        
        cols, rows = extract_table(pg_conn, table_name, last_loaded)

        if not rows:
            return 0
        
        ch_client.insert(f"ads.raw_{table_name}", rows, column_names=cols)
        return len(rows)
    except Exception as e:
        logging.error(f"Failed to load raw data for table '{table_name}': {e}", exc_info=True)
        raise

def build_fact_events_incrementally(ch_client):
    """
    Incrementally builds the fact_events table using a provided ClickHouse client.
    """
    from .transform import get_watermark # Local import to avoid circular dependency

    try:
        # Get the watermark from the *target* fact table
        last_event_time = get_watermark(ch_client, "ads.fact_events")
        # ClickHouse requires timestamps in 'YYYY-MM-DD HH:MI:SS' format for string comparison
        last_event_str = last_event_time.strftime('%Y-%m-%d %H:%M:%S')

        # This logic assumes a dictionary or a JOIN can resolve advertiser_id.
        # A Materialized View is often a better pattern in ClickHouse itself.
        
        for event_type in ['impression', 'click']:
            query = f"""
                INSERT INTO ads.fact_events (event_date, event_time, campaign_id, advertiser_id, event_type)
                SELECT
                    toDate(raw.created_at),
                    raw.created_at,
                    raw.campaign_id,
                    dim.advertiser_id,
                    '{event_type}'
                FROM ads.raw_{event_type}s AS raw
                LEFT JOIN ads.campaign_dim AS dim ON raw.campaign_id = dim.id
                WHERE raw.created_at > toDateTime('{last_event_str}')
            """
            ch_client.command(query)
    except Exception as e:
        logging.error(f"Failed to build fact events: {e}", exc_info=True)
        raise