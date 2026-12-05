import telebot
from telebot import types
from flask import Flask, request
import json

# --- НАСТРОЙКИ ---
TOKEN = "9164320118:AAFuKVbt9_MWVds_qWRwEZt5wy9GZck2bUE"
WEBHOOK_HOST = 'https://xdfunns.pythonanywhere.com'
WEBHOOK_PATH = '/webhook'
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

BOOKINGS_FILE = "bookings.json"
SHOP_FILE = "shop.json"
CARTS_FILE = "carts.json"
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

def get_carts():
    try:
        with open(CARTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_carts(carts):
    with open(CARTS_FILE, "w", encoding="utf-8") as f:
        json.dump(carts, f, ensure_ascii=False)

# --- СТАРТ ---
@bot.message_handler(commands=['start'])
def start_message(message):
    reply_markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_info = types.KeyboardButton("ℹ️ О боте")
    reply_markup.add(btn_info)
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_book = types.InlineKeyboardButton("📅 Записаться", callback_data="start_booking")
    btn_shop = types.InlineKeyboardButton("🛒 Магазин", callback_data="shop_menu") 
    btn_price = types.InlineKeyboardButton("💰 Прайс-лист", callback_data="demo_price")
    btn_cart = types.InlineKeyboardButton("📦 Корзина", callback_data="open_cart") 
    
    # Кнопка-ссылка на твой профиль
    btn_contact = types.InlineKeyboardButton("👉 Написать мне", url="https://t.me/XDFUNNS")
    
    markup.add(btn_book, btn_shop, btn_price, btn_cart, btn_contact)
    
    bot.send_message(message.chat.id, "Привет! Я бот-визитка. Выбирай действие:", reply_markup=reply_markup)
    bot.send_message(message.chat.id, "Что тебя интересует?", reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "ℹ️ О боте")
def about_bot(message):
    bot.send_message(message.chat.id, "Этот бот создан для демонстрации возможностей записи и магазина.")

# --- ГЛАВНЫЙ ОБРАБОТЧИК КНОПОК ---
@bot.callback_query_handler(func=lambda call: True)
def callback_worker(call):
    user_id = str(call.message.chat.id)

    # --- МАГАЗИН (ТОВАРЫ) ---
    if call.data == "shop_menu":
        try:
            with open(SHOP_FILE, "r", encoding="utf-8") as f:
                shop_data = json.load(f)
                
            markup = types.InlineKeyboardMarkup(row_width=1)
            for item in shop_data.get("Товары", []):
                btn_text = f"{item['name']} - {item['price']} BYN"
                markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"item_{item['id']}"))
            
            markup.add(types.InlineKeyboardButton("⬅️ Назад в меню", callback_data="main_menu"))
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Наши товары:", reply_markup=markup)
        except Exception as e:
            bot.answer_callback_query(call.id, "Ошибка загрузки магазина.")

    # --- ПРАЙС-ЛИСТ (УСЛУГИ) ---
    elif call.data == "demo_price":
        try:
            with open(SHOP_FILE, "r", encoding="utf-8") as f:
                shop_data = json.load(f)
                
            markup = types.InlineKeyboardMarkup(row_width=1)
            for item in shop_data.get("Услуги", []):
                btn_text = f"{item['name']} - {item['price']} BYN"
                markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"item_{item['id']}"))
            
            markup.add(types.InlineKeyboardButton("⬅️ Назад в меню", callback_data="main_menu"))
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Наши услуги (нажми, чтобы добавить в корзину):", reply_markup=markup)
        except Exception as e:
            bot.answer_callback_query(call.id, "Ошибка загрузки услуг.")

    # --- ДОБАВЛЕНИЕ В КОРЗИНУ ---
    elif call.data.startswith("item_"):
        item_id = int(call.data.split("_")[1])
        with open(SHOP_FILE, "r", encoding="utf-8") as f:
            shop_data = json.load(f)
        
        found_item = None
        for cat in shop_data.values():
            for item in cat:
                if item['id'] == item_id:
                    found_item = item
                    break
        
        if found_item:
            carts = get_carts()
            if user_id not in carts:
                carts[user_id] = []
            
            existing_item = next((x for x in carts[user_id] if x['id'] == item_id), None)
            if existing_item:
                existing_item['qty'] += 1
            else:
                found_item['qty'] = 1
                carts[user_id].append(found_item)
                
            save_carts(carts)
            bot.answer_callback_query(call.id, f"{found_item['name']} добавлен в корзину!")
            
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🛒 Перейти в корзину", callback_data="open_cart"))
            bot.send_message(call.message.chat.id, "Товар добавлен!", reply_markup=markup)

    # --- КОРЗИНА ---
    elif call.data == "open_cart":
        carts = get_carts()
        user_cart = carts.get(user_id, [])
        
        if not user_cart:
            bot.answer_callback_query(call.id, "Ваша корзина пуста.")
            return
            
        total = sum(item['price'] * item['qty'] for item in user_cart)
        text = "Ваша корзина:\n\n"
        for item in user_cart:
            text += f"{item['name']} — {item['qty']} шт. = {item['price'] * item['qty']} BYN\n"
        text += f"\n💰 Итого: {total} BYN"
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ Оформить заказ", callback_data="checkout"))
        markup.add(types.InlineKeyboardButton("🗑 Очистить корзину", callback_data="clear_cart"))
        
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=text, reply_markup=markup)

    elif call.data == "clear_cart":
        carts = get_carts()
        if user_id in carts:
            carts[user_id] = []
            save_carts(carts)
        bot.answer_callback_query(call.id, "Корзина очищена.")
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Корзина пуста.")

    elif call.data == "checkout":
        carts = get_carts()
        user_cart = carts.get(user_id, [])
        
        if not user_cart:
            bot.answer_callback_query(call.id, "Корзина пуста.")
            return
            
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="🎉 Заказ оформлен! Скоро с вами свяжется менеджер.")
        carts[user_id] = []
        save_carts(carts)

    # --- ВОЗВРАТ В ГЛАВНОЕ МЕНЮ ---
    elif call.data == "main_menu":
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn_book = types.InlineKeyboardButton("📅 Записаться", callback_data="start_booking")
        btn_shop = types.InlineKeyboardButton("🛒 Магазин", callback_data="shop_menu") 
        btn_price = types.InlineKeyboardButton("💰 Прайс-лист", callback_data="demo_price")
        btn_cart = types.InlineKeyboardButton("📦 Корзина", callback_data="open_cart")
        btn_contact = types.InlineKeyboardButton("👉 Написать мне", url="https://t.me/XDFUNNS")
        markup.add(btn_book, btn_shop, btn_price, btn_cart, btn_contact)
        
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Что тебя интересует?", reply_markup=markup)

    # --- ЗАПИСЬ ---
    elif call.data == "start_booking":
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

# --- WEBHOOK И ЗАПУСК ---
@app.route(WEBHOOK_PATH, methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return ''
    else:
        return 'Forbidden', 403

bot.remove_webhook()
bot.set_webhook(url=WEBHOOK_URL)
