from streamlit_geolocation import streamlit_geolocation

import streamlit as st

from activity_filter import is_activity, get_activity_groups

import requests

from src.bpr import (
    load_bpr_model,
    generate_bpr_scores,
    normalize_bpr_scores
)

from src.popularity_reranker import popularity_rerank_integrated

@st.cache_resource(show_spinner="Loading recommendation model...")
def get_bpr_model():
    return load_bpr_model("models")

@st.cache_data(show_spinner="Loading popularity data...")
def load_popularity_data():
    import pandas as pd

    popularity_groups = pd.read_csv(
        "data/processed/activity_popularity_groups.csv",
        dtype={"gmap_id": str}
    )

    popularity_profiles = pd.read_csv(
        "data/processed/user_popularity_profiles.csv",
        dtype={"user_id": str}
    )

    return popularity_groups, popularity_profiles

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

        if user_type == "Existing User":
            st.session_state.page = "existing_user"
        else:
            st.session_state.page = "preferences"

        st.rerun()

elif st.session_state.page == "existing_user":

    st.title("Welcome Back")

    st.write(
        "Enter your existing User ID to receive "
        "personalized activity recommendations."
    )

    user_id = st.text_input("User ID")

    if st.button("Continue", type="primary"):

        user_id = user_id.strip()

        if not user_id:
            st.warning("Please enter your User ID.")

        else:
            bpr_model = get_bpr_model()
            model_user_ids = bpr_model[2]

            if user_id in model_user_ids:
                st.session_state.user_id = user_id
                st.session_state.page = "preferences"
                st.rerun()

            else:
                st.error("User ID not found. Please try again.")

    if st.button("Back"):
        st.session_state.page = "welcome"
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
        "Sightseeing & Attractions",
        "Shopping & Leisure",
        "Wellness & Relaxation"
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

   
    @st.cache_data(show_spinner="Loading activities...")
    def load_activities():
        activities = pd.read_csv("data/processed/activity_dataset_refined.csv")

        activities = activities.drop_duplicates().reset_index(drop=True)

        activities["category"] = activities["category"].apply(
            parse_categories
        )

        activities["activity_groups"] = activities["activity_groups"].apply(
            parse_categories
        )

        return activities

    activities = load_activities()

    if st.session_state.get("user_type") == "Existing User":

        bpr_model = get_bpr_model()

        bpr_scores = generate_bpr_scores(
            st.session_state.user_id,
            *bpr_model
        )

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

    if st.session_state.get("user_type") == "Existing User":

        matching_activities = matching_activities.merge(
            bpr_scores,
            on="gmap_id",
            how="inner",
            validate="many_to_one"
        )

        if matching_activities.empty:
            st.warning(
                "No activities with personalized scores "
                "match your selected interests."
            )
            st.stop()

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

    matching_activities = matching_activities[
        matching_activities["distance_score"] >= 0
    ].copy()

    if matching_activities.empty:
        st.warning(
            "No matching activities within your selected "
            "travel distance. Please increase your distance."
        )

        if st.button("Back to Context"):
            st.session_state.page = "context"
            st.rerun()

        st.stop()

    if st.session_state.get("user_type") == "Existing User":

        matching_activities = matching_activities.sort_values(
            by=["bpr_score", "gmap_id"],
            ascending=[False, True]
        ).head(200).copy()

        matching_activities = normalize_bpr_scores(
            matching_activities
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

    if st.session_state.get("user_type") == "Existing User":

        combined_weights = {
            "bpr_normalized": 0.45,
            "weather_score": 0.05,
            "time_score": 0.35,
            "distance_score": 0.10,
            "budget_score": 0.05
        }

        weighted_scores = pd.Series(
            0.0, index=matching_activities.index
        )

        available_weights = pd.Series(
            0.0, index=matching_activities.index
        )

        for column, weight in combined_weights.items():

            valid_scores = matching_activities[column].notna()

            weighted_scores += (
                matching_activities[column].fillna(0) * weight
            )

            available_weights += valid_scores.astype(float) * weight

        matching_activities["combined_score"] = (
            weighted_scores / available_weights.replace(0, float("nan"))
        )

    matching_activities = matching_activities[
        matching_activities["time_availability"]
        .ne("closed").fillna(True)
    ].copy()

    if matching_activities.empty:
        st.warning(
            "No eligible activities remain for "
            "your selected date and time."
        )

        if st.button("Back to Context"):
            st.session_state.page = "context"
            st.rerun()

        st.stop()

    if st.session_state.get("user_type") == "Existing User":

        popularity_groups, popularity_profiles = load_popularity_data()

        matching_activities = matching_activities.merge(
            popularity_groups,
            on="gmap_id",
            how="left",
            validate="many_to_one"
        )

    if st.session_state.get("user_type") == "Existing User":

        user_profile = popularity_profiles[
            popularity_profiles["user_id"]
            == st.session_state.user_id
        ]

        if len(user_profile) != 1:
            st.error("A unique user popularity profile was not found.")
            st.stop()

        profile_columns = [
            "long_tail_preference",
            "mid_tail_preference",
            "popular_preference"
        ]

        for column in profile_columns:
            matching_activities[column] = user_profile[column].iloc[0]

    if st.session_state.get("user_type") == "Existing User":

        reranking_candidates = matching_activities.sort_values(
            "gmap_id"
        ).reset_index(drop=True)

        final_recommendations = popularity_rerank_integrated(
            reranking_candidates,
            lambda_weight=0.20,
            k=min(10, len(reranking_candidates)),
            relevance_column="combined_score"
        )

    if st.session_state.get("user_type") == "New User":

        context_weights = {
            "weather_score": 0.05,
            "time_score": 0.35,
            "distance_score": 0.10,
            "budget_score": 0.05
        }

        weighted_scores = pd.Series(
            0.0, index=matching_activities.index
        )

        available_weights = pd.Series(
            0.0, index=matching_activities.index
        )

        for column, weight in context_weights.items():

            valid_scores = matching_activities[column].notna()

            weighted_scores += (
                matching_activities[column].fillna(0) * weight
            )

            available_weights += valid_scores.astype(float) * weight

        matching_activities["combined_score"] = (
            weighted_scores / available_weights.replace(0, float("nan"))
        )

    if st.session_state.get("user_type") == "New User":

        final_recommendations = matching_activities.sort_values(
            by=["combined_score", "gmap_id"],
            ascending=[False, True]
        ).head(10).copy()

        final_recommendations["reranked_rank"] = range(
            1, len(final_recommendations) + 1
        )

    st.subheader("Your Recommended Activities")

    st.write(
        f"Showing {len(final_recommendations)} recommended activities "
        f"from {len(matching_activities):,} eligible candidates."
    )

    for _, activity in final_recommendations.iterrows():

        with st.container(border=True):

            st.subheader(
                f"{int(activity['reranked_rank'])}. {activity['name']}"
            )

            st.caption(
                " | ".join(activity["activity_groups"])
            )

            address = activity["address"]

            if pd.notna(address):

                address = str(address)
                name_prefix = str(activity["name"]) + ", "

                if address.startswith(name_prefix):
                    address = address[len(name_prefix):]

                st.write(f"**Address:** {address}")

            else:
                st.write("**Address:** Unavailable")

            col1, col2 = st.columns(2)

            with col1:

                rating = activity["avg_rating"]
                reviews = activity["num_of_reviews"]

                if pd.notna(rating):
                    st.write(f"**Rating:** {rating:.1f}/5")
                else:
                    st.write("**Rating:** Unavailable")

                if pd.notna(reviews):
                    st.write(f"**Reviews:** {int(reviews):,}")

                st.write(
                    f"**Distance (straight-line):** "
                    f"{activity['distance_miles']:.2f} miles"
                )

            with col2:

                price = activity["price"]

                if pd.notna(price):
                    st.write(f"**Price:** {price}")
                else:
                    st.write("**Price:** Information unavailable")

                availability = activity["time_availability"]

                if availability == "open":
                    st.success("Expected to be open during selected time")
                elif availability == "closed":
                    st.error("Closed during selected time")
                else:
                    st.warning("Opening hours unverified")

            if pd.notna(activity["url"]):
                st.link_button(
                    "View on Google Maps",
                    str(activity["url"])
                )

    if st.button("Back to Context"):
        st.session_state.page = "context"
        st.rerun()