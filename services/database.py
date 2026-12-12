from contextlib import closing, contextmanager
from psycopg2.extras import RealDictCursor
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
    )

@contextmanager
def database_cursor(*, as_dict=False):
    factory = RealDictCursor if as_dict else None
    with closing(get_connection()) as connection, connection:
        with connection.cursor(cursor_factory=factory) as cursor:
            yield cursor
