"""Точка входа: загрузка данных из API в PostgreSQL и вывод аналитики."""
from api_clients import NominatimClient, OpenSkyClient
from db import create_tables, load_data, DBManager


def print_table(rows: list[tuple], headers: tuple) -> None:
    """Выводит строки в виде выровненной таблицы с заголовками."""
    widths = [max(len(h), max((len(str(r[i])) for r in rows), default=0))
              for i, h in enumerate(headers)]
    line = " | ".join(h.ljust(w) for h, w in zip(headers, widths))
    print(line)
    print("-" * len(line))
    for r in rows:
        print(" | ".join(str(v).ljust(w) for v, w in zip(r, widths)))


def main() -> None:
    create_tables()
    load_data(NominatimClient(), OpenSkyClient())

    db = DBManager()
    print("\n--- АНАЛИТИКА ---")

    print_table(db.get_countries_and_aeroplanes_count(), ("Страна", "Самолётов"))

    avg = db.get_avg_speed()
    print(f"\nСредняя скорость: {avg:.2f} м/с" if avg else "\nСредняя скорость: нет данных")

    fast = db.get_aeroplanes_with_higher_speed()
    print(f"\nСамолёты быстрее средней ({len(fast)} шт., первые 5):")
    print_table(fast[:5], ("Позывной", "icao24", "Скорость, м/с"))

    keyword = "ACA"
    found = db.get_aeroplanes_with_keyword(keyword)
    print(f"\nПоиск по '{keyword}' ({len(found)} шт., первые 10):")
    print_table(found[:10], ("Позывной", "icao24", "Скорость, м/с"))

    db.close()


if __name__ == "__main__":
    main()
