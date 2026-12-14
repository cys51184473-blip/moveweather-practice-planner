# MoveWeather - Dance Practice Planner

MoveWeather uses the Open-Meteo forecast API to help dancers plan outdoor practice. Choose a city and day to see hourly temperature, rain probability, wind, humidity, and a simple practice-comfort score. The app highlights the highest-scoring hour in the selected forecast.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Data and scoring

Forecast data comes from [Open-Meteo](https://open-meteo.com/). No API key is required. The practice score is a lightweight planning heuristic based on temperature, rain probability, and wind; it is not a safety guarantee.

## Project note

This is an original dance-practice adaptation of the class exercise on using a public weather API. The interface and planning logic are distinct from the reference weather map example.
