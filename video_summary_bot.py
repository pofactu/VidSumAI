import asyncio
import os
import sqlite3
import logging
from datetime import datetime, timedelta
from pathlib import Path
import whisper
from moviepy.editor import VideoFileClip
from telethon import TelegramClient, events
from telethon.tl.types import MessageMediaVideo, MessageMediaDocument
from config import (
    API_ID, API_HASH, SUMMARY_BOT_TOKEN,
    SUBSCRIPTION_PRICE, SUBSCRIPTION_DURATION_DAYS,
    MAX_VIDEO_SIZE_MB, MAX_VIDEO_DURATION_MINUTES, TEMP_DIR,
    MAX_SUMMARY_LENGTH
)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация клиента Telegram
bot = TelegramClient('summary_bot_session', API_ID, API_HASH)

# Создание временной директории
Path(TEMP_DIR).mkdir(exist_ok=True)

# База данных для пользователей и подписок
def init_database():
    """Инициализация базы данных для бота саммари"""
    conn = sqlite3.connect('summary_bot.db')
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_videos_processed INTEGER DEFAULT 0
        )
    ''')
    
    # Таблица подписок
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            start_date TIMESTAMP,
            end_date TIMESTAMP,
            is_active BOOLEAN DEFAULT 1,
            payment_amount REAL,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    # Таблица обработанных видео
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS processed_videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            video_file_id TEXT,
            summary TEXT,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            video_duration INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    ''')
    
    conn.commit()
    conn.close()
    logger.info("База данных инициализирована")

def get_user_subscription(user_id):
    """Проверка активной подписки пользователя"""
    conn = sqlite3.connect('summary_bot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM subscriptions 
        WHERE user_id = ? AND is_active = 1 AND end_date > datetime('now')
        ORDER BY end_date DESC
        LIMIT 1
    ''', (user_id,))
    
    subscription = cursor.fetchone()
    conn.close()
    return subscription is not None

def add_user(user_id, username=None, first_name=None, last_name=None):
    """Добавление пользователя в базу данных"""
    conn = sqlite3.connect('summary_bot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
        VALUES (?, ?, ?, ?)
    ''', (user_id, username, first_name, last_name))
    
    conn.commit()
    conn.close()

def create_subscription(user_id, days=SUBSCRIPTION_DURATION_DAYS):
    """Создание подписки для пользователя"""
    conn = sqlite3.connect('summary_bot.db')
    cursor = conn.cursor()
    
    start_date = datetime.now()
    end_date = start_date + timedelta(days=days)
    
    cursor.execute('''
        INSERT INTO subscriptions (user_id, start_date, end_date, payment_amount)
        VALUES (?, ?, ?, ?)
    ''', (user_id, start_date, end_date, SUBSCRIPTION_PRICE))
    
    conn.commit()
    conn.close()
    logger.info(f"Подписка создана для пользователя {user_id} до {end_date}")

def increment_video_count(user_id):
    """Увеличение счетчика обработанных видео"""
    conn = sqlite3.connect('summary_bot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE users SET total_videos_processed = total_videos_processed + 1
        WHERE user_id = ?
    ''', (user_id,))
    
    conn.commit()
    conn.close()

async def download_video(event, message):
    """Скачивание видео из сообщения"""
    try:
        # Проверяем, есть ли видео в сообщении
        if message.media:
            if isinstance(message.media, (MessageMediaVideo, MessageMediaDocument)):
                # Проверяем размер файла
                if hasattr(message.media, 'size'):
                    file_size_mb = message.media.size / (1024 * 1024)
                    if file_size_mb > MAX_VIDEO_SIZE_MB:
                        return None, f"❌ Видео слишком большое. Максимальный размер: {MAX_VIDEO_SIZE_MB} МБ"
                
                # Скачиваем файл
                file_path = await bot.download_media(message, file=TEMP_DIR)
                return file_path, None
        return None, "❌ В сообщении нет видео"
    except Exception as e:
        logger.error(f"Ошибка при скачивании видео: {e}")
        return None, f"❌ Ошибка при скачивании видео: {str(e)}"

def extract_audio(video_path):
    """Извлечение аудио из видео"""
    try:
        video = VideoFileClip(video_path)
        
        # Проверяем длительность
        duration_minutes = video.duration / 60
        if duration_minutes > MAX_VIDEO_DURATION_MINUTES:
            video.close()
            return None, f"❌ Видео слишком длинное. Максимальная длительность: {MAX_VIDEO_DURATION_MINUTES} минут"
        
        # Проверяем наличие аудио
        if video.audio is None:
            video.close()
            return None, "❌ В видео нет аудиодорожки"
        
        # Извлекаем аудио
        audio_path = str(Path(video_path).with_suffix('.wav'))
        video.audio.write_audiofile(audio_path, verbose=False, logger=None)
        video.close()
        
        return audio_path, duration_minutes
    except Exception as e:
        logger.error(f"Ошибка при извлечении аудио: {e}")
        return None, f"❌ Ошибка при извлечении аудио: {str(e)}"

def transcribe_audio(audio_path):
    """Транскрипция аудио в текст"""
    try:
        logger.info("Загрузка модели Whisper...")
        model = whisper.load_model("base")
        logger.info("Начало транскрипции...")
        result = model.transcribe(audio_path, language="ru", task="transcribe")
        transcript = result["text"].strip()
        
        if not transcript:
            return None, "❌ Не удалось распознать речь в аудио"
        
        logger.info(f"Транскрипция завершена. Длина текста: {len(transcript)} символов")
        return transcript, None
    except Exception as e:
        logger.error(f"Ошибка при транскрипции: {e}")
        return None, f"❌ Ошибка при транскрипции: {str(e)}"

def create_summary(transcript):
    """Создание саммари из транскрипции с помощью Whisper AI"""
    try:
        # Очищаем транскрипцию от лишних пробелов
        transcript = ' '.join(transcript.split())
        
        # Если транскрипция короткая, возвращаем её целиком
        if len(transcript) <= MAX_SUMMARY_LENGTH:
            return transcript, None
        
        # Разбиваем на предложения
        sentences = []
        current_sentence = ""
        
        for char in transcript:
            current_sentence += char
            if char in '.!?':
                sentences.append(current_sentence.strip())
                current_sentence = ""
        
        if current_sentence.strip():
            sentences.append(current_sentence.strip())
        
        # Если не удалось разбить на предложения, используем простую обрезку
        if not sentences or len(sentences) == 1:
            summary = transcript[:MAX_SUMMARY_LENGTH].rsplit(' ', 1)[0] + "..."
            return summary, None
        
        # Собираем саммари из первых предложений, пока не достигнем лимита
        summary_parts = []
        current_length = 0
        
        for sentence in sentences:
            if current_length + len(sentence) + 1 <= MAX_SUMMARY_LENGTH:
                summary_parts.append(sentence)
                current_length += len(sentence) + 1
            else:
                break
        
        summary = ' '.join(summary_parts)
        
        # Если саммари получилось слишком коротким, добавляем начало
        if len(summary) < MAX_SUMMARY_LENGTH // 2 and len(transcript) > MAX_SUMMARY_LENGTH:
            # Берем начало и конец
            first_part = transcript[:MAX_SUMMARY_LENGTH // 2].rsplit(' ', 1)[0]
            summary = first_part + "..."
        
        if len(summary) < len(transcript):
            summary += "..."
        
        return summary, None
    except Exception as e:
        logger.error(f"Ошибка при создании саммари: {e}")
        # Fallback на простое саммари
        summary = transcript[:MAX_SUMMARY_LENGTH]
        if len(transcript) > MAX_SUMMARY_LENGTH:
            summary += "..."
        return summary, None

def cleanup_files(*file_paths):
    """Удаление временных файлов"""
    for file_path in file_paths:
        try:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            logger.warning(f"Не удалось удалить файл {file_path}: {e}")

@bot.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    """Обработчик команды /start"""
    user = await event.get_sender()
    user_id = user.id
    
    # Добавляем пользователя в базу
    add_user(
        user_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    has_subscription = get_user_subscription(user_id)
    
    welcome_text = f"""
🎬 <b>Добро пожаловать в VidSumAI!</b>
<i>Бот для создания саммари видео с помощью Whisper AI</i>

📹 <b>Как это работает:</b>
1. Отправьте мне видео
2. Я извлеку аудио и создам транскрипцию
3. Создам краткое саммари содержимого

💳 <b>Подписка:</b>
{'✅ У вас есть активная подписка!' if has_subscription else f'❌ У вас нет активной подписки. Стоимость: {SUBSCRIPTION_PRICE} руб. на {SUBSCRIPTION_DURATION_DAYS} дней'}
{'Используйте /buy для покупки подписки' if not has_subscription else ''}

📋 <b>Команды:</b>
/start - Начать работу
/buy - Купить подписку
/status - Проверить статус подписки
/help - Помощь

Отправьте мне видео для создания саммари! 🎥
"""
    
    await event.respond(welcome_text, parse_mode='html')

@bot.on(events.NewMessage(pattern='/buy'))
async def buy_handler(event):
    """Обработчик команды покупки подписки"""
    user = await event.get_sender()
    user_id = user.id
    
    has_subscription = get_user_subscription(user_id)
    
    if has_subscription:
        await event.respond("✅ У вас уже есть активная подписка!")
        return
    
    payment_text = f"""
💳 <b>Покупка подписки</b>

💰 <b>Стоимость:</b> {SUBSCRIPTION_PRICE} рублей
⏱ <b>Длительность:</b> {SUBSCRIPTION_DURATION_DAYS} дней

📝 <b>Для покупки подписки:</b>
1. Отправьте {SUBSCRIPTION_PRICE} рублей на карту: <code>XXXX XXXX XXXX XXXX</code>
2. Отправьте скриншот оплаты
3. После подтверждения подписка будет активирована

Или используйте команду /activate <код> если у вас есть промокод.
"""
    
    await event.respond(payment_text, parse_mode='html')

@bot.on(events.NewMessage(pattern='/activate'))
async def activate_handler(event):
    """Активация подписки по промокоду (для тестирования)"""
    try:
        code = event.text.split(' ', 1)[1] if len(event.text.split()) > 1 else None
        
        # Простая проверка промокода (для тестирования)
        if code == 'TEST2026':
            user = await event.get_sender()
            user_id = user.id
            
            create_subscription(user_id)
            await event.respond(
                f"✅ Подписка активирована! Действует {SUBSCRIPTION_DURATION_DAYS} дней.\n"
                "Теперь вы можете отправлять видео для создания саммари!"
            )
        else:
            await event.respond("❌ Неверный код активации")
    except Exception as e:
        await event.respond("❌ Ошибка при активации подписки")

@bot.on(events.NewMessage(pattern='/status'))
async def status_handler(event):
    """Проверка статуса подписки"""
    user = await event.get_sender()
    user_id = user.id
    
    has_subscription = get_user_subscription(user_id)
    
    conn = sqlite3.connect('summary_bot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT end_date FROM subscriptions 
        WHERE user_id = ? AND is_active = 1 AND end_date > datetime('now')
        ORDER BY end_date DESC LIMIT 1
    ''', (user_id,))
    
    result = cursor.fetchone()
    conn.close()
    
    if has_subscription and result:
        end_date = datetime.fromisoformat(result[0])
        days_left = (end_date - datetime.now()).days
        status_text = f"""
✅ <b>Статус подписки:</b> Активна

📅 <b>Действует до:</b> {end_date.strftime('%d.%m.%Y %H:%M')}
⏰ <b>Осталось дней:</b> {days_left}
"""
    else:
        status_text = """
❌ <b>Статус подписки:</b> Неактивна

Используйте /buy для покупки подписки
"""
    
    await event.respond(status_text, parse_mode='html')

@bot.on(events.NewMessage(pattern='/help'))
async def help_handler(event):
    """Обработчик команды /help"""
    help_text = """
📋 <b>Помощь по использованию бота</b>

<b>Как использовать:</b>
1. Отправьте видео файл боту
2. Дождитесь обработки (может занять несколько минут)
3. Получите краткое саммари содержимого видео

<b>Команды:</b>
/start - Начать работу с ботом
/buy - Купить подписку
/status - Проверить статус подписки
/help - Показать эту справку

<b>Ограничения:</b>
• Максимальный размер видео: {MAX_VIDEO_SIZE_MB} МБ
• Максимальная длительность: {MAX_VIDEO_DURATION_MINUTES} минут

<b>Поддержка:</b>
Если возникли проблемы, обратитесь к администратору.
""".format(MAX_VIDEO_SIZE_MB=MAX_VIDEO_SIZE_MB, MAX_VIDEO_DURATION_MINUTES=MAX_VIDEO_DURATION_MINUTES)
    
    await event.respond(help_text, parse_mode='html')

@bot.on(events.NewMessage)
async def video_handler(event):
    """Обработчик видео сообщений"""
    # Пропускаем команды
    if event.text and event.text.startswith('/'):
        return
    
    user = await event.get_sender()
    user_id = user.id
    
    # Проверяем подписку
    if not get_user_subscription(user_id):
        await event.respond(
            f"❌ У вас нет активной подписки!\n"
            f"💳 Используйте /buy для покупки подписки ({SUBSCRIPTION_PRICE} руб. на {SUBSCRIPTION_DURATION_DAYS} дней)"
        )
        return
    
    message = await event.get_message()
    
    # Проверяем, есть ли медиа
    if not message.media:
        return
    
    # Проверяем, что это видео
    if not isinstance(message.media, (MessageMediaVideo, MessageMediaDocument)):
        return
    
    # Отправляем сообщение о начале обработки
    processing_msg = await event.respond("🔄 Обрабатываю видео... Это может занять несколько минут.")
    
    video_path = None
    audio_path = None
    
    try:
        # Шаг 1: Скачивание видео
        await processing_msg.edit("📥 Скачиваю видео...")
        video_path, error = await download_video(event, message)
        if error:
            await processing_msg.edit(error)
            return
        
        # Шаг 2: Извлечение аудио
        await processing_msg.edit("🎵 Извлекаю аудио из видео...")
        audio_path, duration_or_error = await extract_audio(video_path)
        if isinstance(duration_or_error, str):
            await processing_msg.edit(duration_or_error)
            cleanup_files(video_path)
            return
        
        duration_minutes = duration_or_error
        
        # Шаг 3: Транскрипция
        await processing_msg.edit("📝 Создаю транскрипцию аудио...")
        transcript, error = transcribe_audio(audio_path)
        if error:
            await processing_msg.edit(error)
            cleanup_files(video_path, audio_path)
            return
        
        # Шаг 4: Создание саммари
        await processing_msg.edit("✨ Создаю саммари...")
        summary, error = create_summary(transcript)
        if error:
            await processing_msg.edit(error)
            cleanup_files(video_path, audio_path)
            return
        
        # Сохраняем в базу данных
        increment_video_count(user_id)
        
        # Отправляем результат
        result_text = f"""
✅ <b>Саммари готово!</b>

📹 <b>Длительность видео:</b> {duration_minutes:.1f} минут

📝 <b>Краткое содержание:</b>
{summary}

---
<i>Обработано: {datetime.now().strftime('%d.%m.%Y %H:%M')}</i>
"""
        
        await processing_msg.edit(result_text, parse_mode='html')
        
    except Exception as e:
        logger.error(f"Ошибка при обработке видео: {e}")
        await processing_msg.edit(f"❌ Произошла ошибка при обработке видео: {str(e)}")
    finally:
        # Очистка временных файлов
        cleanup_files(video_path, audio_path)

# Запуск бота
async def main():
    """Основная функция запуска бота"""
    init_database()
    
    await bot.start(bot_token=SUMMARY_BOT_TOKEN)
    logger.info("VidSumAI бот запущен!")
    
    await bot.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())

