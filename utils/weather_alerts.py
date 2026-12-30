from datetime import datetime


def _format_forecast_time(value):
    try:
        parsed = datetime.fromisoformat(str(value))
        return parsed.strftime("%d %b %Y, %I:%M %p")
    except (TypeError, ValueError):
        return str(value)


from collections import defaultdict


def generate_weather_alerts(forecast):

    if not forecast:
        return []

    grouped_alerts = defaultdict(list)

    for item in forecast:

        temperature = float(item.get("temperature", 0) or 0)
        wind_speed = float(item.get("wind_speed", 0) or 0)
        rain_probability = float(item.get("rain_probability", 0) or 0)

        condition = str(item.get("condition", "")).lower()
        forecast_datetime = str(item.get("datetime", "Unknown time"))

        # Heavy rain
        if rain_probability >= 0.70:
            grouped_alerts["Heavy Rain Alert"].append({
                "datetime": forecast_datetime,
                "value": rain_probability
            })

        # High temperature
        if temperature >= 40:
            grouped_alerts["High Temperature Alert"].append({
                "datetime": forecast_datetime,
                "value": temperature
            })

        # Strong wind
        if wind_speed >= 15:
            grouped_alerts["Strong Wind Alert"].append({
                "datetime": forecast_datetime,
                "value": wind_speed
            })

        # Thunderstorm
        if "thunderstorm" in condition or "storm" in condition:
            grouped_alerts["Thunderstorm Alert"].append({
                "datetime": forecast_datetime
            })

        # Snow
        if "snow" in condition:
            grouped_alerts["Snow Alert"].append({
                "datetime": forecast_datetime
            })

    alert_details = {
        "Heavy Rain Alert": {
            "emoji": "🌧️",
            "message": "Peak rain probability"
        },
        "High Temperature Alert": {
            "emoji": "🌡️",
            "message": "Maximum forecast temperature"
        },
        "Strong Wind Alert": {
            "emoji": "💨",
            "message": "Maximum forecast wind speed"
        },
        "Thunderstorm Alert": {
            "emoji": "⛈️",
            "message": "Thunderstorm conditions"
        },
        "Snow Alert": {
            "emoji": "❄️",
            "message": "Snow conditions"
        }
    }

    alerts = []

    for alert_name, occurrences in grouped_alerts.items():

        times = list(dict.fromkeys(
            item["datetime"] for item in occurrences
        ))

        start_time = times[0]
        end_time = times[-1]

        count = len(times)
        details = alert_details[alert_name]

        display_start = _format_forecast_time(start_time)
        display_end = _format_forecast_time(end_time)

        period = (
            f"Forecast time: {display_start}"
            if count == 1
            else (
                f"Forecast period: {display_start} to {display_end} "
                f"({count} intervals)"
            )
        )

        if alert_name == "Heavy Rain Alert":
            peak = max(item["value"] for item in occurrences)
            message = (
                f"Peak rain probability: {peak * 100:.0f}%. "
                f"{period}. Carry an umbrella and plan outdoor "
                "activities carefully."
            )

        elif alert_name == "High Temperature Alert":
            peak = max(item["value"] for item in occurrences)
            message = (
                f"Temperature may reach {peak:.1f} °C. "
                f"{period}. Stay hydrated and avoid prolonged "
                "exposure to heat."
            )

        elif alert_name == "Strong Wind Alert":
            peak = max(item["value"] for item in occurrences)
            message = (
                f"Wind speed may reach {peak:.1f} m/s. "
                f"{period}. Take care outdoors and secure loose objects."
            )

        elif alert_name == "Thunderstorm Alert":
            message = (
                f"Thunderstorm conditions are forecast. {period}. "
                "Avoid exposed outdoor areas during the storm."
            )

        else:
            message = (
                f"Snow is forecast. {period}. "
                "Take appropriate precautions while travelling."
            )

        alerts.append({
            "type": f"{details['emoji']} {alert_name}",
            "datetime": start_time,
            "end_datetime": end_time,
            "occurrences": count,
            "message": message
        })

    return alerts
