import re
WEEKDAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

from weather import calculate_combined_weather_score_v3
import ast
import pandas as pd
from datetime import datetime, time

def parse_weekly_hours(value):
    if isinstance(value, str):
        try:
            value = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return {}

    if not isinstance(value, list):
        return {}

    weekly_hours = {}

    for entry in value:
        if (
            isinstance(entry, (list, tuple))
            and len(entry) == 2
        ):
            day, hours = entry

            if (
                isinstance(day, str)
                and day in WEEKDAYS
                and isinstance(hours, str)
            ):
                weekly_hours[day] = hours.strip()

    return weekly_hours

def parse_clock_time(time_text, default_meridiem=None):
    """Convert a 12-hour clock time to minutes after midnight."""
    match = re.fullmatch(
        r"\s*(1[0-2]|[1-9])(?::([0-5]\d))?\s*(AM|PM)?\s*",
        time_text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    meridiem = (match.group(3) or default_meridiem)

    if meridiem is None:
        return None

    meridiem = meridiem.upper()

    hour = hour % 12
    if meridiem == "PM":
        hour += 12

    return hour * 60 + minute

def parse_time_range(hours_text):
    """Return (opening_minute, closing_minute) or a status."""
    text = hours_text.strip()

    if text.lower() == "closed":
        return "closed"

    if text.lower() == "open 24 hours":
        return (0, 1440)

    parts = re.split(r"\s*[–—-]\s*", text)

    if len(parts) != 2:
        return "unknown"

    start_text, end_text = parts

    end_match = re.search(
        r"(AM|PM)\s*$", end_text, flags=re.IGNORECASE
    )

    if not end_match:
        return "unknown"

    end_meridiem = end_match.group(1).upper()

    # If the opening time has no AM/PM, infer it from
    # the closing time, then adjust if necessary.
    start_has_meridiem = bool(
        re.search(r"(AM|PM)\s*$", start_text, flags=re.IGNORECASE)
    )

    end_minute = parse_clock_time(end_text)

    if start_has_meridiem:
        start_minute = parse_clock_time(start_text)
    else:
        start_minute = parse_clock_time(
            start_text, default_meridiem=end_meridiem
        )

        # Example: 11–2PM means 11AM–2PM.
        if (
            start_minute is not None
            and end_minute is not None
            and start_minute >= end_minute
        ):
            opposite = "AM" if end_meridiem == "PM" else "PM"
            alternative = parse_clock_time(
                start_text, default_meridiem=opposite
            )

            if alternative is not None and alternative < end_minute:
                start_minute = alternative

    if start_minute is None or end_minute is None:
        return "unknown"

    # Closing at or before opening means the interval
    # extends into the following day.
    if end_minute <= start_minute:
        end_minute += 1440

    return (start_minute, end_minute)

def check_activity_availability(weekly_hours, day, hour, minute=0):
    if day not in WEEKDAYS:
        raise ValueError(f"Invalid weekday: {day}")

    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("Invalid time")

    if not weekly_hours:
        return "unknown"

    requested_minute = hour * 60 + minute
    day_index = WEEKDAYS.index(day)
    previous_day = WEEKDAYS[(day_index - 1) % 7]

    # Check today's schedule
    today_hours = weekly_hours.get(day)

    if today_hours is None:
        today_status = "unknown"
    else:
        today_interval = parse_time_range(today_hours)

        if today_interval == "closed":
            today_status = "closed"
        elif today_interval == "unknown":
            today_status = "unknown"
        elif (
            today_interval[0]
            <= requested_minute
            < today_interval[1]
        ):
            return "open"
        else:
            today_status = "closed"

    # Check overnight opening hours from the previous day
    previous_hours = weekly_hours.get(previous_day)

    if previous_hours is not None:
        previous_interval = parse_time_range(previous_hours)

        if isinstance(previous_interval, tuple):
            if (
                previous_interval[1] > 1440
                and requested_minute
                < previous_interval[1] - 1440
            ):
                return "open"

        elif previous_interval == "unknown":
            if today_status != "closed":
                return "unknown"

    return today_status

def calculate_time_score(weekly_hours, day, hour, minute=0):
    availability = check_activity_availability(
        weekly_hours,
        day,
        hour,
        minute
    )

    return time_score_rules[availability]


time_score_rules = {
    "open": 1.0,
    "closed": 0.0,
    "unknown": 0.5
}

def generate_context_scores_v3(activities, weather_condition, temperature_c, day, hour, minute=0):
    result = activities[['gmap_id', 'name', 'latitude', 'longitude', 'weather_exposure_final', 'parsed_hours']].drop_duplicates(subset='gmap_id').copy()
    result['weather_score'] = result['weather_exposure_final'].apply(lambda exposure: calculate_combined_weather_score_v3(exposure, weather_condition, temperature_c))
    result['time_availability'] = result['parsed_hours'].apply(lambda hours: check_activity_availability(hours, day, hour, minute))
    result['time_score'] = result['time_availability'].map(time_score_rules)
    result['context_score'] = 0.5 * result['weather_score'] + 0.5 * result['time_score']
    result['context_eligible'] = result['time_availability'] != 'closed'
    return result.reset_index(drop=True)
