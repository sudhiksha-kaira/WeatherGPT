import sys
import os
import html

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

import streamlit as st

from gtts import gTTS
from streamlit_js_eval import get_geolocation
from groq import Groq
from dotenv import load_dotenv

from utils.weather_api import (
    get_weather,
    get_weather_by_coordinates,
    get_forecast
)

from utils.ai_response import (
    ask_weather_ai
)

from utils.weather_alerts import (
    generate_weather_alerts
)

from utils.voice_input import (
    transcribe_audio
)
from utils.question_classifier import classify_question
import spatial_ui

# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()

GROQ_API_KEY = os.getenv(
    "GROQ_API_KEY"
)

groq_client = Groq(
    api_key=GROQ_API_KEY
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="WeatherGPT - AI Weather Assistant",
    page_icon="Weather",
    layout="wide"
)

# ============================================================
# PROFESSIONAL DASHBOARD STYLE
# ============================================================


def get_weather_icon(condition):
    condition = condition.lower()

    if "thunderstorm" in condition:
        return chr(0x26C8) + chr(0xFE0F)
    elif "rain" in condition or "drizzle" in condition:
        return chr(0x1F327) + chr(0xFE0F)
    elif "snow" in condition:
        return chr(0x2744) + chr(0xFE0F)
    elif "clear" in condition:
        return chr(0x2600) + chr(0xFE0F)
    elif "cloud" in condition:
        return chr(0x2601) + chr(0xFE0F)
    elif "mist" in condition or "fog" in condition or "haze" in condition:
        return chr(0x1F325) + chr(0xFE0F)
    else:
        return chr(0x1F324) + chr(0xFE0F)

# ============================================================
# LANGUAGE LIST
# ============================================================

LANGUAGE_CODES = {

    "English": "en",

    # Indian languages
    "Telugu": "te",
    "Hindi": "hi",
    "Tamil": "ta",
    "Kannada": "kn",
    "Malayalam": "ml",
    "Marathi": "mr",
    "Bengali": "bn",
    "Gujarati": "gu",
    "Punjabi": "pa",
    "Odia": "or",
    "Assamese": "as",
    "Urdu": "ur",

    # European languages
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Italian": "it",
    "Portuguese": "pt",
    "Dutch": "nl",
    "Polish": "pl",
    "Ukrainian": "uk",
    "Greek": "el",
    "Romanian": "ro",
    "Czech": "cs",
    "Hungarian": "hu",
    "Swedish": "sv",
    "Danish": "da",
    "Norwegian": "no",
    "Finnish": "fi",

    # Asian languages
    "Chinese": "zh",
    "Japanese": "ja",
    "Korean": "ko",
    "Thai": "th",
    "Vietnamese": "vi",
    "Indonesian": "id",
    "Malay": "ms",
    "Filipino": "fil",

    # Middle Eastern languages
    "Arabic": "ar",
    "Persian": "fa",
    "Turkish": "tr",
    "Hebrew": "he",

    # Other
    "Swahili": "sw",
    "Afrikaans": "af"
}


# ============================================================
# AI LANGUAGE DETECTION
# ============================================================

def detect_response_language(question):

    language_list = ", ".join(
        [
            f"{name} ({code})"
            for name, code in LANGUAGE_CODES.items()
        ]
    )

    prompt = f"""
You are a language detection assistant.

Determine the language in which the user wants
WeatherGPT to answer.

IMPORTANT:

The user may write a language using English
letters instead of its native script.

Examples:

"Naku Telugu lo answer cheppu"
means the user wants Telugu.

"mujhe Hindi mein jawab do"
means the user wants Hindi.

"answer in Tamil"
means the user wants Tamil.

"please answer in English"
means the user wants English.

Do NOT decide only from the alphabet/script.

Understand the meaning and the user's requested
response language.

Available languages and codes:

{language_list}

User message:

{question}

Return ONLY the two-letter language code.

Examples:

Telugu -> te
Hindi -> hi
English -> en
Spanish -> es

Do not return anything else.
"""

    try:

        response = groq_client.chat.completions.create(

            model="openai/gpt-oss-20b",

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0
        )

        detected_code = (
            response
            .choices[0]
            .message
            .content
            .strip()
            .lower()
        )

        # Clean possible extra text
        detected_code = (
            detected_code
            .replace("`", "")
            .replace(".", "")
            .strip()
        )

        if detected_code in LANGUAGE_CODES.values():

            return detected_code

    except Exception:

        pass

    return "en"


# ============================================================
# GET LANGUAGE NAME
# ============================================================

def get_language_name(language_code):

    for name, code in LANGUAGE_CODES.items():

        if code == language_code:
            return name

    return "English"


# ============================================================
# SESSION STATE
# ============================================================

if "weather" not in st.session_state:
    st.session_state.weather = None

if "forecast" not in st.session_state:
    st.session_state.forecast = None

if "alerts" not in st.session_state:
    st.session_state.alerts = []

if "error" not in st.session_state:
    st.session_state.error = None

if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []



st.markdown(
    """
    <div class="nature-animation">
        <div class="sun-glow"></div>
        <div class="moving-cloud cloud-a"></div>
        <div class="moving-cloud cloud-b"></div>
        <div class="moving-cloud cloud-c"></div>
        <div class="leaf l1"></div>
        <div class="leaf l2"></div>
        <div class="leaf l3"></div>
        <div class="leaf l4"></div>
        <div class="leaf l5"></div>
        <div class="rain-drop r1"></div>
        <div class="rain-drop r2"></div>
        <div class="rain-drop r3"></div>
        <div class="rain-drop r4"></div>
        <div class="rain-drop r5"></div>
        <div class="rain-drop r6"></div>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="weather-scene">
        <div class="sun"></div>
        <div class="cloud cloud-one"></div>
        <div class="cloud cloud-two"></div>
        <div class="cloud cloud-three"></div>
        <div class="spark sp1"></div>
        <div class="spark sp2"></div>
        <div class="spark sp3"></div>
        <div class="spark sp4"></div>
        <div class="spark sp5"></div>
        <div class="particle p1"></div>
        <div class="particle p2"></div>
        <div class="particle p3"></div>
        <div class="particle p4"></div>
        <div class="particle p5"></div>
        <div class="particle p6"></div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.markdown(
    """
    <div style="text-align:center;padding:12px 0 22px;">
        <div style="font-size:52px;">🌦️</div>
        <div style="font-size:23px;font-weight:900;">WeatherGPT</div>
        <div style="font-size:10px;opacity:.60;margin-top:5px;">GLOBAL WEATHER INTELLIGENCE</div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.radio(
    "Navigation",
    ["🏠 Home", "📅 Forecast", "🚨 Weather Alerts", "🤖 AI Assistant", "🌍 Climate Info"],
    label_visibility="collapsed"
)

st.sidebar.markdown(
    """
    <div style="margin-top:25px;padding:14px;border-radius:17px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.12);">
        <div style="font-size:11px;opacity:.58;">POWERED BY</div>
        <div style="font-size:13px;font-weight:800;margin-top:4px;">WeatherGPT AI</div>
        <div style="font-size:10px;opacity:.55;margin-top:4px;">Weather • Forecast • Alerts • Climate</div>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="brand">
        <div class="brand-logo">🌦️</div>
        <div>
            <div class="brand-name">Weather<span>GPT</span></div>
            <div class="brand-subtitle">Conversational AI for Weather Forecasting, Alerts, and Climate Information.</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

from datetime import datetime

page = "Overview"
spatial_ui.render(st.session_state.weather, page)
if st.session_state.weather:
    st.markdown('<nav class="topnav"><a href="#overview" target="_self">Overview</a><a href="#forecast" target="_self">Forecast</a><a href="#alerts" target="_self">Alerts &amp; ML</a><a href="#assistant" target="_self">AI Assistant</a></nav>', unsafe_allow_html=True)

from src.alerts.imd_auto_refresh import ensure_fresh_imd_data

with st.spinner("Checking official IMD district warnings..."):
    imd_refresh_status, imd_refresh_message = ensure_fresh_imd_data() if st.session_state.weather else ("OK", "")

if imd_refresh_status == "FAILED":
    print(imd_refresh_message)  # log only; the warnings panel reports outdated data

now = datetime.now().strftime("%a, %d %b %Y  |  %I:%M %p")
st.markdown(f'<div class="time-pill">{now}</div>', unsafe_allow_html=True)


with st.container(key="location_mode_panel"):
    location_mode = st.radio(
        "Location method",
        ["Search Location", "Use My Location"],
        horizontal=True,
        label_visibility="collapsed"
)

if location_mode == "Search Location":
    st.session_state.pop("geo_done", None)
    with st.container(key="search_location_panel"):
        search_form = st.form("search_form", border=False)
        search_col, button_col = search_form.columns([6, 1.35])
    
        with search_col:
            location = st.text_input(
                "Global search",
                placeholder="Search any city, village, town, or place worldwide...",
                label_visibility="collapsed"
            )
    
        with button_col:
            search_weather = st.form_submit_button("Get Weather", use_container_width=True)

    st.markdown('</div>', unsafe_allow_html=True)

    state = ""
    country = ""

    if search_weather:
        if not location:
            st.warning("Please enter a location.")
        else:
            with st.spinner(chr(0x1F30D) + " Finding location and live weather..."):
                weather, error = get_weather(location, state, country)

            if weather:
                st.session_state.weather = weather
                st.session_state.error = None
                forecast, forecast_error = get_forecast(weather["latitude"], weather["longitude"])
                st.session_state.forecast = forecast or []
                st.session_state.alerts = generate_weather_alerts(forecast) if forecast else []
                if forecast_error:
                    st.warning(f"Forecast warning: {forecast_error}")
                else:
                    st.rerun()
            else:
                st.session_state.weather = None
                st.session_state.forecast = None
                st.session_state.alerts = []
                st.session_state.error = error

else:
    st.markdown(
        '<div class="panel"><div class="panel-title">Current Location</div>'
        '<div style="font-size:12px;color:rgba(255,255,255,.65);">Allow browser location access to get live weather for your current position.</div></div>',
        unsafe_allow_html=True
    )

    # asks the browser for the position as soon as this option is selected
    position = get_geolocation(component_key="geo")
    coords = (position or {}).get("coords")

    if position is None:
        st.info("Getting your location. If the browser asks, choose Allow.")
    elif not coords:
        st.warning("Location is blocked or unavailable. Allow it in your browser, or search for a city.")
    elif st.session_state.get("geo_done") != (coords["latitude"], coords["longitude"]):
            latitude = float(coords["latitude"])
            longitude = float(coords["longitude"])
            st.session_state.geo_done = (coords["latitude"], coords["longitude"])
            with st.spinner("📍 Getting live weather..."):
                weather, error = get_weather_by_coordinates(latitude, longitude)

            if weather:
                st.session_state.weather = weather
                st.session_state.error = None
                forecast, forecast_error = get_forecast(latitude, longitude)
                st.session_state.forecast = forecast or []
                st.session_state.alerts = generate_weather_alerts(forecast) if forecast else []
                if forecast_error:
                    st.warning(f"Forecast warning: {forecast_error}")
                else:
                    st.rerun()
            else:
                st.session_state.weather = None
                st.session_state.forecast = None
                st.session_state.alerts = []
                st.session_state.error = error

if st.session_state.weather:
    weather = st.session_state.weather
    forecast = st.session_state.forecast or []
    alerts = st.session_state.alerts

    location_text = ", ".join(
        part for part in [weather.get("city",""), weather.get("state",""), weather.get("country","")]
        if part
    )

    icon = get_weather_icon(weather["condition"])

    with st.container(key="sec_overview"):
        st.header("Overview", anchor="overview")
        spatial_ui.cinematic(weather, forecast, location_text, get_weather_icon)

        metric_data = [
            ("💧", "Humidity", f'{weather["humidity"]}%'),
            ("💨", "Wind Speed", f'{weather["wind_speed"]} m/s'),
            ("📊", "Pressure", f'{weather["pressure"]} hPa'),
            ("\U0001F321\uFE0F", "Feels Like", f'{weather["feels_like"]:.1f}\u00B0C'),
        ]
    
        metric_cols = st.columns(4)
        for col, (mi, label, value) in zip(metric_cols, metric_data):
            with col:
                st.markdown(
                    f'<div class="panel metric">'
                    f'<div class="metric-icon">{mi}</div>'
                    f'<div class="metric-label">{label}</div>'
                    f'<div class="metric-value">{value}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
    
        spatial_ui.overview_extras(weather, forecast)

    with st.container(key="sec_forecast"):
        st.header("Forecast", anchor="forecast")
        spatial_ui.forecast_view(forecast, get_weather_icon)

    with st.container(key="sec_alerts"):
        st.header("Alerts & ML", anchor="alerts")
        st.markdown(
            '<div class="alerts-panel"><div class="alerts-heading">Weather Alerts</div>',
            unsafe_allow_html=True
        )
        if alerts:
            for alert in alerts[:6]:
                st.markdown(
                    f'<div class="alert-card" style="--c:{"#ff4d5e" if any(k in alert["type"].lower() for k in ("storm","heavy","extreme")) else "#ffb020"}"><div class="alert-title">{html.escape(alert["type"])}</div>'
                    f'<div class="alert-text">{html.escape(alert["message"])}</div></div>',
                    unsafe_allow_html=True
                )
        else:
            st.markdown('<div class="alerts-empty">No significant weather alerts detected.</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Official IMD district warnings - separate from forecast alerts.
        from src.alerts.imd_service import get_imd_warning_for_location

        st.markdown("### Official IMD District Warnings")

        imd_result = get_imd_warning_for_location(
            weather.get("latitude"),
            weather.get("longitude"),
            weather.get("district") or weather.get("city", ""),
            weather.get("country")
        )

        st.caption(
            f"District: {imd_result.get('district') or 'Not resolved'} "
            "| Source: India Meteorological Department"
        )

        if imd_result["status"] == "WARNING":
            st.warning(f"IMD WARNING: {imd_result['warning']}")
        elif imd_result["status"] == "NO WARNING":
            st.success(
                "IMD reports no warning for this district on "
                f"{imd_result['forecast_date']}."
            )
        elif imd_result["status"] == "NOT APPLICABLE":
            st.info(imd_result["warning"])
        else:
            st.info(
                "IMD status: UNKNOWN. "
                + imd_result["warning"]
            )
        st.markdown("### ML Predictions")

        from src.ml.prediction_service import (
            load_predictions,
            get_city_prediction,
            prediction_freshness,
            predict_city_now,
        )

        ml_data, ml_error = load_predictions()

        if ml_error:
            st.warning(ml_error)
        else:
            searched_city = str(weather.get("city", "")).strip()
            ml_prediction = get_city_prediction(ml_data, searched_city)

            estimated = not ml_prediction
            in_india = str(weather.get("country", "")).strip().upper() in ("IN", "INDIA")

            if ml_prediction or in_india:
                ml_status, _ = prediction_freshness(ml_prediction or {})

                if ml_status != "CURRENT":
                    try:
                        with st.spinner("Calculating today's prediction..."):
                            ml_prediction = st.cache_data(ttl=3600, show_spinner=False)(predict_city_now)(
                                searched_city, weather.get("latitude"), weather.get("longitude"))
                        ml_status, _ = prediction_freshness(ml_prediction)
                    except Exception as exc:
                        print(f"ML prediction failed for {searched_city}: {exc}")

                if ml_status != "CURRENT":
                    st.warning("Live weather data for the model is unavailable right now. Please try again later.")
                else:
                    if estimated:
                        st.caption(
                            f"Experimental estimate for {searched_city}: the models were not trained "
                            "on this location, so it may be less accurate. Not an official forecast"
                        )
                    else:
                        st.caption(f"Model estimates for {searched_city}. Not an official forecast")

                    temp_col, rain_col = st.columns(2)

                    with temp_col:
                        st.metric(
                            "Predicted temperature",
                            f'{float(ml_prediction["predicted_temperature_c"]):.1f} °C',
                        )

                    with rain_col:
                        st.metric(
                            "Predicted precipitation",
                            f'{float(ml_prediction["predicted_precipitation_mm"]):.2f} mm',
                        )
            else:
                st.info(
                    f"ML predictions are not available for {searched_city}. "
                    "Estimates cover locations in India only."
                )

    
    with st.container(key="sec_assistant"):
        st.header("AI Assistant", anchor="assistant")
        st.markdown('<div class="panel-title" style="margin-top:25px;">Ask WeatherGPT</div>', unsafe_allow_html=True)
    
        st.markdown(
            '<div class="ai-panel"><div style="font-size:13px;color:rgba(255,255,255,.70);">'
            'Ask about weather, forecasts, climate, rainfall, or weather safety.</div></div>',
            unsafe_allow_html=True
        )
    
        st.markdown('<div class="orb"></div>', unsafe_allow_html=True)
        chips = ["Will it rain today?", "What should I wear?", "Is it safe to travel?"]
        for col, chip in zip(st.columns(3), chips):
            col.button(chip, on_click=st.session_state.update, kwargs={"ai_q": chip, "ask_now": True}, use_container_width=True)

        with st.form("ai_form", border=False):
            question = st.text_input(
                "AI question",
                key="ai_q",
                placeholder="Ask anything about this weather...",
                label_visibility="collapsed"
            )
            asked_typed = st.form_submit_button("✨ Ask WeatherGPT", use_container_width=True)

        st.markdown('<div class="voice-title">🎙️ Voice Question</div>', unsafe_allow_html=True)
    
        audio_input = st.audio_input(
            "Voice question",
            label_visibility="collapsed"
        )
    
        if audio_input:
            with st.spinner("🎙️ Understanding your voice..."):
                voice_text, voice_error = transcribe_audio(audio_input)
    
            if voice_error:
                st.error(f"Voice recognition error: {voice_error}")
            elif voice_text:
                question = voice_text
                st.info(f"{chr(0x1F399)}{chr(0xFE0F)} You said: {voice_text}")
    
        asked_voice = bool(audio_input) and st.button("🎙️ Ask with voice", use_container_width=True)
        if (st.session_state.pop("ask_now", False) or asked_typed or asked_voice) and question:
            with st.spinner(chr(0x1F916) + " WeatherGPT is thinking..."):
                detected_language_code = detect_response_language(question)
                detected_language = get_language_name(detected_language_code)
                question_category = classify_question(question)
                answer = ask_weather_ai(
                    question,
                    weather,
                    forecast,
                    detected_language_code,
                    question_category,
                    st.session_state.conversation_history
                )
    
            st.session_state.conversation_history.append({"role":"user","content":question})
            st.session_state.conversation_history.append({"role":"assistant","content":answer})
    
            st.markdown(
                f'<div class="chat-user"><div class="chat-label">YOU</div>{html.escape(question)}</div>'
                f'<div class="chat-ai"><div class="chat-label">🤖 WEATHERGPT · {detected_language}</div>' 
                f'{html.escape(answer).replace(chr(10), "<br>")}</div>',
                unsafe_allow_html=True
            )
    
            try:
                tts = gTTS(text=answer, lang=detected_language_code, slow=False)
                audio_file = "weather_response.mp3"
                tts.save(audio_file)
                st.audio(audio_file, format="audio/mp3")
            except Exception:
                pass
    
        with st.popover("🕘 History", use_container_width=True):
            if st.session_state.conversation_history:
                st.markdown("### 🕘 Conversation History")
                for message in st.session_state.conversation_history:
                    if message["role"] == "user":
                        st.markdown(
                            f'<div class="chat-user"><div class="chat-label">YOU</div>{html.escape(message["content"])}</div>',
                            unsafe_allow_html=True
                        )
                    else:
                        st.markdown(
                            f'<div class="chat-ai"><div class="chat-label">🤖 WEATHERGPT</div>{html.escape(message["content"]).replace(chr(10), "<br>")}</div>',
                            unsafe_allow_html=True
                        )
                if st.button("🗑️ Clear Conversation", use_container_width=True):
                    st.session_state.conversation_history = []
                    st.rerun()
            else:
                st.markdown(
                    '<div class="history-empty">🕘 No conversation history yet.</div>',
                    unsafe_allow_html=True
                )
    
    st.markdown(
        "<div>\U0001F327\uFE0F WeatherGPT \u00B7 Global Weather Intelligence \u00B7 Powered by AI</div>",
        unsafe_allow_html=True
    )

elif st.session_state.error:

    st.error(
        f"❌ Weather API error: "
        f"{st.session_state.error}"
    )
