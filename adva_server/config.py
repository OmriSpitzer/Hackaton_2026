from dotenv import load_dotenv
import os

load_dotenv()

CONFIG = {
    "app_name": os.getenv("ADVA_SERVER_NAME") or "adva_server",
    "app_version": os.getenv("ADVA_SERVER_VERSION") or "0.0",
    "mongo_host": os.getenv("MONGO_HOST") or "localhost",
    "mongo_port": int(os.getenv("MONGO_PORT") or "27017"),
    "mongo_user": os.getenv("MONGO_USER") or "adva",
    "mongo_password": os.getenv("MONGO_PASSWORD") or "adva_local",
    "mongo_db": os.getenv("MONGO_DB") or "adva",
}
