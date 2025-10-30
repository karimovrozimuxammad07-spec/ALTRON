import telebot
from telebot import types
import requests
import re
from bs4 import BeautifulSoup
from openai import OpenAI
import json
import os
import time
from urllib.parse import quote

# =============================
# 🔑 Токены (добавь свои через Railway Variables)
# =============================
BOT_TOKEN = os.getenv("8423562795:AAEucyAssbf--3Kv-y9fTP_ho9xN6Daqzyw")
OPENAI_API_KEY = os.getenv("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")

# Проверка токенов
if not BOT_TOKEN or not OPENAI_API_KEY:
    raise ValueError("❌ BOT_TOKEN или OPENAI_API_KEY не установлены в переменных окружения Railway!")

# =============================
# 📂 Файл для хранения пользователей
# =============================
USERS_FILE = "users.json"

# Загружаем пользователей
if os.path.exists(USERS_FILE):
    with open(USERS_FILE, "r") as f:
        try:
            users = set(json.load(f))
        except json.JSONDecodeError:
            users = set()
else:
    users = set()

def save_users():
    with open(USERS_FILE, "w") as f:
        json.dump(list(users), f)

# =============================
# 🤖 Инициализация
# =============================
bot = telebot.TeleBot(BOT_TOKEN)
client = OpenAI(api_key=OPENAI_API_KEY)

# =============================
# 🧠 GPT ответ
# =============================
def ask_gpt(prompt: str) -> str:
    try:
        system_prompt = (
            "Ты — дружелюбный помощник по имени ALTRON. "
            "Отвечай естественно, коротко и понятно. Без фраз 'как ИИ-модель'."
        )
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ Ошибка GPT: {e}"

# =============================
# 🌦 Погода
# =============================
def get_weather_auto(message_text):
    try:
        parts = message_text.lower().split("погода")
        city = parts[1].strip() if len(parts) > 1 and parts[1].strip() else "Andijan"
        url = f"https://wttr.in/{quote(city)}?format=3"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if res.status_code == 200 and "Unknown location" not in res.text:
            return f"📍 Погода для {city.title()}: {res.text}"
        else:
            return f"⚠️ Не удалось получить погоду для города {city}"
    except Exception as e:
        return f"⚠️ Ошибка погоды: {e}"

# =============================
# 🎬 YouTube поиск
# =============================
def search_youtube(query):
    try:
        query = query.replace(" ", "+")
        res = requests.get(f"https://www.youtube.com/results?search_query={query}",
                           headers={"User-Agent": "Mozilla/5.0"}).text
        match = re.search(r"\/watch\?v=(\S{11})", res)
        if match:
            return f"🎬 https://www.youtube.com/watch?v={match.group(1)}"
        return "⚠️ Видео не найдено."
    except Exception as e:
        return f"⚠️ Ошибка поиска: {e}"

# =============================
# 🔍 Google поиск
# =============================
def search_google(query):
    try:
        query = query.replace(" ", "+")
        url = f"https://www.google.com/search?q={query}"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(res.text, "html.parser")
        result = soup.find("div", class_="BNeawe vvjwJb AP7Wnd")
        if result:
            return f"🔎 {result.text}\nСсылка: {url}"
        else:
            return "⚠️ Ничего не найдено."
    except Exception as e:
        return f"⚠️ Ошибка поиска: {e}"

# =============================
# 📩 Команды
# =============================
@bot.message_handler(commands=['start'])
def start_message(message):
    user_id = message.chat.id
    welcome_text = (
        "👋 Привет! Я ALTRON GPT — твой умный помощник 🤖\n\n"
        "🧠 Общайся со мной как с человеком\n"
        "🌤 Напиши: погода Андижан\n"
        "🎬 Напиши: youtube коты\n"
        "🔍 Напиши: найди что такое ИИ\n\n"
        "Попробуй прямо сейчас!"
    )

    if os.path.exists("KUAF_GPT_logo.jpg"):
        with open("KUAF_GPT_logo.jpg", "rb") as photo:
            bot.send_photo(user_id, photo, caption=welcome_text)
    else:
        bot.send_message(user_id, welcome_text)

@bot.message_handler(commands=["stats"])
def show_stats(message):
    bot.send_message(message.chat.id, f"👥 Пользователей: {len(users)}")

# =============================
# 💬 Обработка сообщений
# =============================
@bot.message_handler(func=lambda message: True)
def handle_message(message):
    users.add(message.chat.id)
    save_users()
    text = message.text.strip()
    bot.send_chat_action(message.chat.id, "typing")

    if "погода" in text.lower():
        bot.reply_to(message, get_weather_auto(text))
    elif text.lower().startswith(("youtube", "ютуб")):
        bot.reply_to(message, search_youtube(text))
    elif text.lower().startswith(("найди", "search")):
        bot.reply_to(message, search_google(text))
    else:
        bot.reply_to(message, ask_gpt(text))

# =============================
# 🚀 Запуск
# =============================
if __name__ == "__main__":
    while True:
        try:
            bot.polling(non_stop=True, interval=0, timeout=60)
        except Exception as e:
            print(f"[Ошибка] {e}")
            time.sleep(5)
