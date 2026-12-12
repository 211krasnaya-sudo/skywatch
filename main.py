from db_manager import DBManager
# Если у тебя есть свой модуль для API, раскомментируй и используй его.
# Сейчас я поставлю заглушки, чтобы код точно запустился и показал логику.

def get_airplanes_from_api(country_name: str):
    """
    Заглушка: имитирует ответ от API.
    В реальном проекте тут будет вызов requests.get к OpenSky.
    Возвращает список списков: [icao24, callsign, origin_country, time_position, ...]
    """
    # Для теста сделаем, что у каждой страны по 3 самолёта
    base_data = [
        ["a11111", "TEST1", country_name, 1734000000, 1734000100, -120.0, 37.0, 10000.0, 250.0, 90.0, 0.0, False, "7000", False],
        ["b22222", "TEST2", country_name, 1734000200, 1734000300, -119.0, 38.0, 11000.0, 260.0, 85.0, 5.0, False, "7001", False],
        ["c33333", "TEST3", country_name, 1734000400, 1734000500, -118.0, 39.0, 12000.0, 270.0, 80.0, -5.0, True, "7002", False],
    ]
    return base_data


def ensure_schema(db: DBManager):
    """Создаёт таблицы, если их нет."""
    with db._connection().cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS countries (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) UNIQUE NOT NULL,
                country_code VARCHAR(10),
                lat_min DOUBLE PRECISION,
                lat_max DOUBLE PRECISION,
                lon_min DOUBLE PRECISION,
                lon_max DOUBLE PRECISION
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS airplanes (
                id SERIAL PRIMARY KEY,
                icao24 VARCHAR(10) NOT NULL,
                callsign VARCHAR(20),
                origin_country VARCHAR(50),
                time_position TIMESTAMP,
                last_contact TIMESTAMP,
                longitude DOUBLE PRECISION,
                latitude DOUBLE PRECISION,
                baro_altitude DOUBLE PRECISION,
                velocity DOUBLE PRECISION,
                true_track DOUBLE PRECISION,
                vertical_rate DOUBLE PRECISION,
                on_ground BOOLEAN,
                squawk VARCHAR(4),
                spi BOOLEAN,
                geo_country_id INT NOT NULL,
                CONSTRAINT fk_country FOREIGN KEY (geo_country_id) REFERENCES countries(id)
            );
        """)
    db._conn.commit()


def seed_countries(db: DBManager):
    """Загружает справочник стран, если он пуст."""
    with db._connection().cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM countries;")
        count = cur.fetchone()[0]

    if count == 0:
        print("[INFO] Таблица countries пуста. Загружаем справочник...")
        sample_countries = [
            {"name": "Russia", "country_code": "RU", "lat_min": 40.0, "lat_max": 75.0, "lon_min": -170.0, "lon_max": 180.0},
            {"name": "Germany", "country_code": "DE", "lat_min": 47.0, "lat_max": 55.0, "lon_min": 5.0, "lon_max": 16.0},
            {"name": "France", "country_code": "FR", "lat_min": 42.0, "lat_max": 51.0, "lon_min": -5.0, "lon_max": 10.0},
            {"name": "Spain", "country_code": "ES", "lat_min": 35.0, "lat_max": 44.0, "lon_min": -10.0, "lon_max": 4.0},
            {"name": "Italy", "country_code": "IT", "lat_min": 36.0, "lat_max": 47.0, "lon_min": 6.0, "lon_max": 19.0},
            {"name": "Brazil", "country_code": "BR", "lat_min": -34.0, "lat_max": 6.0, "lon_min": -74.0, "lon_max": -35.0},
            {"name": "Canada", "country_code": "CA", "lat_min": 41.0, "lat_max": 84.0, "lon_min": -141.0, "lon_max": -52.0},
            {"name": "Japan", "country_code": "JP", "lat_min": 24.0, "lat_max": 46.0, "lon_min": 122.0, "lon_max": 146.0},
            {"name": "Australia", "country_code": "AU", "lat_min": -44.0, "lat_max": -10.0, "lon_min": 113.0, "lon_max": 154.0},
            {"name": "Turkey", "country_code": "TR", "lat_min": 36.0, "lat_max": 42.0, "lon_min": 26.0, "lon_max": 45.0}
        ]
        db.insert_countries(sample_countries)
        print("[OK] Справочник стран загружен.")
    else:
        print(f"[INFO] В таблице countries уже есть {count} записей. Пропускаем seed.")


def main():
    db = DBManager()

    # 1. Гарантируем наличие таблиц
    ensure_schema(db)

    # 2. Гарантируем наличие стран (без них нельзя привязать самолёты)
    seed_countries(db)

    # Список стран для загрузки самолётов
    countries_to_load = [
        "Russia", "Germany", "France", "Spain", "Italy",
        "Brazil", "Canada", "Japan", "Australia", "Turkey"
    ]

    # 3. Загрузка самолётов
    for country_name in countries_to_load:
        # Получаем реальный ID страны из БД
        with db._connection().cursor() as cur:
            cur.execute("SELECT id FROM countries WHERE name = %s;", (country_name,))
            row = cur.fetchone()

        if not row:
            print(f"[ERROR] Страна '{country_name}' не найдена в БД! Пропускаем.")
            continue

        country_id = row[0]
        print(f"[INFO] Обработка: {country_name} (id={country_id})")

        # Получаем данные от API (сейчас это заглушка, в курсовой замени на реальный вызов)
        airplanes_data = get_airplanes_from_api(country_name)

        if not airplanes_data:
            print(f"[WARN] Нет данных для {country_name}")
            continue

        print(f"[ok] {country_name}: {len(airplanes_data)} самолётов (имитация)")

        try:
            db.insert_airplanes(airplanes_data, country_id)
            print(f"[OK] Данные для {country_name} загружены в БД.")
        except Exception as e:
            print(f"[ERROR] Ошибка вставки для {country_name}: {e}")

    # 4. Вывод аналитики
    print("\n--- АНАЛИТИКА ---")
    print("Страны и число самолётов:", db.get_countries_and_aeroplanes_count())
    print("Средняя скорость:", db.get_avg_speed())
    print("Самолёты со скоростью выше средней:", db.get_aeroplanes_with_higher_speed()[:5]) # первые 5
    print("Поиск 'ACA':", db.get_aeroplanes_with_keyword('ACA'))

    with db._connection().cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM countries;")
        countries_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM airplanes;")
        airplanes_count = cur.fetchone()[0]

    print(f"\n[SUMMARY] Всего стран: {countries_count}, всего самолётов: {airplanes_count}")

    db.close()

if __name__ == "__main__":
    main()
