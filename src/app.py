from streamlit_geolocation import streamlit_geolocation

import streamlit as st


from activity_filter import is_activity, get_activity_groups

import requests





def geocode_location(location_name, api_key):
    """
    Convert a manually entered location into coordinates
    using OpenWeatherMap's Geocoding API.
    """

    response = requests.get(
        "https://api.openweathermap.org/geo/1.0/direct",
        params={
            "q": f"{location_name},US",
            "limit": 5,
            "appid": api_key
        },
        timeout=15
    )

    response.raise_for_status()
    results = response.json()

    if not results:
        raise ValueError(
            f"No location found for: {location_name}"
        )

    # Prefer a New York State result
    ny_results = [
        result for result in results
        if result.get("state") == "New York"
    ]

    if not ny_results:
        raise ValueError(
            "No matching location found in New York State."
        )

    location = ny_results[0]

    return {
        "name": location["name"],
        "state": location.get("state"),
        "country": location.get("country"),
        "latitude": location["lat"],
        "longitude": location["lon"]
    }

st.set_page_config(
    page_title="Activity Recommendation System",
    page_icon="📍",
    layout="wide"
)

st.title("Discover Your Next Activity")

st.write(
    "Find activities that match your interests, "
    "preferences, and current situation."
)

st.divider()

if "page" not in st.session_state:
    st.session_state.page = "welcome"

if st.session_state.page == "welcome":

    st.subheader("Let's get started")

    user_type = st.radio(
        "How would you like to continue?",
        ["New User", "Existing User"],
        horizontal=True
    )

    if user_type == "New User":
        st.info(
            "New here? Tell us what you enjoy, and we'll "
            "help you discover activities that suit your preferences."
        )
    else:
        st.info(
            "Welcome back! Select your existing profile "
            "to receive personalized recommendations."
        )

    if st.button("Continue", type="primary"):
        st.session_state.user_type = user_type
        st.session_state.page = "preferences"
        st.rerun()

elif st.session_state.page == "preferences":

    st.subheader("Choose Your Interests")

    st.write("Select the activities you enjoy. You can choose more than one.")

    categories = [
        "Food & Drink",
        "Arts & Culture",
        "Outdoor & Nature",
        "Games & Recreation",
        "Sports & Recreation",
        "Nightlife & Live Entertainment",
        "Sightseeing & Attractions"
    ]

    selected_interests = st.multiselect(
        "What are you interested in?",
        categories,
        default=st.session_state.get("interests", [])
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Back"):
            st.session_state.page = "welcome"
            st.rerun()

    with col2:
        if st.button("Save and Continue", type="primary"):
            if not selected_interests:
                st.warning("Please select at least one interest.")
            else:
                st.session_state.interests = selected_interests
                st.session_state.page = "context"
                st.rerun()



elif st.session_state.page == "context":

    from datetime import date, time, datetime

    st.subheader("Plan Your Activity")
    st.write("Tell us what works best for your plans.")

    location_method = st.radio(
        "How would you like to provide your location?",
        ["Enter Location Manually", "Use My Current Location"]
    )

    if location_method == "Use My Current Location":
        st.write(
            "Click the location icon below, then select **Allow** "
            "when your browser asks for permission."
        )

        browser_location = streamlit_geolocation()

        if (
            browser_location
            and browser_location.get("latitude") is not None
            and browser_location.get("longitude") is not None
        ):
            st.success("Location detected successfully!")

            st.write(
                "**Latitude:**",
                browser_location["latitude"]
            )
            st.write(
                "**Longitude:**",
                browser_location["longitude"]
            )

    with st.form("context_form"):

        if location_method == "Enter Location Manually":
            location = st.text_input(
                "Enter your city or address",
                value=st.session_state.get("location", ""),
                placeholder="e.g., New York, NY"
            )
        else:
            location = None
            st.caption(
                "Your location will only be used after you grant "
                "permission in your browser."
            )

        budget_options = ["Free", "$", "$$", "$$$", "$$$$"]

        budget = st.selectbox(
            "Maximum budget level",
            budget_options,
            index=budget_options.index(
                st.session_state.get("budget_level", "$$")
            )
        )

        activity_date = st.date_input(
            "Preferred date",
            value=st.session_state.get("activity_date", date.today()),
            min_value=date.today()
        )

        st.write("**When are you available?**")

        time_options = [
            datetime.strptime(
                f"{hour:02d}:{minute:02d}", "%H:%M"
            ).strftime("%I:%M %p")
            for hour in range(24)
            for minute in (0, 30)
        ]

        start_time = st.selectbox(
            "Start time",
            time_options,
            index=time_options.index(
                st.session_state.get("start_time", "05:00 PM")
            )
        )

        end_time = st.selectbox(
            "End time",
            time_options,
            index=time_options.index(
                st.session_state.get("end_time", "11:00 PM")
            )
        )

        max_distance = st.slider(
            "Maximum travel distance (miles)",
            min_value=1,
            max_value=50,
            value=st.session_state.get("max_distance", 10)
        )

        submitted = st.form_submit_button(
            "Save Preferences",
            type="primary"
        )

    if submitted:

        start_dt = datetime.strptime(start_time, "%I:%M %p")
        end_dt = datetime.strptime(end_time, "%I:%M %p")

        if start_dt == end_dt:
            st.error(
                "Start and end times cannot be the same. "
                "Please select a valid time range."
            )

        elif location_method == "Use My Current Location":

            if (
                not browser_location
                or browser_location.get("latitude") is None
                or browser_location.get("longitude") is None
            ):
                st.warning(
                    "Please click the location icon and allow "
                    "browser location access before saving."
                )

            else:
                try:
                    latitude = float(browser_location["latitude"])
                    longitude = float(browser_location["longitude"])

                    response = requests.get(
                        "https://api.openweathermap.org/geo/1.0/reverse",
                        params={
                            "lat": latitude,
                            "lon": longitude,
                            "limit": 5,
                            "appid": st.secrets["OPENWEATHER_API_KEY"]
                        },
                        timeout=15
                    )

                    response.raise_for_status()
                    results = response.json()

                    ny_results = [
                        result for result in results
                        if result.get("state") == "New York"
                        and result.get("country") == "US"
                    ]

                    if not ny_results:
                        raise ValueError(
                            "Your detected location could not be "
                            "verified as being in New York State."
                        )

                    detected = ny_results[0]

                except (
                    ValueError,
                    TypeError,
                    requests.RequestException
                ) as error:
                    st.error(f"Location validation failed: {error}")

                else:
                    st.session_state.location_method = location_method
                    st.session_state.location = detected["name"]
                    st.session_state.latitude = latitude
                    st.session_state.longitude = longitude
                    st.session_state.budget_level = budget
                    st.session_state.activity_date = activity_date
                    st.session_state.start_time = start_time
                    st.session_state.end_time = end_time
                    st.session_state.max_distance = max_distance

                    st.success("Your preferences have been saved!")

                    st.write("**Location:**", detected["name"])
                    st.write("**State:**", detected["state"])
                    st.write("**Latitude:**", latitude)
                    st.write("**Longitude:**", longitude)
                    st.write("**Budget:**", budget)
                    st.write("**Date:**", activity_date)
                    st.write("**Available:**", f"{start_time} – {end_time}")
                    st.write(
                        "**Maximum distance:**",
                        f"{max_distance} miles"
                    )

        elif not location.strip():
            st.warning("Please enter your location.")

        else:
            try:
                coordinates = geocode_location(
                    location.strip(),
                    st.secrets["OPENWEATHER_API_KEY"]
                )

            except (ValueError, requests.RequestException) as error:
                st.error(f"Location lookup failed: {error}")

            else:
                st.session_state.location_method = location_method
                st.session_state.location = location
                st.session_state.latitude = coordinates["latitude"]
                st.session_state.longitude = coordinates["longitude"]
                st.session_state.budget_level = budget
                st.session_state.activity_date = activity_date
                st.session_state.start_time = start_time
                st.session_state.end_time = end_time
                st.session_state.max_distance = max_distance

                st.success("Your preferences have been saved!")

                st.write("**Location:**", coordinates["name"])
                st.write("**State:**", coordinates["state"])
                st.write("**Latitude:**", coordinates["latitude"])
                st.write("**Longitude:**", coordinates["longitude"])
                st.write("**Budget:**", budget)
                st.write("**Date:**", activity_date)
                st.write("**Available:**", f"{start_time} – {end_time}")
                st.write(
                    "**Maximum distance:**",
                    f"{max_distance} miles"
                )

    if st.button("View Recommendations"):
        required = [
            "latitude",
            "longitude",
            "budget_level",
            "activity_date",
            "start_time",
            "end_time",
            "max_distance",
        ]

        if all(key in st.session_state for key in required):
            st.session_state.page = "recommendations"
            st.rerun()
        else:
            st.warning("Please save your preferences first.")

    if st.button("Back to Interests"):
        st.session_state.page = "preferences"
        st.rerun()


elif st.session_state.page == "recommendations":
    st.title("Your Activity Recommendations")

    import pandas as pd
    import ast

    
 
    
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

    @st.cache_data(show_spinner="Filtering activities...")
    def load_activities():
        activities = pd.read_csv(
            "data/processed/activity_dataset.csv"
        )

        activities["category"] = activities["category"].apply(
            parse_categories
        )

        activities = activities[
            activities["category"].apply(is_activity)
        ].copy()

        activities["activity_groups"] = (
            activities["category"].apply(get_activity_groups)
        )

        return activities

    activities = load_activities()

    
    selected_interests = st.session_state.get("interests", [])

    
    def matches_interests(groups):
        if not isinstance(groups, list):
            return False

        return bool(
            set(groups) & set(selected_interests)
        )


    matching_activities = activities[
        activities["activity_groups"].apply(matches_interests)
    ].copy()

    from distance import add_distance_scores

    user_location = (
        st.session_state.latitude,
        st.session_state.longitude
    )

    radius_miles = st.session_state.max_distance

    matching_activities = add_distance_scores(
        matching_activities,
        user_location,
        radius_miles
    )

    from budget import add_budget_scores

    budget_levels = {
        "Free": 0,
        "$": 1,
        "$$": 2,
        "$$$": 3,
        "$$$$": 4,
    }

    max_budget = budget_levels[st.session_state.budget_level]

    matching_activities = add_budget_scores(
        matching_activities,
        max_budget
    )

    from weather import (
        classify_weather_exposure_v2,
        classify_weather_exposure_v3,
    )

    matching_activities["weather_exposure_v2"] = (
        matching_activities["category"].apply(
            lambda categories: classify_weather_exposure_v2(
                ast.literal_eval(categories)
                if isinstance(categories, str)
                else categories if isinstance(categories, list) else []
            )
        )
    )

    weather_results = matching_activities.apply(
        classify_weather_exposure_v3,
        axis=1
    )

    matching_activities["weather_exposure"] = weather_results.apply(
        lambda result: result[0]
    )

    matching_activities["weather_exposure_final"] = (
        matching_activities["weather_exposure"]
    )

    from time_scoring import parse_weekly_hours

    matching_activities["parsed_hours"] = (
        matching_activities["hours"].apply(parse_weekly_hours)
    )

    from time_scoring import generate_context_scores_v3

    selected_date = st.session_state.activity_date
    from datetime import datetime

    selected_time = st.session_state.start_time

    if isinstance(selected_time, str):
        selected_time = datetime.strptime(
            selected_time.strip(), "%I:%M %p"
        ).time()

    from weather import get_weather_forecast, select_activity_forecast

    forecast_data = get_weather_forecast(
        latitude=st.session_state.latitude,
        longitude=st.session_state.longitude,
        api_key=st.secrets["OPENWEATHER_API_KEY"],
    )

    activity_forecast = select_activity_forecast(
        forecast_data=forecast_data,
        activity_date=selected_date,
        start_time=selected_time,
    )

    if activity_forecast is None:
        st.warning(
            "Weather forecasts are unavailable for your selected "
            "activity date and time."
        )
    else:
        st.write(
            "Activity weather:",
            activity_forecast["weather_condition"],
            "| Temperature:",
            activity_forecast["temperature_c"],
            "°C",
        )

    
    if activity_forecast is not None:
        context_scores = generate_context_scores_v3(
            activities=matching_activities,
            weather_condition=activity_forecast["weather_condition"],
            temperature_c=activity_forecast["temperature_c"],
            day=selected_date.strftime("%A"),
            hour=selected_time.hour,
            minute=selected_time.minute,
        )

    else:
        context_scores = generate_context_scores_v3(
            activities=matching_activities,
            weather_condition="clear",
            temperature_c=20,
            day=selected_date.strftime("%A"),
            hour=selected_time.hour,
            minute=selected_time.minute,
        )

        context_scores["weather_score"] = float("nan")


    matching_activities = matching_activities.merge(
        context_scores[
            ["gmap_id", "weather_score", "time_score",
             "time_availability", "context_eligible"]
        ],
        on="gmap_id",
        how="left",
    )

    st.subheader("Scoring Verification")

    score_columns = [
        "name",
        "distance_score",
        "budget_score",
        "weather_score",
        "time_score",
        "time_availability",
    ]

    st.dataframe(
        matching_activities[score_columns].head(20),
        hide_index=True,
    )

    st.write(f"Found {len(matching_activities):,} activities matching your interests.")

    st.dataframe(
        matching_activities[["name", "address", "activity_groups"]].head(20),
        hide_index=True
    )

    if st.button("Back to Context"):
        st.session_state.page = "context"
        st.rerun()
