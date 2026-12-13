"""Точка входа: загрузка данных из API в PostgreSQL и вывод аналитики."""
import psycopg2

from api_clients import NominatimClient, OpenSkyClient
from config import DB_CONFIG
from db import create_tables, load_data


def print_analytics() -> None:
    """Выполняет аналитические запросы и выводит результаты."""
    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT c.name, COUNT(a.icao24) AS aeroplanes_count
                FROM countries c
                LEFT JOIN aeroplanes a ON a.country_id = c.id
                GROUP BY c.name
                ORDER BY aeroplanes_count DESC;
            """)
            print("Страны и число самолётов:", cur.fetchall())

            cur.execute("SELECT ROUND(AVG(velocity)::numeric, 2) FROM aeroplanes;")
            print("Средняя скорость (м/с):", cur.fetchone()[0])

            cur.execute("""
                SELECT callsign, icao24, ROUND(velocity::numeric, 2)
                FROM aeroplanes
                WHERE velocity > (SELECT AVG(velocity) FROM aeroplanes)
                LIMIT 5;
            """)
            print("Самолёты быстрее средней:", cur.fetchall())

            cur.execute("""
                SELECT callsign, icao24
                FROM aeroplanes
                WHERE callsign ILIKE 'ACA%';
            """)
            print("Поиск по 'ACA':", cur.fetchall())

            cur.execute("SELECT COUNT(*) FROM countries;")
            countries_count = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM aeroplanes;")
            aeroplanes_count = cur.fetchone()[0]

        print(f"\n[SUMMARY] Всего стран: {countries_count}, всего самолётов: {aeroplanes_count}")


def main() -> None:
    create_tables()
    load_data(NominatimClient(), OpenSkyClient())
    print("\n--- АНАЛИТИКА ---")
    print_analytics()


if __name__ == "__main__":
    main()
