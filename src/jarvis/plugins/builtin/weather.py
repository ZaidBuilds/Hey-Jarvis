"""
==========================================================================
  WEATHER PLUGIN — Venom Edition
  ─────────────────────────────
  Uses Open-Meteo API (100% FREE, no API key ever needed).

  Trigger phrases:
    "what's the weather"
    "weather in london"
    "temperature in Delhi"
    "how hot is it"
    "is it going to rain"
    "weather forecast"
==========================================================================
"""

import json
import re
import urllib.request
import urllib.parse

from jarvis.plugins.base import JarvisPlugin


# ── Default city when user doesn't specify one ──
DEFAULT_CITY = "New Delhi"


def _geocode(city: str):
    """Convert city name → (lat, lon) using Open-Meteo's free geocoding API."""
    encoded = urllib.parse.quote(city)
    url = f"https://geocoding-api.open-meteo.com/v1/search?name={encoded}&count=1&language=en&format=json"
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            data = json.loads(r.read())
        if not data.get("results"):
            return None, None, None
        result = data["results"][0]
        return result["latitude"], result["longitude"], result.get("name", city)
    except Exception:
        return None, None, None


def _get_weather(lat: float, lon: float):
    """Fetch current weather + daily forecast from Open-Meteo."""
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,apparent_temperature,relative_humidity_2m,"
        f"wind_speed_10m,weather_code,precipitation"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code"
        f"&timezone=auto&forecast_days=3"
    )
    with urllib.request.urlopen(url, timeout=8) as r:
        return json.loads(r.read())


def _weather_code_to_text(code: int) -> str:
    """WMO weather code → human readable description."""
    mapping = {
        0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
        45: "foggy", 48: "icy fog",
        51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
        61: "light rain", 63: "moderate rain", 65: "heavy rain",
        71: "light snow", 73: "moderate snow", 75: "heavy snowfall",
        80: "rain showers", 81: "moderate showers", 82: "violent showers",
        95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with heavy hail",
    }
    return mapping.get(code, "unknown conditions")


def _extract_city(query: str) -> str:
    """Pull city name from query like 'weather in Delhi' or 'temperature in New York'."""
    patterns = [
        r"(?:weather|temperature|forecast|rain|climate)\s+in\s+([a-zA-Z\s]+?)(?:\s*$|\?)",
        r"in\s+([a-zA-Z\s]{3,30})(?:\s*$|\?)",
        r"(?:at|for)\s+([a-zA-Z\s]{3,30})(?:\s*$|\?)",
    ]
    for pattern in patterns:
        m = re.search(pattern, query, re.IGNORECASE)
        if m:
            city = m.group(1).strip()
            if city and city.lower() not in ("the", "a", "my", "this"):
                return city
    return DEFAULT_CITY


class WeatherPlugin(JarvisPlugin):
    """Fetch and speak weather using Open-Meteo (no API key needed)."""

    permissions = ["network"]

    def __init__(self):
        super().__init__(
            name="Weather",
            keywords=["weather", "temperature", "forecast", "rain", "sunny",
                      "humid", "wind", "climate", "hot outside", "cold outside",
                      "how hot", "how cold", "is it raining"],
            description="Real-time weather & 3-day forecast via Open-Meteo (free)"
        )

    def execute(self, query: str) -> str:
        city = _extract_city(query)

        try:
            lat, lon, resolved_city = _geocode(city)
            if lat is None:
                return f"I couldn't find a city called {city}, Sir."

            data = _get_weather(lat, lon)
            curr = data["current"]

            temp = round(curr["temperature_2m"])
            feels = round(curr["apparent_temperature"])
            humidity = curr["relative_humidity_2m"]
            wind = round(curr["wind_speed_10m"])
            condition = _weather_code_to_text(curr["weather_code"])
            precip = curr.get("precipitation", 0)

            # Tomorrow's forecast
            daily = data.get("daily", {})
            tom_max = round(daily["temperature_2m_max"][1]) if daily.get("temperature_2m_max") else None
            tom_min = round(daily["temperature_2m_min"][1]) if daily.get("temperature_2m_min") else None
            tom_cond = _weather_code_to_text(daily["weather_code"][1]) if daily.get("weather_code") else ""

            response = (
                f"In {resolved_city}, it's currently {temp}°C with {condition}. "
                f"Feels like {feels}°C. Humidity is {humidity}%. "
                f"Wind speed is {wind} km/h."
            )

            if precip > 0:
                response += f" There's {precip}mm of precipitation right now."

            if tom_max and tom_min:
                response += (
                    f" Tomorrow expects {tom_cond}, "
                    f"ranging from {tom_min}°C to {tom_max}°C."
                )

            return response

        except Exception as e:
            return f"Sorry Sir, I couldn't reach the weather service. {str(e)[:60]}"
