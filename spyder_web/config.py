from dotenv import load_dotenv
import os

load_dotenv()

CONFIG = {
    "app_name": os.getenv("SPYDER_WEB_NAME") or "spyder",
    "app_version": os.getenv("SPYDER_WEB_VERSION") or "0.0",
    "mongo_host": os.getenv("MONGO_HOST") or "localhost",
    "mongo_port": int(os.getenv("MONGO_PORT") or "27017"),
    "mongo_user": os.getenv("MONGO_USER") or "spyder",
    "mongo_password": os.getenv("MONGO_PASSWORD") or "spyder_local",
    "mongo_db": os.getenv("MONGO_DB") or "spyder",
}
