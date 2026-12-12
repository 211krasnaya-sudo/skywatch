"""DBManager — слой чтения и записи данных из БД для курсовой."""
import psycopg2
from config import DB_CONFIG


class DBManager:
    """Класс для работы с БД PostgreSQL: загрузка и аналитика."""

    def __init__(self, config: dict = DB_CONFIG) -> None:
        self._config = config
        self._conn = None

    def _connection(self):
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(**self._config)
        return self._conn

    # --- Загрузка данных ---

    def insert_countries(self, countries_list: list[dict]) -> None:
        with self._connection().cursor() as cur:
            query = """
                INSERT INTO countries (name, country_code, lat_min, lat_max, lon_min, lon_max)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO NOTHING;
            """
            for c in countries_list:
                cur.execute(query, (
                    c['name'],
                    c.get('country_code'),
                    c['lat_min'],
                    c['lat_max'],
                    c['lon_min'],
                    c['lon_max']
                ))
            self._conn.commit()

    def insert_airplanes(self, airplanes_list: list[list], country_id: int) -> None:
        """
        Вставляет данные о самолётах в таблицу airplanes.
        country_id передаётся как geo_country_id для привязки к стране.
        """
        with self._connection().cursor() as cur:
            query = """
                INSERT INTO airplanes (
                    icao24, callsign, origin_country, time_position, last_contact,
                    longitude, latitude, baro_altitude, velocity, true_track,
                    vertical_rate, on_ground, squawk, spi, geo_country_id
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                );
            """
            for i, row in enumerate(airplanes_list):
                values = tuple(row) + (country_id,)
                try:
                    cur.execute(query, values)
                except Exception as e:
                    print(f"[ERROR] Не удалось вставить строку {i}: {row[:3]} | ошибка: {e}")
                    # Не делаем commit при ошибке — иначе часть данных уйдёт, часть нет
                    raise e  # чтобы скрипт сразу остановился и показал ошибку
            self._conn.commit()
            print(f"[OK] Вставлено {len(airplanes_list)} записей.")

    # --- Аналитические методы (5 шт) ---

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """Список стран и количество самолётов в их воздушных пространствах."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT c.name, COUNT(a.icao24) AS aeroplanes_count
                FROM countries c
                LEFT JOIN airplanes a ON a.geo_country_id = c.id
                GROUP BY c.name
                ORDER BY aeroplanes_count DESC;
            """)
            return cur.fetchall()

    def get_all_aeroplanes(self) -> list[tuple]:
        """Все самолёты: позывной, icao24, страна вылета, скорость, высота."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, origin_country, velocity,
                       COALESCE(baro_altitude, 0) AS altitude
                FROM airplanes
                ORDER BY callsign;
            """)
            return cur.fetchall()

    def get_avg_speed(self) -> float:
        """Средняя скорость по всем самолётам."""
        with self._connection().cursor() as cur:
            cur.execute("SELECT AVG(velocity) FROM airplanes;")
            result = cur.fetchone()[0]
            return result if result is not None else 0.0

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Самолёты со скоростью выше средней."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, velocity
                FROM airplanes
                WHERE velocity > (SELECT AVG(velocity) FROM airplanes)
                ORDER BY velocity DESC;
            """)
            return cur.fetchall()

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """Поиск самолётов по части позывного (регистронезависимо)."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, origin_country
                FROM airplanes
                WHERE callsign ILIKE %s
                ORDER BY callsign;
            """, (f"%{keyword}%",))
            return cur.fetchall()

    def close(self) -> None:
        if self._conn and not self._conn.closed:
            self._conn.close()
