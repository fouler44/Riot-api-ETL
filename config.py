from dotenv import load_dotenv
import os

load_dotenv() 

RIOT_API_KEY = os.getenv("RIOT_API_KEY", "")

DB_CONFIG = {
    'host': os.getenv("HOST", "localhost"),
    'dbname': os.getenv("DB_NAME", "riot_lol_db"),
    'user': os.getenv("USER", "postgres"),
    'password': os.getenv("DB_PASSWORD", "")
}
