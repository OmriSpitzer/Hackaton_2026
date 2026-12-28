from dotenv import load_dotenv
import os

load_dotenv()


def read_flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


CONFIG = {
    "app_name": os.getenv("ADVA_SERVER_NAME") or "adva_server",
    "app_version": os.getenv("ADVA_SERVER_VERSION") or "0.0",
    "is_demo": read_flag("IS_DEMO", True),
    "ripple_base_url": os.getenv("RIPPLE_BASE_URL") or "http://127.0.0.1:8765",
    "ripple_demo_case_id": os.getenv("RIPPLE_DEMO_CASE_ID") or "nahariya_2020_01_08",
    "weather_api_key": os.getenv("WEATHER_API_KEY") or "",
    "ims_base_url": os.getenv("IMS_BASE_URL") or "https://api.ims.gov.il/v1/envista",
    "fastflood_base_url": os.getenv("FASTFLOOD_BASE_URL")
    or "https://webapp-prod-fastflood.azurewebsites.net",
    "fastflood_api_key": os.getenv("FASTFLOOD_API_KEY") or "",
}
