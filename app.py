import os
import telebot
from telebot import types
from flask import Flask, request
import datetime
import json

# --- НАСТРОЙКИ ---
TOKEN = os.environ.get('TELEGRAM_TOKEN', "9074741910:AAFfkP8zdINw5BTjgUPSm_EYfokxQKY9aM8")
SECRET_KEY = "d6cf86613f983885146d782f93f460f6"
ADMIN_ID = 6086206057

bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

STARTED_FILE = "started_users.json"
BOOKINGS_FILE = "bookings.json"
REVIEWS_FILE = "reviews.json"
TIME_SLOTS = ["10:00", "12:00", "14:00", "16:00"]

# --- ФУНКЦИИ РАБОТЫ С ФАЙЛАМИ ---
def get_bookings():
    try:
        with open(BOOKINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_bookings(bookings):
    with open(BOOKINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(bookings, f, ensure_ascii=False)

def get_reviews():
    try:
        with open(REVIEWS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_reviews(reviews):
    with open(REVIEWS_FILE, "w", encoding="utf-8") as f:
        json.dump(reviews, f, ensure_ascii=False)

def check_reminders():
    try:
        with open("reminders.json", "r", encoding="utf-8") as f:
            reminders = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return

    now = datetime.datetime.now().strftime("%H:%M")
    updated_reminders = []
    for r in reminders:
        if r['time'] == now:
            try:
                bot.send_message(r['chat_id'], f"⏰ Напоминание: {r['text']}")
            except Exception as e:
                print(f"Ошибка: {e}")
        else:
            updated_reminders.append(r)
    with open("reminders.json", "w", encoding="utf-8") as f:
        json.dump(updated_reminders, f, ensure_ascii=False)

# --- КОМАНДЫ И КНОПКИ ---
@bot.message_handler(commands=['start'])
def start_message(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_list = types.KeyboardButton("📋 Мои дела")
    btn_clear = types.KeyboardButton("🗑 Очистить всё")
    btn_timers = types.KeyboardButton("⏰ Мои таймеры")
    btn_clear_timers = types.KeyboardButton("🚫 Удалить таймеры")
    
    if message.chat.id == ADMIN_ID:
        btn_admin = types.KeyboardButton("👑 Очистить расписание")
        markup.add(btn_list, btn_clear, btn_timers, btn_clear_timers, btn_admin)
    else:
        markup.add(btn_list, btn_clear, btn_timers, btn_clear_timers)
    
    inline_markup = types.InlineKeyboardMarkup()
    btn_contact = types.InlineKeyboardButton("👉 Написать разработчику", url="https://t.me/XDFUNNS")
    btn_reviews = types.InlineKeyboardButton("⭐ Отзывы", callback_data="show_reviews")
    inline_markup.add(btn_contact, btn_reviews)

    try:
        with open(STARTED_FILE, "r", encoding="utf-8") as f:
            started_users = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        started_users = []

    if message.chat.id not in started_users:
        bot.send_message(message.chat.id, "Привет! Напиши мне /remind 15:30 купить хлеб, и я тебе напомню про это.\n\nА если хочешь записаться или посмотреть визитку, напиши /demo или /booking", reply_markup=markup)
        bot.send_message(message.chat.id, "Связаться с разработчиком или посмотреть отзывы:", reply_markup=inline_markup)
        started_users.append(message.chat.id)
        with open(STARTED_FILE, "w", encoding="utf-8") as f:
            json.dump(started_users, f)
    else:
        bot.send_message(message.chat.id, "С возвращением! Выбери действие:", reply_markup=markup)
        bot.send_message(message.chat.id, "Связаться с разработчиком или посмотреть отзывы:", reply_markup=inline_markup)

@bot.message_handler(commands=['demo'])
def demo_message(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_price = types.InlineKeyboardButton("💰 Прайс-лист", callback_data="demo_price")
    btn_works = types.InlineKeyboardButton("📸 Мои работы", url="https://instagram.com")
    btn_book = types.InlineKeyboardButton("📅 Записаться", callback_data="start_booking")
    btn_contact = types.InlineKeyboardButton("👉 Написать мне", url="https://t.me/XDFUNNS")
    markup.add(btn_price, btn_works, btn_book, btn_contact)
    bot.send_message(message.chat.id, "Привет! Я мастер. Выбери, что тебя интересует:", reply_markup=markup)

@bot.message_handler(commands=['booking'])
def start_booking(message):
    show_booking_menu(message.chat.id)

def show_booking_menu(chat_id):
    markup = types.InlineKeyboardMarkup()
    times = TIME_SLOTS
    bookings = get_bookings()
    
    for time in times:
        if time in bookings:
            if bookings[time] == chat_id:
                btn_text = f"✅ {time} (Твоя запись)"
                callback_data = f"manage_{time}"
            else:
                btn_text = f"❌ {time} (Занято)"
                callback_data = "busy_slot"
        else:
            btn_text = f"✅ {time} (Свободно)"
            callback_data = f"book_{time}"
        
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=callback_data))
        
    bot.send_message(chat_id, "Выберите время для записи:", reply_markup=markup)

@bot.message_handler(commands=['cancel'])
def cancel_booking_menu(message):
    bookings = get_bookings()
    user_bookings = {time: chat_id for time, chat_id in bookings.items() if chat_id == message.chat.id}
    
    if not user_bookings:
        bot.send_message(message.chat.id, "У вас нет активных записей.")
        return
        
    markup = types.InlineKeyboardMarkup()
    for time in user_bookings.keys():
        markup.add(types.InlineKeyboardButton(f"❌ Отменить {time}", callback_data=f"cancel_{time}"))
        
    bot.send_message(message.chat.id, "Ваши записи (нажмите, чтобы отменить):", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_worker(call):
    if call.data == "start_booking":
        show_booking_menu(call.message.chat.id)
        bot.answer_callback_query(call.id)

    elif call.data == "busy_slot":
        bot.answer_callback_query(call.id, "Это время уже занято, выберите другое.")
    
    elif call.data.startswith("book_"):
        time = call.data.split("_")[1]
        bookings = get_bookings()
        
        if time in bookings:
            bot.answer_callback_query(call.id, "Ой! Кто-то только что занял это время.")
            return
            
        bookings[time] = call.message.chat.id
        save_bookings(bookings)
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.send_message(call.message.chat.id, f"🎉 Вы успешно записаны на {time}!")
    
    elif call.data.startswith("manage_"):
        time = call.data.split("_")[1]
        markup = types.InlineKeyboardMarkup()
        btn_yes = types.InlineKeyboardButton("✅ Да, отменить", callback_data=f"cancel_{time}")
        btn_no = types.InlineKeyboardButton("❌ Нет, оставить", callback_data="close_menu")
        markup.add(btn_yes, btn_no)
        
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, 
                              text=f"Вы уверены, что хотите отменить запись на {time}?", reply_markup=markup)

    elif call.data.startswith("cancel_"):
        time = call.data.split("_")[1]
        bookings = get_bookings()
        
        if bookings.get(time) == call.message.chat.id:
            del bookings[time]
            save_bookings(bookings)
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, 
                                  text=f"✅ Запись на {time} отменена! Время снова свободно.")
        else:
            bot.answer_callback_query(call.id, "Ошибка: это не ваша запись.")

    elif call.data == "close_menu":
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id, "Хорошо, запись осталась.")

    elif call.data == "demo_price":
        bot.send_message(call.message.chat.id, "Мои услуги:\n\n💅 Маникюр — 50 BYN\n💅 Педикюр — 60 BYN")

    # --- ОТЗЫВЫ ---
    elif call.data == "show_reviews":
        reviews = get_reviews()
        if not reviews:
            text = "Пока нет отзывов. Будьте первым!"
        else:
            avg = sum(r['rating'] for r in reviews) / len(reviews)
            text = f"⭐ Средняя оценка: {avg:.1f}\n\n"
            # Показываем последние 3 отзыва
            for r in reviews[-3:]:
                text += f"👤 {r['name']}: {r['rating']}⭐ — {r['text']}\n\n"
        
        markup = types.InlineKeyboardMarkup()
        btn_write = types.InlineKeyboardButton("✍️ Оставить отзыв", callback_data="write_review")
        markup.add(btn_write)
        bot.send_message(call.message.chat.id, text, reply_markup=markup)

    elif call.data == "write_review":
        markup = types.InlineKeyboardMarkup(row_width=5)
        for i in range(1, 6):
            markup.add(types.InlineKeyboardButton(str(i) + "⭐", callback_data=f"rate_{i}"))
        bot.send_message(call.message.chat.id, "Оцените нас от 1 до 5:", reply_markup=markup)

    elif call.data.startswith("rate_"):
        rating = int(call.data.split("_")[1])
        # Сохраняем оценку во временный файл (или в память)
        # Для простоты сохраняем в reviews.json сразу с текстом-заглушкой
        reviews = get_reviews()
        reviews.append({"name": call.from_user.first_name, "rating": rating, "text": "Спасибо за оценку!"})
        save_reviews(reviews)
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, 
                              text=f"Спасибо! Ваша оценка {rating}⭐ сохранена.")

# --- АДМИН-ПАНЕЛЬ ---
@bot.message_handler(func=lambda message: message.text == "👑 Очистить расписание")
def admin_clear_bookings(message):
    if message.chat.id == ADMIN_ID:
        with open(BOOKINGS_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f)
        bot.send_message(message.chat.id, "👑 Все записи удалены! Расписание снова свободно.")
    else:
        bot.send_message(message.chat.id, "У вас нет прав для этого действия.")

# --- ОСТАЛЬНЫЕ ФУНКЦИИ ---
@bot.message_handler(commands=['remind'])
def set_reminder(message):
    try:
        parts = message.text.split(maxsplit=2)
        if len(parts) < 3:
            bot.send_message(message.chat.id, "Формат: /remind ЧЧ:ММ Текст")
            return
        time_str = parts[1]
        text = parts[2]
        datetime.datetime.strptime(time_str, "%H:%M")
        try:
            with open("reminders.json", "r", encoding="utf-8") as f:
                reminders = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            reminders = []
        reminders.append({"chat_id": message.chat.id, "time": time_str, "text": text})
        with open("reminders.json", "w", encoding="utf-8") as f:
            json.dump(reminders, f, ensure_ascii=False)
        bot.send_message(message.chat.id, f"Ок! Напомню в {time_str}: {text}")
    except ValueError:
        bot.send_message(message.chat.id, "Неправильное время. Пиши так: /remind 15:30 Текст")

@bot.message_handler(commands=['list'])
def list_message(message):
    file_name = f"notes_{message.chat.id}.txt"
    try:
        with open(file_name, "r", encoding="utf-8") as file:
            notes = file.readlines()
        if not notes:
            bot.send_message(message.chat.id, "Твой список дел пуст.")
            return
        result = "Твои дела:\n"
        for i, note in enumerate(notes, 1):
            result += f"{i}. {note.strip()}\n"
        bot.send_message(message.chat.id, result)
    except FileNotFoundError:
        bot.send_message(message.chat.id, "Твой список дел пуст.")

@bot.message_handler(func=lambda message: message.text == "📋 Мои дела")
def show_notes_button(message):
    list_message(message)

@bot.message_handler(func=lambda message: message.text == "🗑 Очистить всё")
def clear_notes(message):
    file_name = f"notes_{message.chat.id}.txt"
    with open(file_name, "w", encoding="utf-8") as file:
        pass
    bot.send_message(message.chat.id, "Все дела удалены!")

@bot.message_handler(func=lambda message: message.text == "🚫 Удалить таймеры")
def clear_timers_button(message):
    try:
        with open("reminders.json", "r", encoding="utf-8") as f:
            reminders = json.load(f)
        user_reminders = [r for r in reminders if r['chat_id'] == message.chat.id]
        other_reminders = [r for r in reminders if r['chat_id'] != message.chat.id]
        if not user_reminders:
            bot.send_message(message.chat.id, "У тебя нет активных таймеров.")
            return
        with open("reminders.json", "w", encoding="utf-8") as f:
            json.dump(other_reminders, f, ensure_ascii=False)
        bot.send_message(message.chat.id, "Все твои таймеры удалены!")
    except Exception:
        bot.send_message(message.chat.id, "Ошибка при удалении.")

@bot.message_handler(content_types=['text'])
def save_note(message):
    if message.text.startswith('/'):
        return 
    file_name = f"notes_{message.chat.id}.txt"
    with open(file_name, "a", encoding="utf-8") as file:
        file.write(message.text + "\n")
    bot.send_message(message.chat.id, "Записал! Напиши /list или нажми кнопку.")

# --- WEBHOOK ДЛЯ RENDER ---
@app.route('/' + TOKEN, methods=['POST'])
def getMessage():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

@app.route('/')
def index():
    return "Bot is running!"

# Этот блок нужен, чтобы при старте Render устанавливал вебхук
if os.environ.get('RENDER'):
    WEBHOOK_URL = os.environ.get('WEBHOOK_URL')
    if WEBHOOK_URL:
        bot.remove_webhook()
        bot.set_webhook(url=f"{WEBHOOK_URL}/{TOKEN}")

# А вот это — команда запуска самого сервера (ОБЯЗАТЕЛЬНО НА ЛЕВОМ КРАЮ!)
if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
