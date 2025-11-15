import os
import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import json

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Константы
SHIFT_PRICE = 5000
DATA_FILE = 'salary_data.json'

# Токен из переменных окружения
BOT_TOKEN = os.environ['BOT_TOKEN']

# Клавиатура
keyboard = [
    ["📊 Добавить смену", "📈 Мои смены"],
    ["💰 Закрыть смены", "🔄 Сбросить мою статистику"]
]
reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

class SalaryTracker:
    def __init__(self, data_file):
        self.data_file = data_file
        self.load_data()
    
    def load_data(self):
        """Загрузка данных из файла"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
            else:
                self.data = {}
        except Exception as e:
            print(f"Ошибка загрузки: {e}")
            self.data = {}
    
    def save_data(self):
        """Сохранение данных в файл"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения: {e}")
    
    def get_user_data(self, user_id):
        """Получение данных пользователя"""
        user_id_str = str(user_id)
        if user_id_str not in self.data:
            self.data[user_id_str] = {
                'shifts_count': 0,
                'total_earned': 0,
                'username': ''
            }
        return self.data[user_id_str]
    
    def add_shift(self, user_id, username=""):
        """Добавление смены для пользователя"""
        user_data = self.get_user_data(user_id)
        user_data['shifts_count'] += 1
        user_data['total_earned'] += SHIFT_PRICE
        if username:
            user_data['username'] = username
        self.save_data()
        return user_data['shifts_count'], user_data['total_earned']
    
    def get_stats(self, user_id):
        """Получение статистики пользователя"""
        user_data = self.get_user_data(user_id)
        return user_data['shifts_count'], user_data['total_earned']
    
    def close_shifts(self, user_id):
        """Закрытие смен с возвратом отчета"""
        shifts, total = self.get_stats(user_id)
        user_data = self.get_user_data(user_id)
        user_data['shifts_count'] = 0
        user_data['total_earned'] = 0
        self.save_data()
        return shifts, total
    
    def reset_stats(self, user_id):
        """Сброс статистики пользователя"""
        user_data = self.get_user_data(user_id)
        user_data['shifts_count'] = 0
        user_data['total_earned'] = 0
        self.save_data()

# Глобальная переменная для трекера
tracker = None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    global tracker
    if tracker is None:
        tracker = SalaryTracker(DATA_FILE)
    
    user = update.effective_user
    user_id = user.id
    username = user.username or user.first_name
    
    await update.message.reply_text(
        f"Привет, {user.first_name}! 👋\n"
        f"Я твой персональный бот для учета зарплаты на вахте.\n"
        f"💰 Стоимость одной смены: {SHIFT_PRICE} руб.\n\n"
        f"📊 Твоя статистика полностью отделена от других пользователей!\n\n"
        f"Выбери действие:",
        reply_markup=reply_markup
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка текстовых сообщений"""
    global tracker
    if tracker is None:
        tracker = SalaryTracker(DATA_FILE)
    
    user = update.effective_user
    user_id = user.id
    username = user.username or user.first_name
    text = update.message.text
    
    if text == "📊 Добавить смену":
        shifts, total = tracker.add_shift(user_id, username)
        await update.message.reply_text(
            f"✅ Смена добавлена!\n\n"
            f"📊 Твоя текущая статистика:\n"
            f"• Смен: {shifts}\n"
            f"• Заработано: {total:,} руб.\n"
            f"• До следующей смены осталось: {SHIFT_PRICE} руб.",
            reply_markup=reply_markup
        )
    
    elif text == "📈 Мои смены":
        shifts, total = tracker.get_stats(user_id)
        await update.message.reply_text(
            f"📊 Твоя статистика:\n\n"
            f"• Отработано смен: {shifts}\n"
            f"• Заработано: {total:,} руб.\n"
            f"• Средне за смену: {SHIFT_PRICE} руб.\n\n"
            f"💡 Это только твои данные!",
            reply_markup=reply_markup
        )
    
    elif text == "💰 Закрыть смены":
        shifts, total = tracker.close_shifts(user_id)
        await update.message.reply_text(
            f"🎉 Твои смены закрыты! Вот отчет:\n\n"
            f"📊 Итоговая статистика:\n"
            f"• Отработано смен: {shifts}\n"
            f"• Заработано всего: {total:,} руб.\n"
            f"• Средне за смену: {SHIFT_PRICE} руб.\n\n"
            f"💰 К выплате: {total:,} руб.\n"
            f"Твоя статистика обнулена! 🆕",
            reply_markup=reply_markup
        )
    
    elif text == "🔄 Сбросить мою статистику":
        tracker.reset_stats(user_id)
        await update.message.reply_text(
            "✅ Твоя статистика сброшена!\n"
            "Начинаем новый отчетный период!",
            reply_markup=reply_markup
        )
    
    else:
        await update.message.reply_text(
            "Используй кнопки для управления ⬆️",
            reply_markup=reply_markup
        )

def main():
    """Основная функция"""
    try:
        # Создаем приложение
        application = Application.builder().token(BOT_TOKEN).build()
        
        # Добавляем обработчики
        application.add_handler(CommandHandler("start", start))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        
        # Запускаем бота
        print("🚀 Бот запущен на Railway!")
        print("🤖 Мультипользовательский режим активирован!")
        application.run_polling()
        
    except Exception as e:
        print(f"❌ Ошибка запуска: {e}")

if __name__ == "__main__":
    main()