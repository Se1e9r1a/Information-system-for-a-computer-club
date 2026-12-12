from pathlib import Path
from database import get_connection

DB_DIR = Path(__file__).resolve().parent.parent

drop_file = DB_DIR / "db" / "drop_all.sql"
create_file = DB_DIR / "db" / "schema.sql"

add_data = DB_DIR / "migrations" / "demo.sql"

with get_connection() as connection:
    with connection.cursor() as cursor:
        cursor.execute(drop_file.read_text(encoding="utf-8"))
        cursor.execute(create_file.read_text(encoding="utf-8"))
        cursor.execute(add_data.read_text(encoding="utf-8"))

print("База данных успешно пересоздана c данными.")