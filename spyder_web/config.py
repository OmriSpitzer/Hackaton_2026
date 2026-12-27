from dotenv import load_dotenv
import os

load_dotenv()

CONFIG = {
    "app_name": os.getenv("SPYDER_WEB_NAME") or "spyder",
    "app_version": os.getenv("SPYDER_WEB_VERSION") or "0.0",
}