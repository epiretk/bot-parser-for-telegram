import os
import requests
from bs4 import BeautifulSoup
import json
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import TelegramError
from telegram.ext import Updater, CommandHandler, CallbackContext, CallbackQueryHandler
from telegram.update import Update

# токены
TG_TOKEN = os.getenv('TG_TOKEN') or "токен бота"
TG_CHAT_ID = os.getenv('TG_CHAT_ID') or "айди чата"

bot = Bot(token=TG_TOKEN)

# сылка на олх
OLX_URL = os.getenv('OLX_URL') or "https://www.olx.kz/elektronika/telefony-i-aksesuary/mobilnye-telefony-smartfony/taraz/q-%D1%82%D0%B5%D0%BB%D0%B5%D1%84%D0%BE%D0%BD/?search%5Bphotos%5D=1&search%5Border%5D=relevance:desc"

DATA_FILE = "data.json"


def load_old_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


# парсинг
def parse_olx():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    }
    try:
        r = requests.get(OLX_URL, headers=headers, timeout=10)
        r.raise_for_status()
    except Exception as e:
        print("Ошибка запроса:", e)
        return []

    soup = BeautifulSoup(r.text, "html.parser")
    ads = soup.select("div[data-cy='l-card']")

    results = []
    for ad in ads:
        title = None
        # названия в обьявлениях
        for selector in ["h6", "h2", "span", "div"]:
            tag = ad.select_one(selector)
            if tag and tag.get_text(strip=True):
                title = tag.get_text(strip=True)
                break
        if not title:
            title = "Без названия"

        # цена
        price_tag = ad.select_one("p[data-testid='ad-price']")
        price = price_tag.get_text(strip=True) if price_tag else "Цена не указана"

        # сылка
        link_tag = ad.select_one("a")
        link = "https://www.olx.kz" + link_tag.get("href") if link_tag else "Нет ссылки"

        results.append({
            "title": title,
            "price": price,
            "link": link
        })

    if not results:
        print("Объявлений не найдено.")

    return results



def find_new_items(old, new):
    old_links = {i["link"] for i in old}
    return [i for i in new if i["link"] not in old_links]


def start_command(update: Update, context: CallbackContext):
    chat_id = update.effective_chat.id
    keyboard = [
        [InlineKeyboardButton('Посмотреть все объявления', callback_data='view_all')],
        [InlineKeyboardButton('Посмотреть новые объявления', callback_data='view_new')],
    ]
    reply = InlineKeyboardMarkup(keyboard)
    context.bot.send_message(chat_id=chat_id, text="Выберите действие:", reply_markup=reply)


def handle_callback(update: Update, context: CallbackContext):
    query = update.callback_query
    if not query:
        return
    chat_id = query.message.chat.id
    query.answer()

    old_data = load_old_data()
    current_data = parse_olx()

    if query.data == 'view_all':
        if not current_data:
            context.bot.send_message(chat_id, "Объявлений не найдено.")
            return
        for item in current_data:
            text = f"📝 {item['title']}\n💰 {item['price']}\n🔗 {item['link']}"
            try:
                context.bot.send_message(chat_id, text)
            except TelegramError:
                pass

    elif query.data == 'view_new':
        new_items = find_new_items(old_data, current_data)
        if not new_items:
            context.bot.send_message(chat_id, "Новых объявлений не найдено.")
            return
        for item in new_items:
            text = f"🆕 {item['title']}\n💰 {item['price']}\n🔗 {item['link']}"
            try:
                context.bot.send_message(chat_id, text)
            except TelegramError:
                pass
        save_data(current_data)


def run_bot():
    updater = Updater(token=TG_TOKEN, use_context=True)
    dp = updater.dispatcher
    dp.add_handler(CommandHandler("start", start_command))
    dp.add_handler(CallbackQueryHandler(handle_callback))
    print("Бот запущен")
    updater.start_polling()
    updater.idle()


if __name__ == "__main__":
    run_bot()
