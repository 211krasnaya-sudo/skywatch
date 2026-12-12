"""DBManager — слой чтения данных из БД для пользователя программы."""
import psycopg2

from config import DB_CONFIG


class DBManager:
    """Класс для получения готовых данных из БД PostgreSQL."""

    def __init__(self, config: dict = DB_CONFIG) -> None:
        """Сохраняет параметры подключения; соединение открывается лениво."""
        self._config = config
        self._conn = None

    def _connection(self):
        """Открывает соединение при первом обращении (кэширует его)."""
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(**self._config)
        return self._conn

    def get_countries_and_aeroplanes_count(self) -> list[tuple]:
        """Список стран и количество самолётов в их воздушных пространствах.

        LEFT JOIN нужен: у страны может быть 0 самолётов — она всё равно
        должна попасть в результат.
        """
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT c.name, COUNT(a.icao24) AS aeroplanes_count
                FROM countries c
                LEFT JOIN aeroplanes a ON a.country_id = c.id
                GROUP BY c.name
                ORDER BY aeroplanes_count DESC
            """)
            return cur.fetchall()

    def get_all_aeroplanes(self) -> list[tuple]:
        """Список всех воздушных судов: позывной, icao24, страна вылета, скорость, высота."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, origin_country, velocity,
                       COALESCE(baro_altitude, geo_altitude) AS altitude
                FROM aeroplanes
                ORDER BY callsign
            """)
            return cur.fetchall()

    def get_avg_speed(self) -> float:
        """Средняя скорость по всем самолётам."""
        with self._connection().cursor() as cur:
            cur.execute("SELECT AVG(velocity) FROM aeroplanes")
            return cur.fetchone()[0]

    def get_aeroplanes_with_higher_speed(self) -> list[tuple]:
        """Самолёты, скорость которых выше средней."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, velocity
                FROM aeroplanes
                WHERE velocity > (SELECT AVG(velocity) FROM aeroplanes)
                ORDER BY velocity DESC
            """)
            return cur.fetchall()

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple]:
        """Самолёты, в позывном которых содержится переданный фрагмент (без учёта регистра)."""
        with self._connection().cursor() as cur:
            cur.execute("""
                SELECT callsign, icao24, origin_country
                FROM aeroplanes
                WHERE callsign ILIKE %s
                ORDER BY callsign
            """, (f"%{keyword}%",))
            return cur.fetchall()

    def close(self) -> None:
        """Закрывает соединение."""
        if self._conn is not None and not self._conn.closed:
            self._conn.close()
