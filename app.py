import pandas as pd
import requests
import streamlit as st


FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

LOCATIONS = {
    "Seoul - Hyehwa (SKKU)": (37.5885, 126.9936, "Asia/Seoul"),
    "Busan": (35.1796, 129.0756, "Asia/Seoul"),
    "Daegu": (35.8714, 128.6014, "Asia/Seoul"),
    "Daejeon": (36.3504, 127.3845, "Asia/Seoul"),
    "Gwangju": (35.1595, 126.8526, "Asia/Seoul"),
    "Jeju": (33.4996, 126.5312, "Asia/Seoul"),
    "Berlin": (52.5200, 13.4050, "Europe/Berlin"),
    "Marseille": (43.2965, 5.3698, "Europe/Paris"),
}


st.set_page_config(
    page_title="MoveWeather | Dance Practice Planner",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background: linear-gradient(180deg, #f4f6ff 0%, #fbfcff 45%, #ffffff 100%); }
    .block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1120px; }
    .hero {
        background: linear-gradient(120deg, #18234b 0%, #4e5ba9 65%, #9e8bd7 100%);
        padding: 1.7rem 2rem; border-radius: 20px; color: white; margin-bottom: 1.2rem;
        box-shadow: 0 12px 30px rgba(35, 45, 95, .16);
    }
    .hero h1 { color: white; margin: 0 0 .35rem 0; font-size: 2.15rem; }
    .hero p { color: #e6e9ff; margin: 0; font-size: 1rem; }
    .tip { background: #eef1ff; border-left: 4px solid #5c63c7; padding: .8rem 1rem;
           border-radius: 8px; color: #252d57; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>MoveWeather</h1>
      <p>A weather planner for dancers. Choose a city, check the forecast, and find a better time for outdoor practice.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=900, show_spinner=False)
def get_forecast(latitude: float, longitude: float, timezone: str) -> pd.DataFrame:
    response = requests.get(
        FORECAST_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": (
                "temperature_2m,precipitation_probability,"
                "wind_speed_10m,relative_humidity_2m"
            ),
            "forecast_days": 3,
            "timezone": timezone,
        },
        timeout=15,
    )
    response.raise_for_status()
    hourly = response.json()["hourly"]
    frame = pd.DataFrame(
        {
            "Temperature (C)": hourly["temperature_2m"],
            "Rain chance (%)": hourly["precipitation_probability"],
            "Wind (km/h)": hourly["wind_speed_10m"],
            "Humidity (%)": hourly["relative_humidity_2m"],
        },
        index=pd.to_datetime(hourly["time"]),
    )
    frame.index.name = "Local time"
    return frame


def practice_score(row: pd.Series) -> int:
    """A simple planning score based on rain, temperature, and wind."""
    score = 100.0
    rain = float(row["Rain chance (%)"])
    temperature = float(row["Temperature (C)"])
    wind = float(row["Wind (km/h)"])

    score -= min(55, rain * 0.65)
    if temperature < 8:
        score -= min(28, (8 - temperature) * 2.0)
    elif temperature > 29:
        score -= min(28, (temperature - 29) * 2.0)
    if wind > 20:
        score -= min(20, (wind - 20) * 1.3)
    return max(0, min(100, round(score)))


def practice_note(score: int, rain: float, temperature: float, wind: float) -> tuple[str, str]:
    if rain >= 50:
        return "Indoor practice is the safer plan", "Rain is likely during this hour."
    if temperature < 5 or temperature > 32:
        return "Choose a comfortable indoor space", "The temperature may make outdoor practice uncomfortable."
    if wind >= 35:
        return "Consider moving practice indoors", "Strong wind can affect balance and floor work outdoors."
    if score >= 75:
        return "Good window for outdoor practice", "Conditions look relatively comfortable for movement."
    return "Check the conditions before heading out", "A nearby indoor option may be useful."


left, right = st.columns([1.5, 1])
with left:
    city = st.selectbox("Choose a practice location", list(LOCATIONS.keys()))
with right:
    st.markdown("<div style='height: 1.85rem'></div>", unsafe_allow_html=True)
    st.caption("Forecast updates every 15 minutes. Times are local to the selected city.")

latitude, longitude, timezone = LOCATIONS[city]

try:
    with st.spinner(f"Loading the forecast for {city.split(' - ')[0]}..."):
        forecast = get_forecast(latitude, longitude, timezone)
except (requests.RequestException, KeyError, ValueError) as error:
    st.error("The weather service is temporarily unavailable. Please try again shortly.")
    st.caption(f"Service detail: {type(error).__name__}")
    st.stop()

forecast = forecast.dropna()
if forecast.empty:
    st.warning("No forecast data is available for this location right now.")
    st.stop()

local_now = pd.Timestamp.now(tz=timezone).tz_localize(None)
upcoming = forecast.loc[forecast.index >= local_now]
current = upcoming.iloc[0] if not upcoming.empty else forecast.iloc[0]
available_days = list(dict.fromkeys(forecast.index.strftime("%Y-%m-%d")))
today_key = local_now.strftime("%Y-%m-%d")
default_day = today_key if today_key in available_days else available_days[0]

selected_day = st.selectbox(
    "Forecast day",
    available_days,
    index=available_days.index(default_day),
)
day_data = forecast.loc[forecast.index.strftime("%Y-%m-%d") == selected_day].copy()
if day_data.empty:
    st.warning("No hourly forecast is available for this day.")
    st.stop()

day_data["Practice score"] = day_data.apply(practice_score, axis=1)
best_hour = day_data["Practice score"].idxmax()
best_conditions = day_data.loc[best_hour]
score = practice_score(current)
note_title, note_detail = practice_note(
    score,
    float(current["Rain chance (%)"]),
    float(current["Temperature (C)"]),
    float(current["Wind (km/h)"]),
)

st.subheader(f"{city} - Current conditions")
metrics = st.columns(4)
metrics[0].metric("Temperature", f"{current['Temperature (C)']:.1f} C")
metrics[1].metric("Rain chance", f"{current['Rain chance (%)']:.0f}%")
metrics[2].metric("Wind", f"{current['Wind (km/h)']:.0f} km/h")
metrics[3].metric("Humidity", f"{current['Humidity (%)']:.0f}%")

score_col, note_col = st.columns([1, 2])
with score_col:
    st.metric("Outdoor practice score", f"{score}/100")
with note_col:
    st.markdown(f"<div class='tip'><strong>{note_title}</strong><br>{note_detail}</div>", unsafe_allow_html=True)

st.subheader(f"Best outdoor practice window - {selected_day}")
st.write(
    f"**{best_hour.strftime('%H:%M')}** | {best_conditions['Temperature (C)']:.1f} C | "
    f"{best_conditions['Rain chance (%)']:.0f}% rain chance | "
    f"{best_conditions['Wind (km/h)']:.0f} km/h wind | "
    f"Score {best_conditions['Practice score']}/100"
)

temperature_col, rain_col, score_col = st.columns(3)
with temperature_col:
    st.markdown("#### Temperature")
    st.line_chart(day_data[["Temperature (C)"]], height=280)
with rain_col:
    st.markdown("#### Rain chance")
    st.bar_chart(day_data[["Rain chance (%)"]], height=280)
with score_col:
    st.markdown("#### Practice comfort by hour")
    st.area_chart(day_data[["Practice score"]], height=280)

with st.expander("View hourly forecast details"):
    details = day_data.copy()
    details.index = details.index.strftime("%H:%M")
    st.dataframe(details, use_container_width=True)

st.caption(
    "Data: Open-Meteo (https://open-meteo.com). The practice score is a simple planning aid "
    "based on temperature, rain probability, and wind; use local conditions and your own judgment."
)
