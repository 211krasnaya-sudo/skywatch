"""Работа с БД PostgreSQL: создание таблиц и загрузка данных."""
import time
import psycopg2
from psycopg2.extras import execute_values

from config import DB_CONFIG, COUNTRIES

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS countries (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    lat_min DOUBLE PRECISION NOT NULL,
    lat_max DOUBLE PRECISION NOT NULL,
    lon_min DOUBLE PRECISION NOT NULL,
    lon_max DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS aeroplanes (
    icao24 VARCHAR(10) PRIMARY KEY,
    callsign VARCHAR(20),
    origin_country VARCHAR(100),
    longitude DOUBLE PRECISION,
    latitude DOUBLE PRECISION,
    baro_altitude DOUBLE PRECISION,
    geo_altitude DOUBLE PRECISION,
    on_ground BOOLEAN,
    velocity DOUBLE PRECISION,
    country_id INTEGER REFERENCES countries(id),
    fetched_at TIMESTAMP DEFAULT NOW()
);
"""


def connect():
    """Открывает соединение с БД по параметрам из config."""
    return psycopg2.connect(**DB_CONFIG)


def create_tables() -> None:
    """Создаёт таблицы countries и aeroplanes, если их ещё нет."""
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_TABLES_SQL)


def load_data(nominatim_client, opensky_client) -> None:
    """Заполняет таблицы: страны с их границами и самолёты в этих границах."""
    with connect() as conn:
        with conn.cursor() as cur:
            for country in COUNTRIES:
                try:
                    bounds = nominatim_client.get_country_bounds(country)
                    if bounds is None:
                        print(f"[skip] {country}: не найдена в Nominatim")
                        continue

                    south, north, west, east = bounds
                    cur.execute(
                        """INSERT INTO countries (name, lat_min, lat_max, lon_min, lon_max)
                           VALUES (%s, %s, %s, %s, %s)
                           ON CONFLICT (name) DO UPDATE
                           SET lat_min = EXCLUDED.lat_min,
                               lat_max = EXCLUDED.lat_max,
                               lon_min = EXCLUDED.lon_min,
                               lon_max = EXCLUDED.lon_max
                           RETURNING id""",
                        (country, south, north, west, east),
                    )
                    country_id = cur.fetchone()[0]

                    states = opensky_client.get_states((south, north, west, east))
                    rows = [(s["icao24"], s["callsign"], s["origin_country"],
                             s["longitude"], s["latitude"], s["baro_altitude"],
                             s["geo_altitude"], s["on_ground"], s["velocity"],
                             country_id) for s in states]
                    execute_values(cur, """
                        INSERT INTO aeroplanes (icao24, callsign, origin_country,
                            longitude, latitude, baro_altitude, geo_altitude,
                            on_ground, velocity, country_id)
                        VALUES %s
                        ON CONFLICT (icao24) DO UPDATE
                        SET callsign = EXCLUDED.callsign,
                            velocity = EXCLUDED.velocity,
                            longitude = EXCLUDED.longitude,
                            latitude = EXCLUDED.latitude,
                            fetched_at = NOW()
                    """, rows)
                    print(f"[ok] {country}: {len(rows)} самолётов")
                except Exception as e:
                    print(f"[ERROR] Страна {country}: {e}")
                    continue
                finally:
                    time.sleep(1)  # пауза
