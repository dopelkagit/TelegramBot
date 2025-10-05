import telegram
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from telegram.error import BadRequest
import re
import asyncio
import logging
import aiohttp

# Включи логи для дебага
logging.basicConfig(level=logging.INFO)

# Bot token
TOKEN = "7957807174:AAH0jF_Lo9qb4-vgOXkau30qJz1d8akHee8"

# List of channels users must subscribe to
REQUIRED_CHANNELS = [
    "@hanyandsoft",
    "@jarkaloger"
]

# Прямая ссылка на .jar файл (GitHub)
MOD_JAR_LINK = "https://github.com/dopelkagit/MineCraftLogger/raw/refs/heads/main/logger.jar"

# Список модов и их описания
MODS = {
    "Empty": "Пустой мод с логгером. Не добавляет функций, но записывает действия. Идеально для скрытого использования! 😎",
    "FreeCam": "Позволяет свободно перемещать камеру без движения персонажа. Отлично для разведки и съёмок! 📷",
    "Neat": "Добавляет полоски здоровья над мобами и игроками. Удобно для отслеживания врагов! 💪",
    "Clumps": "Объединяет выпавшие предметы в группы для уменьшения лагов. Оптимизация для больших миров! 🧹",
    "BetterPvP": "Улучшает интерфейс для PvP: мини-карта, индикаторы брони и эффектов. Для настоящих бойцов! ⚔️",
    "TopkaCopy": "Копирует чат или координаты одним кликом. Удобно для сохранения важной информации! 📋",
    "ItemPhysic": "Добавляет реалистичную физику для выпавших предметов. Они плавают и красиво падают! 🍂",
    "ChunkAnimator": "Анимирует загрузку чанков, делая их появление плавным. Красиво и стильно! ✨",
    "TopkaScroler": "Позволяет быстро прокручивать инвентарь или меню. Удобство для активных игроков! 🖱️",
    "TopkaHitboxesV2": "Показывает хитбоксы мобов и игроков. Помогает точно наносить удары! 🎯",
    "MiddleClickPearl": "Бросает жемчуг Эндера средним кликом мыши. Быстро и удобно для телепортации! 🪨"
}

async def delete_previous_message(context, chat_id, user_data):
    """Удаляет предыдущее сообщение, если оно помечено как временное."""
    if "last_message_id" in user_data and user_data.get("is_temp_message", False):
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=user_data["last_message_id"])
            logging.info(f"Удалено временное сообщение: {user_data['last_message_id']}")
        except BadRequest as e:
            logging.info(f"Не удалось удалить сообщение: {e}")
        finally:
            user_data.pop("last_message_id", None)
            user_data.pop("is_temp_message", None)

async def check_subscription(context, user_id, channel):
    """Проверяет подписку на один канал. Возвращает True если подписан."""
    try:
        chat_member = await context.bot.get_chat_member(channel, user_id)
        return chat_member.status in ["member", "administrator", "creator"]
    except BadRequest as e:
        error_msg = str(e)
        logging.info(f"BadRequest for channel {channel}: {error_msg}")
        if "user not found" in error_msg.lower():
            return False
        return False
    except Exception as e:
        logging.error(f"Unexpected error checking {channel}: {e}")
        return False

async def start(update, context):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    await delete_previous_message(context, chat_id, context.user_data)
    
    keyboard = [
        [InlineKeyboardButton("🔍 Проверить подписки", callback_data="check_subscriptions")]
    ]
    for channel in REQUIRED_CHANNELS:
        channel_display = channel if channel.startswith('@') else f"Канал {channel}"
        clean_channel = channel[1:] if channel.startswith('@') else channel
        keyboard.append([InlineKeyboardButton(f"📢 Подписаться на {channel_display}", url=f"https://t.me/{clean_channel}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    message = await update.message.reply_text(
        "👋 *Чтобы пользоваться ботом, подпишитесь на каналы ниже!* ↓",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )
    context.user_data["last_message_id"] = message.message_id
    context.user_data["is_temp_message"] = False  # Важное сообщение

async def button_callback(update, context):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat_id
    await delete_previous_message(context, chat_id, context.user_data)
    
    if query.data == "check_subscriptions":
        user_id = query.from_user.id
        unsubscribed_channels = []
        
        for channel in REQUIRED_CHANNELS:
            if not await check_subscription(context, user_id, channel):
                unsubscribed_channels.append(channel)
        
        if not unsubscribed_channels:
            keyboard = [
                [InlineKeyboardButton("🚀 Создать Логгер", callback_data="create_logger")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            message = await query.message.reply_text(
                "🎉 *Привет и добро пожаловать!* Выбирайте опцию ниже ↓",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
            context.user_data["last_message_id"] = message.message_id
            context.user_data["is_temp_message"] = False  # Важное сообщение
        else:
            channels_list = "\n".join([f"• {ch}" for ch in unsubscribed_channels])
            message = await query.message.reply_text(
                f"❌ *Вы не подписаны на каналы:*\n{channels_list}\n\n*Подпишитесь и попробуйте снова!*",
                parse_mode="Markdown"
            )
            context.user_data["last_message_id"] = message.message_id
            context.user_data["is_temp_message"] = False  # Важное сообщение
    
    elif query.data == "create_logger":
        keyboard = [
            [InlineKeyboardButton("⚒️ Forge 1.16.5", callback_data="forge_1.16.5")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message = await query.message.reply_text(
            "🔧 *Выберите подходящую версию* ↓",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        context.user_data["last_message_id"] = message.message_id
        context.user_data["is_temp_message"] = False  # Важное сообщение
    
    elif query.data == "forge_1.16.5":
        keyboard = [[InlineKeyboardButton(f"📜 {mod}", callback_data=f"mod_{mod.lower()}")] for mod in MODS.keys()]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message = await query.message.reply_text(
            "🛠️ *Выберите тип мода:*",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        context.user_data["last_message_id"] = message.message_id
        context.user_data["is_temp_message"] = False  # Важное сообщение
    
    elif query.data.startswith("mod_"):
        mod_key = query.data.replace("mod_", "")
        # Поиск мода с игнорированием регистра
        mod_name = next((mod for mod in MODS.keys() if mod.lower() == mod_key), None)
        if mod_name:
            logging.info(f"Выбран мод: {mod_name}")
            context.user_data["selected_mod"] = mod_name
            keyboard = [
                [InlineKeyboardButton("✅ Продолжить", callback_data="continue_mod")],
                [InlineKeyboardButton("🔙 Назад", callback_data="forge_1.16.5")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            message = await query.message.reply_text(
                f"ℹ️ *Мод {mod_name}:*\n{MODS[mod_name]}\n\n*Можно менять название .jar-файла.*",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
            context.user_data["last_message_id"] = message.message_id
            context.user_data["is_temp_message"] = True  # Временное сообщение
        else:
            logging.error(f"Мод не найден для callback_data: {query.data}")
            message = await query.message.reply_text(
                "❌ *Ошибка: мод не найден.* Попробуйте снова.",
                parse_mode="Markdown"
            )
            context.user_data["last_message_id"] = message.message_id
            context.user_data["is_temp_message"] = False  # Важное сообщение
    
    elif query.data == "continue_mod":
        keyboard = [
            [InlineKeyboardButton("🔗 Discord", callback_data="discord_method")],
            [InlineKeyboardButton("📱 Telegram", callback_data="telegram_method")],
            [InlineKeyboardButton("🔙 Назад", callback_data=f"mod_{context.user_data.get('selected_mod', 'empty').lower()}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message = await query.message.reply_text(
            "🎉 *Мод успешно выбран!* Осталось выбрать метод отправки.\n"
            "⚠️ *Предупреждаем: из-за блокировки Discord, логи от пользователей из России без VPN не будут приходить.*",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        context.user_data["last_message_id"] = message.message_id
        context.user_data["is_temp_message"] = False  # Важное сообщение
    
    elif query.data == "discord_method":
        keyboard = [
            [InlineKeyboardButton("✅ Продолжить", callback_data="input_webhook")],
            [InlineKeyboardButton("🔙 Назад", callback_data="continue_mod")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message = await query.message.reply_text(
            "🔗 *Логи отправляются на ваш Discord-вебхук.* Создайте его самостоятельно:\n\n"
            "📋 *Инструкция по созданию вебхука:*\n"
            "— Откройте Discord → создайте сервер → создайте текстовый канал.\n"
            "— Нажмите ⚙️ (Настройки канала) → «Интеграции» → «Вебхуки» → «Создать вебхук».\n"
            "— Назовите его (например, Logger) и, по желанию, добавьте аватарку → скопируйте URL вебхука.\n"
            "🎥 *Видео гайд*: https://www.youtube.com/watch?v=BbAJImvc8FU",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        context.user_data["last_message_id"] = message.message_id
        context.user_data["is_temp_message"] = False  # Важное сообщение
    
    elif query.data == "telegram_method":
        keyboard = [
            [InlineKeyboardButton("✅ Продолжить", callback_data="input_webhook")],
            [InlineKeyboardButton("🔙 Назад", callback_data="continue_mod")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message = await query.message.reply_text(
            "📱 *Логи отправляются на ваш Telegram-бот.* Создайте его самостоятельно:\n\n"
            "📋 *Инструкция по созданию Telegram-бота:*\n"
            "— Напишите в бота @BotFather.\n"
            "— Используйте команду /newbot, чтобы создать бота и следуйте инструкциям.\n"
            "— После создания напишите /start в созданного бота (ответа от бота не будет).\n"
            "— Скопируйте токен, который дал @BotFather.\n"
            "🎥 *Видео гайд*: https://www.youtube.com/watch?v=NwJRmTF86sk",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        context.user_data["last_message_id"] = message.message_id
        context.user_data["is_temp_message"] = False  # Важное сообщение
    
    elif query.data == "input_webhook":
        context.user_data["waiting_for_input"] = True
        message = await query.message.reply_text(
            "🔑 *Отправьте токен Telegram-бота или Discord-вебхук.* Примеры:\n\n"
            "🔗 *Discord-вебхук*: `https://discord.com/api/webhooks/1234567890123456789/AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_aBcDeFgHiJkL`\n"
            "📱 *Telegram-токен*: `1234567890:ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijk`\n\n"
            "⚠️ *Отправляйте только токен или вебхук, без лишних символов!*",
            parse_mode="Markdown"
        )
        context.user_data["last_message_id"] = message.message_id
        context.user_data["is_temp_message"] = True  # Временное сообщение

async def handle_message(update, context):
    if context.user_data.get("waiting_for_input"):
        chat_id = update.effective_chat.id
        await delete_previous_message(context, chat_id, context.user_data)
        
        text = update.message.text.strip()
        discord_pattern = r"https://discord\.com/api/webhooks/\d+/[\w-]+"
        telegram_pattern = r"\d+:[A-Za-z0-9_-]+"
        
        if re.match(discord_pattern, text) or re.match(telegram_pattern, text):
            mod_name = context.user_data.get("selected_mod", "Empty")
            message = await update.message.reply_text(
                f"✅ *Успешно!* Введённый текст распознан как токен/вебхук (вы выбрали {mod_name}). ⏳ *Пожалуйста, ожидайте...*",
                parse_mode="Markdown"
            )
            context.user_data["last_message_id"] = message.message_id
            context.user_data["is_temp_message"] = True  # Временное сообщение
            
            try:
                # Скачиваем файл в память
                async with aiohttp.ClientSession() as session:
                    async with session.get(MOD_JAR_LINK, headers={'User-Agent': 'python-telegram-bot'}) as response:
                        if response.status != 200:
                            logging.error(f"Failed to download file: {MOD_JAR_LINK}, status code: {response.status}")
                            message = await update.message.reply_text(
                                "❌ *Ошибка: не удалось загрузить файл.* Свяжитесь с администратором.",
                                parse_mode="Markdown"
                            )
                            context.user_data["last_message_id"] = message.message_id
                            context.user_data["is_temp_message"] = False  # Важное сообщение
                            return
                        file_data = await response.read()
                        file_size = len(file_data) / (1024 * 1024)  # Size in MB
                        if file_size > 50:
                            logging.warning(f"File size ({file_size:.2f} MB) exceeds Telegram limit of 50 MB")
                            message = await update.message.reply_text(
                                f"⚠️ *Файл слишком большой ({file_size:.2f} МБ).* Telegram ограничивает файлы до 50 МБ. "
                                f"Скачайте его напрямую: {MOD_JAR_LINK}",
                                parse_mode="Markdown"
                            )
                            context.user_data["last_message_id"] = message.message_id
                            context.user_data["is_temp_message"] = False  # Важное сообщение
                            context.user_data["waiting_for_input"] = False
                            return
                
                await asyncio.sleep(2)  # Simulate processing delay
                await delete_previous_message(context, chat_id, context.user_data)
                message = await update.message.reply_text(
                    f"🎉 *Спасибо за ожидание! Вот ваш мод {mod_name}!* 📎",
                    parse_mode="Markdown"
                )
                context.user_data["last_message_id"] = message.message_id
                context.user_data["is_temp_message"] = True  # Временное сообщение
                
                try:
                    clean_mod_name = mod_name.replace("V2", "v2")  # Исправляем регистр для имени файла
                    await update.message.reply_document(
                        document=file_data,
                        filename=f"{clean_mod_name}.jar",
                        caption=f"📥 *Скачай и используй мод {mod_name}!* Не забудь подписаться на обновления! 😎"
                    )
                    keyboard = [
                        [InlineKeyboardButton("🔙 Назад", callback_data="continue_mod")]
                    ]
                    reply_markup = InlineKeyboardMarkup(keyboard)
                    message = await update.message.reply_text(
                        "↩️ *Хотите выбрать другой метод отправки?*",
                        reply_markup=reply_markup,
                        parse_mode="Markdown"
                    )
                    context.user_data["last_message_id"] = message.message_id
                    context.user_data["is_temp_message"] = False  # Важное сообщение
                    context.user_data["waiting_for_input"] = False
                except BadRequest as e:
                    logging.error(f"Failed to send document for mod {mod_name}: {e}")
                    message = await update.message.reply_text(
                        f"❌ *Не удалось отправить файл для мода {mod_name} из-за ошибки Telegram: {e}.* "
                        f"Скачайте его напрямую: {MOD_JAR_LINK}",
                        parse_mode="Markdown"
                    )
                    context.user_data["last_message_id"] = message.message_id
                    context.user_data["is_temp_message"] = False  # Важное сообщение
                    context.user_data["waiting_for_input"] = False
            except Exception as e:
                logging.error(f"Unexpected error for mod {mod_name}: {e}")
                message = await update.message.reply_text(
                    "❌ *Неизвестная ошибка при отправке файла.* Свяжитесь с администратором.",
                    parse_mode="Markdown"
                )
                context.user_data["last_message_id"] = message.message_id
                context.user_data["is_temp_message"] = False  # Важное сообщение
                context.user_data["waiting_for_input"] = False
        else:
            message = await update.message.reply_text(
                "❌ *Ошибка!* Введённый текст не является валидным Discord-вебхуком или Telegram-токеном. Попробуйте снова.",
                parse_mode="Markdown"
            )
            context.user_data["last_message_id"] = message.message_id
            context.user_data["is_temp_message"] = False  # Важное сообщение

def main():
    application = Application.builder().token(TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("🚀 Бот запущен! Проверь логи в консоли, если что-то не так.")
    application.run_polling()

if __name__ == "__main__":
    main()