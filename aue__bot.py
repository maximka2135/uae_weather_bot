import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import requests
from datetime import datetime 
import pytz

TELEGRAM_TOKEN = '7969233441:AAGu-kNQxPK2-kiYsUKMA-MSsx9uzaQwvlc'
OPENWEATHER_API_KEY = 'b44f9f16695187c83e8a929d8f01c1c0'

CITIES_EN = {
    "Dubai": {"lat": 25.276987, "lon": 55.296249, "tz": "Asia/Dubai"},
    "Abu Dhabi": {"lat": 24.435884, "lon": 54.377342, "tz": "Asia/Dubai"},
    "Sharjah": {"lat": 25.346292, "lon": 55.420891, "tz": "Asia/Dubai"},
    "Ajman": {"lat": 25.411072, "lon": 55.435410, "tz": "Asia/Dubai"},
    "Ras Al Khaimah": {"lat": 25.789530, "lon": 55.943199, "tz": "Asia/Dubai"},
    "Fujairah": {"lat": 25.128809, "lon": 56.326481, "tz": "Asia/Dubai"},
    "Umm al-Qaiwain": {"lat": 25.564730, "lon": 55.555172, "tz": "Asia/Dubai"},
}

CITIES_RU = {
    "Дубай": {"lat": 25.276987, "lon": 55.296249, "tz": "Asia/Dubai"},
    "Абу-Даби": {"lat": 24.435884, "lon": 54.377342, "tz": "Asia/Dubai"},
    "Шарджа": {"lat": 25.346292, "lon": 55.420891, "tz": "Asia/Dubai"},
    "Аджман": {"lat": 25.411072, "lon": 55.435410, "tz": "Asia/Dubai"},
    "Рас-эль-Хайма": {"lat": 25.789530, "lon": 55.943199, "tz": "Asia/Dubai"},
    "Фуджейра": {"lat": 25.128809, "lon": 56.326481, "tz": "Asia/Dubai"},
    "Умм-эль-Кайвайн": {"lat": 25.564730, "lon": 55.555172, "tz": "Asia/Dubai"},
}

TEXTS = {
    "en": {
        "start_msg": "Hello! Choose your language:",
        "select_city": "Which city are you interested in?",
        "back_btn": "← Back to cities",
        "time": "Local time",
        "temp": "Temperature",
        "feels_like": "Feels like",
        "humidity": "Humidity",
        "weather": "Weather",
        "not_found": "The city was not found.",
        "error": "❌ Couldn't get the data for {city}.\nError: {error}"
    },
    "ru": {
        "start_msg": "Привет! Выберите язык:",
        "select_city": "Какой город вас интересует?",
        "back_btn": "← Назад к городам",
        "time": "Местное время",
        "temp": "Температура",
        "feels_like": "Ощущается как",
        "humidity": "Влажность",
        "weather": "Погода",
        "not_found": "Город не найден.",
        "error": "❌ Не удалось получить данные для {city}.\nОшибка: {error}"
    }
}

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

def get_user_lang(context: ContextTypes.DEFAULT_TYPE):
    return context.user_data.get("lang", "en")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
        [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Hello! Choose your language:", reply_markup=reply_markup)

async def show_city_selection(query, lang):
    cities = CITIES_EN if lang == "en" else CITIES_RU
    texts = TEXTS[lang]
    
    keyboard = [[InlineKeyboardButton(city, callback_data=f"city_{city}")] for city in cities]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(texts["select_city"], reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("lang_"):
        lang = data.split("_")[1]
        context.user_data["lang"] = lang
        await show_city_selection(query, lang)
        return

    if data == "back":
        lang = get_user_lang(context)
        await show_city_selection(query, lang)
        return

    if data.startswith("city_"):
        city_display_name = data[5:]  
        lang = get_user_lang(context)
        cities = CITIES_EN if lang == "en" else CITIES_RU
        texts = TEXTS[lang]

        if city_display_name not in cities:
            await query.edit_message_text(texts["not_found"])
            return

        city_info = cities[city_display_name]
        lat, lon = city_info["lat"], city_info["lon"]

        owm_lang = "ru" if lang == "ru" else "en"
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric&lang={owm_lang}"

        try:
            response = requests.get(url, timeout=10)
            data_json = response.json()
            if response.status_code != 200:
                raise Exception(data_json.get('message', 'API Error'))

            temp = round(data_json["main"]["temp"])
            feels_like = round(data_json["main"]["feels_like"])
            humidity = data_json["main"]["humidity"]
            description = data_json["weather"][0]["description"].capitalize()

            tz = pytz.timezone(city_info["tz"])
            local_time = datetime.now(tz).strftime("%H:%M, %d %B %Y")

            message = (
                f"🏙 <b>{city_display_name}</b>\n\n"
                f"🕒 {texts['time']}: {local_time}\n"
                f"🌡️ {texts['temp']}: {temp}℃\n"
                f"🥵 {texts['feels_like']}: {feels_like}℃\n"
                f"💧 {texts['humidity']}: {humidity}%\n"
                f"🌦️ {texts['weather']}: {description}"
            )

            back_button = [[InlineKeyboardButton(texts["back_btn"], callback_data="back")]]
            reply_markup = InlineKeyboardMarkup(back_button)

            await query.edit_message_text(message, parse_mode="HTML", reply_markup=reply_markup)

        except Exception as e:
            error_msg = texts["error"].format(city=city_display_name, error=str(e))
            await query.edit_message_text(error_msg)
        return

    await query.edit_message_text("Unknown command.")

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.run_polling()

if __name__ == "__main__":
    main()