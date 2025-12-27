import requests
import telebot
from telebot import types


class WallexAPI:
    API_URL = "https://api.wallex.ir/v1/markets"

    def __init__(self):
        self.markets = self.get_markets()

    def get_markets(self):
        try:
            # هدر برای جلوگیری از مسدود شدن توسط فایروال صرافی
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(self.API_URL, headers=headers, timeout=10)
            data = response.json()
            # دسترسی به لیست نمادها بر اساس ساختار API والکس
            if data and "result" in data and "symbols" in data["result"]:
                return data["result"]["symbols"]
            return {}
        except Exception as e:
            print(f"❌ خطا در دریافت داده از API: {e}")
            return {}

    def get_price(self, symbol: str):
        # بروزرسانی لیست مارکت‌ها در هر درخواست برای قیمت لحظه‌ای
        self.markets = self.get_markets()
        if not self.markets:
            return "error_api"

        symbol = symbol.strip().upper()

        # مدیریت فرمت‌های مختلف (مثلا تبدیل BTCUSDT به BTC-USDT)
        possible_keys = [
            symbol,
            symbol.replace("USDT", "-USDT") if "USDT" in symbol else "",
            symbol.replace("TMN", "-TMN") if "TMN" in symbol else "",
        ]

        for key in possible_keys:
            if key and key in self.markets:
                # استخراج قیمت از فیلد lastPrice در بخش stats
                market_data = self.markets[key]
                price = market_data.get("stats", {}).get("lastPrice")
                return price
        return None


class TelegramPriceBot:
    def __init__(self, token: str):
        self.bot = telebot.TeleBot(token)
        self.api = WallexAPI()
        self.register_handlers()

    def register_handlers(self):
        @self.bot.message_handler(commands=['start', 'help'])
        def send_welcome(message):
            welcome_msg = (
                "👋 **به ربات قیمت لحظه‌ای خوش آمدید**\n\n"
                "لطفاً نام جفت‌ارز مورد نظر را بفرستید:\n"
                "▫️ نمونه: `BTCUSDT` یا `BTCTMN`"
            )
            self.bot.send_message(message.chat.id, welcome_msg, parse_mode="Markdown")

        @self.bot.message_handler(func=lambda message: True)
        def handle_message(message):
            user_text = message.text.strip().upper()
            price = self.api.get_price(user_text)

            if price == "error_api":
                self.bot.send_message(message.chat.id, "❌ **خطا در اتصال به سرور صرافی**")
                return

            if price is None:
                error_msg = (
                    "❌ **مارکت یافت نشد!**\n\n"
                    "مثال‌های صحیح:\n"
                    "🔹 `BTCUSDT` (بر پایه تتر)\n"
                    "🔹 `BTCTMN` (بر پایه تومان)"
                )
                self.bot.send_message(message.chat.id, error_msg, parse_mode="Markdown")
                return

            # فرمت‌دهی عدد و تعیین واحد ارز
            try:
                formatted_price = "{:,}".format(float(price))
            except:
                formatted_price = price

            currency_label = "تتر (USDT)" if "USDT" in user_text else "تومان (TMN)"

            # ساخت ظاهر گرافیکی پیام
            response_text = (
                f"💎 **گزارش بازار والکس**\n"
                f"────────────────\n"
                f"💰 **قیمت:** `{formatted_price}`\n"
                f"🪙 **ارز:** `{user_text}`\n"
                f"📍 **واحد:** {currency_label}\n"
                f"────────────────\n"
                f"🕒 `بروزرسانی شده`"
            )

            # افزودن دکمه شیشه‌ای
            markup = types.InlineKeyboardMarkup()
            refresh_button = types.InlineKeyboardButton("🔄 بروزرسانی مجدد", callback_data=user_text)
            markup.add(refresh_button)

            self.bot.send_message(
                message.chat.id,
                response_text,
                parse_mode="Markdown",
                reply_markup=markup
            )

        @self.bot.callback_query_handler(func=lambda call: True)
        def callback_query(call):
            # رفع خطای 400 با پاسخ سریع به تلگرام
            try:
                self.bot.answer_callback_query(call.id, "در حال دریافت قیمت جدید...")
            except:
                pass

            # شبیه‌سازی یک پیام جدید برای متد اصلی
            class SimpleMessage:
                def __init__(self, chat_id, text):
                    self.chat = type('obj', (object,), {'id': chat_id})
                    self.text = text

            self.handle_message(SimpleMessage(call.message.chat.id, call.data))

    def run(self):
        print("🤖 ربات با موفقیت آنلاین شد...")
        self.bot.polling(none_stop=True)


if __name__ == "__main__":
    # حتماً توکن خود را در اینجا قرار دهید
    BOT_TOKEN = "8559248670:AAEO37I4tI-W5lkqpwx_7HIzBQPWTofQFBk"
    bot = TelegramPriceBot(BOT_TOKEN)
    bot.run()