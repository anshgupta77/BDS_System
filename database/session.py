from sqlalchemy.orm import Session
from database.base import SessionLocal

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# from sqlalchemy.orm import Session
# from database.base import SessionLocal
# from sqlalchemy import create_engine
# import urllib
# from dotenv import load_dotenv
# import os

# load_dotenv()

# params = urllib.parse.quote_plus(
#     f"DRIVER={{ODBC Driver 17 for SQL Server}};"
#     f"SERVER={os.getenv('DB_SERVER')};"
#     f"DATABASE={os.getenv('DB_NAME')};"
#     f"UID={os.getenv('DB_USER')};"
#     f"PWD={os.getenv('DB_PASSWORD')};"
# )

# engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")