# WeatherGPT 🌦️

An AI weather assistant with live conditions, forecasts, official warnings, machine-learning predictions and a chat you can talk to, on an animated background that follows the weather.

**Live app:** https://weathergpt-sudhiksha.streamlit.app/

![WeatherGPT demo](docs/demo.gif)

[Watch the full walkthrough](docs/demo.mp4)

## Screenshots

| Welcome | Live overview |
|---|---|
| ![Welcome screen](docs/entry.png) | ![Overview](docs/overview.png) |
| **UV index and air quality** | **Forecast** |
| ![UV and air quality](docs/air_quality.png) | ![Forecast chart](docs/forecast.png) |
| **Alerts and IMD warnings** | **ML prediction** |
| ![Alerts](docs/alerts.png) | ![ML prediction](docs/ml.png) |
| **AI Assistant** | **Voice question in Telugu** |
| ![AI assistant](docs/assistant.png) | ![Voice question](docs/voice.png) |

## Features

- **Search or locate:** find a city or village, or use your current location.
- **Overview:** temperature, conditions, humidity, wind, pressure, UV index and air quality.
- **Forecast:** 3-hourly trend charts and a day-by-day outlook.
- **Alerts & ML:** forecast-based alerts, India Meteorological Department (IMD) district warnings, and temperature and rainfall predictions.
- **AI Assistant:** typed or voice questions, spoken answers, and multiple languages including English, Hindi and Telugu.
- **Weather-reactive visuals:** rain, snow, storm, heat, night and cloud scenes built with Three.js.

## How it works

```mermaid
flowchart LR
  A[City or current location] --> B[OpenWeather: current and forecast]
  B --> C[Dashboard and rule-based alerts]
  A --> D[IMD district warnings]
  E[Open-Meteo recent daily data] --> F[ML models]
  B --> G[AI assistant on Groq]
  D --> C
  F --> C
```

### Forecast

OpenWeather data in 3-hour steps, shown as the next 24 hours (times in UTC), with temperature and rain-chance charts and expandable daily cards.

### Forecast-based alerts

These are rules applied to the forecast, separate from official warnings:

| Alert | Trigger |
|---|---|
| Heavy rain | rain probability of 70% or more |
| High temperature | 40°C or higher |
| Strong wind | 15 m/s or higher |
| Thunderstorm, snow | present in the forecast conditions |

### IMD district warnings

- Warnings come from the India Meteorological Department's GeoServer, with five days per district.
- The app matches your location to a district.
- Out-of-date data is rejected rather than shown as current.
- Indian locations only. "No warning" is IMD's report for that day, not a guarantee of safe weather.

### Machine learning

| | |
|---|---|
| Task | Next-day temperature and rainfall |
| Temperature model | Linear Regression |
| Rainfall model | Random Forest Regressor |
| Training data in this repo | 91,300 daily rows for 50 cities, 2021 to 2025 |
| Inputs | 80 features: current weather, 1, 2, 3 and 7 day lags, 3 and 7 day averages, season and location |
| Live inputs | Recent daily data from Open-Meteo |

The models were trained on 50 cities. Other Indian locations get a clearly labelled experimental estimate, whose accuracy has not been tested. Negative rainfall predictions are set to zero.

#### Training and evaluation

Data is split by time, so the models are always scored on later dates than they learned from: training 2021 to 2023, validation 2024, test 2025. Linear Regression, Decision Tree, Random Forest and Gradient Boosting were compared with a persistence baseline ("tomorrow equals today").

Test results (2025, 18,250 rows):

| Target | Model | MAE | RMSE | R² |
|---|---|---|---|---|
| Temperature (°C) | **Linear Regression** | 0.61 | 0.83 | 0.977 |
| Temperature (°C) | Persistence baseline | 0.65 | 0.89 | 0.973 |
| Rainfall (mm) | **Random Forest** | 3.29 | 8.51 | 0.346 |
| Rainfall (mm) | Gradient Boosting | 3.02 | 8.88 | 0.289 |
| Rainfall (mm) | Persistence baseline | 3.60 | 10.76 | -0.045 |

Temperature improves only modestly on the baseline. Rainfall is much harder to predict: Random Forest has the lower RMSE and higher R², while Gradient Boosting has the lower MAE.

Full results are in [`reports/ml`](reports/ml). To reproduce them:

```bash
python src/analytics/prepare_ml_dataset.py
python src/analytics/split_ml_dataset.py
python src/analytics/train_weather_models.py
python src/analytics/test_weather_models.py
```

Training overwrites the saved models.

![Monthly weather trends](reports/eda/monthly_weather_trends.png)

The ML and IMD components were first developed in [Weather-GPT-ML](https://github.com/sudhiksha-kaira/Weather-GPT-ML).

## Tech stack

Python, Streamlit, Three.js, Groq (`openai/gpt-oss-20b` and `whisper-large-v3`), OpenWeather, Open-Meteo (UV and air quality), IMD, scikit-learn, gTTS.

## Run locally

```bash
git clone https://github.com/sudhiksha-kaira/WeatherGPT
cd WeatherGPT
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, add your [OpenWeather](https://openweathermap.org/api) and [Groq](https://console.groq.com/keys) keys, then:

```bash
streamlit run app/app.py
```

## Project structure

```
app/          Streamlit app (app.py) and visual design (spatial_ui.py)
utils/        Weather API, AI answers, alerts, voice and question classification
src/alerts/   IMD warning collection and refresh
src/ml/       Live data collection and prediction
src/analytics/  Dataset preparation, training and evaluation
reports/      Model results and data analysis plots
rag/          Small weather knowledge base used by the assistant
models/       Trained scikit-learn models
data/         Village lookup, IMD warnings, predictions and historical weather
```

## Deploy

On [Streamlit Community Cloud](https://share.streamlit.io), set the main file to `app/app.py` and add both API keys under **Secrets**.

## Note

ML predictions are estimates, not official forecasts. For severe weather, follow [IMD](https://mausam.imd.gov.in/) and local authorities.
