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


class DBManager:
    """Класс для подключения к БД PostgreSQL и выполнения аналитических запросов."""

    def __init__(self) -> None:
        self._conn = None

    def _connection(self):
        """Возвращает активное соединение, при необходимости открывает новое."""
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(**DB_CONFIG)
        return self._conn

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """Список стран и количество самолётов в их воздушных пространствах."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT c.name, COUNT(a.icao24)
                FROM countries c
                LEFT JOIN aeroplanes a ON a.country_id = c.id
                GROUP BY c.name
                ORDER BY COUNT(a.icao24) DESC;
            """)
            return cur.fetchall()

    def get_all_aeroplanes(self) -> list[tuple]:
        """Список всех воздушных судов."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT icao24, callsign, origin_country, velocity, latitude, longitude
                FROM aeroplanes;
            """)
            return cur.fetchall()

    def get_avg_speed(self) -> float:
        """Средняя скорость по самолётам."""
        with self._connection().cursor() as cur:
            cur.execute("SELECT AVG(velocity) FROM aeroplanes;")
            return cur.fetchone()[0]

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Самолёты, у которых скорость выше средней."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, velocity
                FROM aeroplanes
                WHERE velocity > (SELECT AVG(velocity) FROM aeroplanes);
            """)
            return cur.fetchall()

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """Самолёты, в позывном которых содержится переданная подстрока."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, velocity
                FROM aeroplanes
                WHERE callsign ILIKE %s;
            """, (f"%{keyword}%",))
            return cur.fetchall()

    def close(self) -> None:
        """Закрывает соединение с БД."""
        if self._conn and not self._conn.closed:
            self._conn.close()
