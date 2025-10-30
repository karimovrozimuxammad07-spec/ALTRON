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
# 🔑 Токены — берутся из Railway Variables
# =============================
BOT_TOKEN = os.getenv("8423562795:AAEucyAssbf--3Kv-y9fTP_ho9xN6Daqzyw")
OPENAI_API_KEY = os.getenv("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")

# Проверка токенов
if not BOT_TOKEN or not OPENAI_API_KEY:
    raise ValueError("8423562795:AAEucyAssbf--3Kv-y9fTP_ho9xN6Daqzyw")

# =============================
# 📂 Работа с пользователями
# =============================
USERS_FILE = "users.json"

if os.path.exists(USERS_FILE):
    try:
        with open(USERS_FILE, "r") as f:
            users = set(json.load(f))
    except:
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

print("✅ ALTRON запущен и готов к работе!")

# =============================
# 🧠 GPT функция
# =============================
def ask_gpt(prompt: str) -> str:
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Ты дружелюбный помощник по имени ALTRON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ Ошибка GPT: {e}"

# =============================
# 🌤 Погода
# =============================
def get_weather_auto(text):
    try:
        parts = text.lower().split("погода")
        city = parts[1].strip() if len(parts) > 1 else "Andijan"
        res = requests.get(f"https://wttr.in/{quote(city)}?format=3", headers={"User-Agent": "Mozilla/5.0"})
        if "Unknown" not in res.text:
            return f"📍 Погода в {city.title()}: {res.text}"
        return f"⚠️ Город не найден: {city}"
    except Exception as e:
        return f"⚠️ Ошибка погоды: {e}"

# =============================
# 🎬 Поиск YouTube
# =============================
def search_youtube(query):
    try:
        res = requests.get(f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}",
                           headers={"User-Agent": "Mozilla/5.0"}).text
        match = re.search(r"\/watch\?v=(\S{11})", res)
        if match:
            return f"🎬 https://www.youtube.com/watch?v={match.group(1)}"
        return "⚠️ Видео не найдено."
    except Exception as e:
        return f"⚠️ Ошибка YouTube: {e}"

# =============================
# 🔍 Google поиск
# =============================
def search_google(query):
    try:
        res = requests.get(f"https://www.google.com/search?q={query.replace(' ', '+')}",
                           headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(res.text, "html.parser")
        result = soup.find("div", class_="BNeawe vvjwJb AP7Wnd")
        return f"🔎 {result.text}\nhttps://www.google.com/search?q={query}" if result else "⚠️ Ничего не найдено."
    except Exception as e:
        return f"⚠️ Ошибка Google: {e}"

# =============================
# 📩 Команды
# =============================
@bot.message_handler(commands=['start'])
def start_message(message):
    text = (
        "👋 Привет! Я ALTRON GPT 🤖\n\n"
        "🧠 Общайся со мной как с человеком\n"
        "🌤 Погода — 'погода Андижан'\n"
        "🎬 YouTube — 'youtube коты'\n"
        "🔍 Поиск — 'найди GPT'\n\n"
        "Попробуй прямо сейчас!"
    )
    bot.send_message(message.chat.id, text)

@bot.message_handler(commands=['stats'])
def show_stats(message):
    bot.send_message(message.chat.id, f"👥 Пользователей: {len(users)}")

# =============================
# 💬 Обработка всех сообщений
# =============================
@bot.message_handler(func=lambda m: True)
def handle_message(message):
    users.add(message.chat.id)
    save_users()
    text = message.text.strip()
    bot.send_chat_action(message.chat.id, "typing")

    if "погода" in text.lower():
        bot.reply_to(message, get_weather_auto(text))
    elif text.lower().startswith(("youtube", "ютуб")):
        query = text.split(" ", 1)[1] if " " in text else ""
        bot.reply_to(message, search_youtube(query))
    elif text.lower().startswith(("найди", "search")):
        query = text.split(" ", 1)[1] if " " in text else ""
        bot.reply_to(message, search_google(query))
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
