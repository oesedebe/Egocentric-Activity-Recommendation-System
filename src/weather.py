from datetime import datetime, timezone, timedelta
import requests

outdoor_categories = {
    "park",
    "playground",
    "beach",
    "nature preserve",
    "hiking area",
    "campground",
    "golf course",
    "botanical garden",
    "marina",
    "kayak rental service",
    "baseball field",
    "basketball court",
    "soccer field",
    "tennis court",
    "state park",
    "national park",
    "wildlife refuge"
}

indoor_categories = {
    "museum",
    "art museum",
    "history museum",
    "art gallery",
    "spa",
    "day spa",
    "massage spa",
    "movie theater",
    "cinema",
    "bowling alley",
    "gym",
    "fitness center",
    "library",
    "aquarium",
    "escape room center",
    "comedy club"
}

def classify_weather_exposure_v2(categories):
    normalized = {
        str(category).strip().lower()
        for category in categories
    }

    outdoor_match = bool(normalized & outdoor_categories)
    indoor_match = bool(normalized & indoor_categories)

    if outdoor_match and not indoor_match:
        return "outdoor"

    if indoor_match and not outdoor_match:
        return "indoor"

    return "unknown"

weather_score_rules = {
    "clear": {
        "outdoor": 1.0,
        "indoor": 0.9,
        "unknown": 0.7
    },
    "rain": {
        "outdoor": 0.2,
        "indoor": 1.0,
        "unknown": 0.7
    }
}

def calculate_weather_score(exposure, weather_condition):
    if weather_condition not in weather_score_rules:
        raise ValueError(
            f"Unsupported weather condition: {weather_condition}"
        )

    return weather_score_rules[weather_condition].get(
        exposure, 0.7
    )

def calculate_temperature_factor(temperature_c):
    if temperature_c < 0:
        return 0.2
    elif temperature_c < 10:
        return 0.5
    elif temperature_c < 30:
        return 1.0
    elif temperature_c < 35:
        return 0.6
    else:
        return 0.2

def calculate_combined_weather_score(
    exposure,
    weather_condition,
    temperature_c
):
    precipitation_score = calculate_weather_score(
        exposure,
        weather_condition
    )

    if exposure == "outdoor":
        temperature_factor = calculate_temperature_factor(
            temperature_c
        )

        return round(
            precipitation_score * temperature_factor,
            3
        )

    return precipitation_score

def map_openweather_condition(weather_main):
    condition = weather_main.strip().lower()

    adverse_conditions = {
        "rain",
        "drizzle",
        "thunderstorm",
        "snow"
    }

    if condition in adverse_conditions:
        return "rain"

    return "clear"

def get_weather_for_location(latitude, longitude, api_key):
    """
    Retrieve current weather for user-provided coordinates.

    Coordinates may come from automatic location detection
    or manual location selection.
    """

    response = requests.get(
        "https://api.openweathermap.org/data/2.5/weather",
        params={
            "lat": latitude,
            "lon": longitude,
            "appid": api_key,
            "units": "metric"
        },
        timeout=15
    )

    response.raise_for_status()
    data = response.json()

    return {
        "location": data.get("name"),
        "latitude": latitude,
        "longitude": longitude,
        "weather_condition": map_openweather_condition(
            data["weather"][0]["main"]
        ),
        "temperature_c": data["main"]["temp"],
        "observation_timestamp": data["dt"]
    }

# Version 3 weather classification and scoring

import ast
import pandas as pd

def parse_categories(value):
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)
            return parsed if isinstance(parsed, list) else []
        except (ValueError, SyntaxError):
            return []
    return []

outdoor_clues = [
    "outdoor",
    "golf course",
    "golf driving range",
    "food truck",
    "beer garden",
    "rooftop",
    "campground",
    "park",
    "marina",
    "beach"
]

def has_outdoor_clue(value):
    categories = parse_categories(value)

    return any(
        clue in str(category).lower()
        for category in categories
        for clue in outdoor_clues
    )

outdoor_description_clues = [
    "outdoor seating",
    "outdoor dining",
    "open-air",
    "open air",
    "patio",
    "rooftop",
    "terrace",
    "beer garden",
    "garden seating",
    "sidewalk seating"
]

def find_outdoor_description_clues(value):
    if pd.isna(value):
        return []

    description = str(value).lower()

    return [
        clue for clue in outdoor_description_clues
        if clue in description
    ]

dining_categories = {
    "Restaurant",
    "Bar",
    "Fast food restaurant",
    "Pizza restaurant",
    "Coffee shop",
    "Bakery",
    "Cafe",
    "Deli",
    "Breakfast restaurant",
    "Italian restaurant",
    "Sandwich shop",
    "Chinese restaurant",
    "Mexican restaurant",
    "Bar & grill",
    "Hamburger restaurant",
    "Bagel shop",
    "Ice cream shop",
    "Seafood restaurant",
    "Asian restaurant",
    "Donut shop",
    "Diner",
    "Japanese restaurant",
    "Dessert shop",
    "Sushi restaurant"
}

V3_DINING_CATEGORIES = dining_categories.copy()

def classify_weather_exposure_v3(row):
    previous = row["weather_exposure_v2"]

    if previous in {"indoor", "outdoor"}:
        return previous, "v2_preserved", "high"

    categories = set(parse_categories(row["category"]))

    description = row.get("description")
    description = (
        str(description).lower()
        if pd.notna(description)
        else ""
    )

    outdoor_evidence = any(
        clue in description
        for clue in V3_OUTDOOR_CLUES
    )

    indoor_evidence = any(
        clue in description
        for clue in V3_INDOOR_CLUES
    )

    outdoor_category_evidence = has_outdoor_clue(
        row["category"]
    )

    # Improved dining detection
    dining_evidence = is_dining_activity(categories)

    if indoor_evidence and outdoor_evidence:
        return "mixed", "description_indoor_outdoor", "high"

    if dining_evidence and (
        outdoor_evidence or outdoor_category_evidence
    ):
        return "unknown", "dining_outdoor_ambiguous", "low"

    if dining_evidence:
        return "indoor", "dining_category_default", "medium"

    return "unknown", "insufficient_evidence", "low"

V3_DINING_KEYWORDS = [
    "restaurant",
    "cafe",
    "café",
    "coffee shop",
    "bakery",
    "diner",
    "bar & grill",
    "sandwich shop",
    "bagel shop",
    "ice cream shop",
    "dessert shop"
]

def is_dining_activity(categories):
    for category in categories:
        category_lower = str(category).lower()

        if category in V3_DINING_CATEGORIES:
            return True

        if any(
            keyword in category_lower
            for keyword in V3_DINING_KEYWORDS
        ):
            return True

    return False

def has_mixed_seating_clue(description):
    if pd.isna(description):
        return False

    text = str(description).lower()

    return any(
        clue in text
        for clue in mixed_seating_clues
    )

def get_non_dining_label(category_value):
    categories = set(parse_categories(category_value))

    matches = {
        non_dining_rules[category]
        for category in categories
        if category in non_dining_rules
    }

    # Avoid assigning a label if categories conflict.
    if len(matches) == 1:
        return next(iter(matches))

    return None

def calculate_weather_score_v3(exposure, weather_condition):
    if weather_condition not in weather_score_rules_v3:
        raise ValueError(
            f"Unsupported weather condition: {weather_condition}"
        )

    if exposure not in {
        "indoor", "outdoor", "mixed", "unknown"
    }:
        raise ValueError(
            f"Unsupported exposure label: {exposure}"
        )

    return weather_score_rules_v3[
        weather_condition
    ][exposure]

def calculate_combined_weather_score_v3(
    exposure,
    weather_condition,
    temperature_c
):
    precipitation_score = calculate_weather_score_v3(
        exposure, weather_condition
    )

    if exposure == "outdoor":
        return round(
            precipitation_score
            * calculate_temperature_factor(temperature_c),
            3
        )

    return precipitation_score


V3_INDOOR_CLUES = [
    "indoor seating",
    "indoor dining",
    "dining room",
    "inside seating",
    "indoor space",
    "interior"
]

V3_OUTDOOR_CLUES = [
    "outdoor seating",
    "outdoor dining",
    "open-air",
    "open air",
    "patio",
    "rooftop",
    "terrace",
    "beer garden",
    "sidewalk seating",
    "garden seating"
]

mixed_seating_clues = [
    "outdoor seating",
    "outdoor dining",
    "patio",
    "terrace",
    "sidewalk seating",
    "garden seating",
    "rooftop"
]

non_dining_rules = {
    "Lake": "outdoor",
    "Dog park": "outdoor",
    "Performing arts theater": "indoor",
    "Medical spa": "indoor"
}

weather_score_rules = {
    "clear": {
        "outdoor": 1.0,
        "indoor": 0.9,
        "unknown": 0.7
    },
    "rain": {
        "outdoor": 0.2,
        "indoor": 1.0,
        "unknown": 0.7
    }
}

weather_score_rules_v3 = {
    condition: scores.copy()
    for condition, scores in weather_score_rules.items()
}


def calculate_temperature_factor(temperature_c):
    if temperature_c < 0:
        return 0.2
    elif temperature_c < 10:
        return 0.5
    elif temperature_c < 30:
        return 1.0
    elif temperature_c < 35:
        return 0.6
    else:
        return 0.2


# Original Version 3 mixed-exposure scores from Notebook 07.
weather_score_rules_v3["clear"]["mixed"] = 0.95
weather_score_rules_v3["rain"]["mixed"] = 0.80


def get_weather_forecast(latitude, longitude, api_key):
    """
    Retrieve the OpenWeatherMap 5-day forecast
    in 3-hour intervals for the given coordinates.
    """
    response = requests.get(
        "https://api.openweathermap.org/data/2.5/forecast",
        params={
            "lat": latitude,
            "lon": longitude,
            "appid": api_key,
            "units": "metric"
        },
        timeout=15
    )

    response.raise_for_status()
    data = response.json()

    return {
        "timezone_offset": data["city"]["timezone"],
        "forecasts": [
            {
                "timestamp": item["dt"],
                "weather_condition": map_openweather_condition(
                    item["weather"][0]["main"]
                ),
                "temperature_c": item["main"]["temp"]
            }
            for item in data["list"]
        ]
    }


def select_activity_forecast(forecast_data, activity_date, start_time):
    """
    Select the forecast closest to the user's activity start time.
    """

    local_timezone = timezone(
        timedelta(seconds=forecast_data["timezone_offset"])
    )

    if isinstance(start_time, str):
        start_time = datetime.strptime(
            start_time.strip(), "%I:%M %p"
        ).time()

    target = datetime.combine(
        activity_date, start_time, tzinfo=local_timezone
    )

    forecasts = forecast_data["forecasts"]

    if not forecasts:
        return None

    first_time = datetime.fromtimestamp(
        forecasts[0]["timestamp"], tz=local_timezone
    )
    last_time = datetime.fromtimestamp(
        forecasts[-1]["timestamp"], tz=local_timezone
    )

    if not first_time <= target <= last_time:
        return None

    closest = min(
        forecasts,
        key=lambda item: abs(
            datetime.fromtimestamp(
                item["timestamp"], tz=local_timezone
            ) - target
        )
    )

    return {
        "weather_condition": closest["weather_condition"],
        "temperature_c": closest["temperature_c"],
        "forecast_time": datetime.fromtimestamp(
            closest["timestamp"], tz=local_timezone
        )
    }

