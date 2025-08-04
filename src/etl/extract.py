from datetime import datetime

def extract_table(conn, table_name: str, last_loaded: datetime):
    """Extract rows from a fact table using a provided connection."""
    sql = f"SELECT * FROM {table_name} WHERE created_at > %s ORDER BY created_at"
    with conn.cursor() as cur:
        cur.execute(sql, (last_loaded,))
        rows = cur.fetchall()
        cols = [desc[0] for desc in cur.description]
    return cols, rows

def extract_updated_dimensions(conn, last_loaded_adv: datetime, last_loaded_camp: datetime):
    """Extracts new or updated dimensions using a provided connection."""
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM advertiser WHERE updated_at > %s", (last_loaded_adv,))
        advs = cur.fetchall()
        adv_cols = [d[0] for d in cur.description]

        cur.execute("SELECT * FROM campaign WHERE updated_at > %s", (last_loaded_camp,))
        camps = cur.fetchall()
        camp_cols = [d[0] for d in cur.description]
    return (adv_cols, advs), (camp_cols, camps)