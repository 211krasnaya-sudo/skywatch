"""Точка входа: создаёт таблицы, загружает данные, показывает примеры отчётов."""
from api_clients import NominatimClient, OpenSkyClient
from db import create_tables, load_data
from db_manager import DBManager


def main() -> None:
    """Запускает полный цикл: создание схемы, загрузка данных, демо-отчёты."""
    create_tables()
    load_data(NominatimClient(), OpenSkyClient())

    manager = DBManager()
    print("Страны и число самолётов:", manager.get_countries_and_aeroplanes_count())
    print("Средняя скорость:", round(manager.get_avg_speed() or 0, 2))
    print("Пример поиска 'ACA':", manager.get_aeroplanes_with_keyword("ACA")[:5])
    manager.close()


if __name__ == "__main__":
    main()
