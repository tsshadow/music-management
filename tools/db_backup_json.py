import json
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from tools.env_required import require_env

load_dotenv()


def backup_db():
    """Dump every table, with its CREATE TABLE statement and rows, to backup_before_domain_rename.json."""
    required = require_env("DB_HOST", "DB_USER", "DB_PASS")
    host = required["DB_HOST"]
    port = os.getenv("DB_PORT", "3306")
    user = required["DB_USER"]
    password = required["DB_PASS"]
    db_name = os.getenv("DB_DB", "music-management")

    url = f"mysql+mysqlconnector://{user}:{password}@{host}:{port}/{db_name}"
    engine = create_engine(url)

    backup_data = {}

    with engine.connect() as conn:
        print("Backup starten...")
        result = conn.execute(text("SHOW TABLES"))
        tables = [row[0] for row in result]

        for table in tables:
            print(f"Dumping {table}...")
            # We halen de data op
            data_res = conn.execute(text(f"SELECT * FROM `{table}`"))
            columns = data_res.keys()
            rows = [dict(zip(columns, row, strict=True)) for row in data_res]

            # We halen ook de CREATE TABLE statement op
            create_res = conn.execute(text(f"SHOW CREATE TABLE `{table}`"))
            create_sql = create_res.fetchone()[1]

            backup_data[table] = {"create_sql": create_sql, "data": rows}

    with open("backup_before_domain_rename.json", "w", encoding='utf-8') as f:
        # We gebruiken een custom encoder voor datetimes etc indien nodig
        # Maar voor nu proberen we standaard json
        try:
            json.dump(backup_data, f, default=str, indent=2)
            print("Backup opgeslagen in backup_before_domain_rename.json")
        except Exception as e:
            print(f"Fout bij opslaan backup: {e}")


if __name__ == "__main__":
    backup_db()
