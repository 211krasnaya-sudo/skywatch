"""Клиенты внешних API: геокодинг стран (Nominatim) и данные о самолётах (OpenSky)."""
import time
import requests

from config import OPENSKY_URL, NOMINATIM_URL, USER_AGENT, REQUEST_DELAY


class NominatimClient:
    """Клиент Nominatim: возвращает географические границы страны."""

    def __init__(self, user_agent: str = USER_AGENT) -> None:
        """Сохраняет User-Agent: Nominatim отклоняет запросы без него."""
        self._session = requests.Session()
        self._session.headers["User-Agent"] = user_agent

    def get_country_bounds(self, country: str) -> tuple | None:
        """Возвращает границы страны (s, n, w, e) или None, если не найдена."""
        response = self._session.get(
            NOMINATIM_URL,
            params={"country": country, "format": "json"},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        if not data:
            return None
        south, north, west, east = data[0]["boundingbox"]
        return float(south), float(north), float(west), float(east)


class OpenSkyClient:
    """Клиент OpenSky: возвращает список самолётов в заданном прямоугольнике."""

    def __init__(self, delay: int = REQUEST_DELAY) -> None:
        """Сохраняет задержку между запросами из-за лимитов API."""
        self._session = requests.Session()
        self._delay = delay

    def get_states(self, bounds: tuple) -> list[dict]:
        """Возвращает список state-словарей: icao24, callsign, скорость, высота и др."""
        lamin, lamax, lomin, lomax = bounds
        response = self._session.get(
            OPENSKY_URL,
            params={"lamin": lamin, "lamax": lamax, "lomin": lomin, "lomax": lomax},
            timeout=60,
        )
        response.raise_for_status()
        time.sleep(self._delay)
        payload = response.json() or {}
        states = payload.get("states") or []
        result = []
        for s in states:
            result.append({
                "icao24": s[0],
                "callsign": (s[1] or "").strip() or None,
                "origin_country": s[2],
                "longitude": s[5],
                "latitude": s[6],
                "baro_altitude": s[7],
                "on_ground": s[8],
                "velocity": s[9],
                "geo_altitude": s[13],
            })
        return result
