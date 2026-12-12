"""Конфигурация проекта: параметры подключения к БД и API."""
import os

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "dbname": os.getenv("DB_NAME", "skywatch"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

COUNTRIES = ["Russia", "Germany", "France", "Spain", "Italy", "Brazil",
             "Canada", "Japan", "Australia", "Turkey"]

OPENSKY_URL = "https://opensky-network.org/api/states/all"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "skywatch-education-project/1.0"
REQUEST_DELAY = 15  # пауза между запросами к API (сек)
