# WeatherGPT 🌦️

An AI weather assistant with live conditions, forecasts, official warnings, machine-learning predictions and a chat you can talk to, on an animated background that follows the weather.

**Live app:** https://weathergpt-sudhiksha.streamlit.app/

## Features

- **Search or locate:** find a city or village, or use your current location.
- **Overview:** temperature, conditions, humidity, wind, pressure, UV index and air quality.
- **Forecast:** 3-hourly trend charts and a day-by-day outlook.
- **Alerts & ML:** forecast-based alerts, India Meteorological Department (IMD) district warnings, and temperature and rainfall predictions.
- **AI Assistant:** typed or voice questions, spoken answers, and multiple languages including English, Hindi and Telugu.
- **Weather-reactive visuals:** rain, snow, storm, heat, night and cloud scenes built with Three.js.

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
rag/          Small weather knowledge base used by the assistant
models/       Trained scikit-learn models
data/         Village lookup, IMD warnings, predictions and historical weather
```

## Deploy

On [Streamlit Community Cloud](https://share.streamlit.io), set the main file to `app/app.py` and add both API keys under **Secrets**.

## Note

ML predictions are estimates, not official forecasts. For severe weather, follow [IMD](https://mausam.imd.gov.in/) and local authorities.
