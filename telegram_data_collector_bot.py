import asyncio
import json
import sqlite3
from datetime import datetime
import aiohttp
from telethon import TelegramClient, events, functions, types
from telethon.tl.functions.messages import GetHistoryRequest
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import ChannelParticipantsSearch
import logging

# Импорт конфигурации
from config import API_ID, API_HASH, BOT_TOKEN

# Инициализация клиента
client = TelegramClient('data_collector_session', API_ID, API_HASH)
bot = TelegramClient('bot_session', API_ID, API_HASH)

# База данных
def init_database():
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            user_id INTEGER UNIQUE,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            phone TEXT,
            is_bot BOOLEAN,
            is_premium BOOLEAN,
            status TEXT,
            last_seen TIMESTAMP,
            group_id INTEGER,
            group_title TEXT,
            joined_date TIMESTAMP,
            message_count INTEGER DEFAULT 0,
            media_count INTEGER DEFAULT 0,
            collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# Сбор данных участников
async def collect_group_data(group_link):
    try:
        # Получаем информацию о группе
        entity = await client.get_entity(group_link)
        
        # Получаем всех участников
        participants = []
        offset = 0
        limit = 200
        
        while True:
            participants_chunk = await client(GetParticipantsRequest(
                channel=entity,
                filter=ChannelParticipantsSearch(''),
                offset=offset,
                limit=limit,
                hash=0
            ))
            
            if not participants_chunk.users:
                break
                
            participants.extend(participants_chunk.users)
            offset += limit
            
            if len(participants_chunk.users) < limit:
                break
        
        # Собираем данные каждого участника
        collected_data = []
        for participant in participants:
            user_data = {
                'user_id': participant.id,
                'username': participant.username,
                'first_name': participant.first_name,
                'last_name': participant.last_name,
                'phone': participant.phone,
                'is_bot': participant.bot,
                'is_premium': participant.premium,
                'status': str(participant.status),
                'last_seen': str(participant.status),
                'group_id': entity.id,
                'group_title': entity.title,
                'joined_date': datetime.now().isoformat(),
                'message_count': 0,
                'media_count': 0
            }
            
            # Анализируем активность пользователя
            try:
                messages = await client(GetHistoryRequest(
                    peer=entity,
                    limit=100,
                    offset_id=0,
                    offset_date=None,
                    add_offset=0,
                    max_id=0,
                    min_id=0,
                    hash=0
                ))
                
                user_messages = [msg for msg in messages.messages if msg.sender_id == participant.id]
                user_data['message_count'] = len(user_messages)
                user_data['media_count'] = len([msg for msg in user_messages if msg.media])
                
            except Exception as e:
                logging.error(f"Error analyzing user {participant.id}: {e}")
            
            collected_data.append(user_data)
            
            # Сохраняем в базу данных
            save_user_data(user_data)
        
        return collected_data
        
    except Exception as e:
        logging.error(f"Error collecting group data: {e}")
        return None

# Сохранение данных в БД
def save_user_data(user_data):
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR REPLACE INTO users 
        (user_id, username, first_name, last_name, phone, is_bot, is_premium, 
         status, last_seen, group_id, group_title, joined_date, message_count, media_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user_data['user_id'], user_data['username'], user_data['first_name'],
        user_data['last_name'], user_data['phone'], user_data['is_bot'],
        user_data['is_premium'], user_data['status'], user_data['last_seen'],
        user_data['group_id'], user_data['group_title'], user_data['joined_date'],
        user_data['message_count'], user_data['media_count']
    ))
    
    conn.commit()
    conn.close()

# Экспорт данных
def export_data(format_type='json'):
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users')
    users = cursor.fetchall()
    
    if format_type == 'json':
        columns = [description[0] for description in cursor.description]
        data = [dict(zip(columns, user)) for user in users]
        
        with open('users_data.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
    elif format_type == 'csv':
        import csv
        with open('users_data.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([description[0] for description in cursor.description])
            writer.writerows(users)
    
    conn.close()
    return f"users_data.{format_type}"

# Обработчики команд бота
@bot.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    await event.respond(
        "🚀 Бот для сбора данных участников групп активирован!\n\n"
        "Команды:\n"
        "/collect <ссылка_на_группу> - Собрать данные участников\n"
        "/export <формат> - Экспортировать данные (json/csv)\n"
        "/stats - Статистика собранных данных\n"
        "/help - Помощь"
    )

@bot.on(events.NewMessage(pattern='/collect'))
async def collect_handler(event):
    try:
        group_link = event.text.split(' ', 1)[1]
        await event.respond("🔄 Начинаю сбор данных... Это может занять некоторое время.")
        
        # Запускаем сбор данных
        collected_data = await collect_group_data(group_link)
        
        if collected_data:
            await event.respond(
                f"✅ Сбор данных завершен!\n"
                f"📊 Собрано записей: {len(collected_data)}\n"
                f"💾 Данные сохранены в базу данных\n"
                f"📤 Используйте /export для выгрузки данных"
            )
        else:
            await event.respond("❌ Ошибка при сборе данных. Проверьте ссылку на группу.")
            
    except IndexError:
        await event.respond("❌ Укажите ссылку на группу: /collect <ссылка>")
    except Exception as e:
        await event.respond(f"❌ Ошибка: {str(e)}")

@bot.on(events.NewMessage(pattern='/export'))
async def export_handler(event):
    try:
        format_type = event.text.split(' ', 1)[1] if len(event.text.split()) > 1 else 'json'
        
        if format_type not in ['json', 'csv']:
            await event.respond("❌ Поддерживаемые форматы: json, csv")
            return
        
        await event.respond(f"📤 Экспортирую данные в формате {format_type.upper()}...")
        
        filename = export_data(format_type)
        
        await event.respond(
            f"✅ Экспорт завершен!\n"
            f"📁 Файл: {filename}\n"
            f"💾 Данные готовы для скачивания"
        )
        
    except Exception as e:
        await event.respond(f"❌ Ошибка экспорта: {str(e)}")

@bot.on(events.NewMessage(pattern='/stats'))
async def stats_handler(event):
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM users')
    total_users = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(DISTINCT group_id) FROM users')
    total_groups = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_bot = 1')
    total_bots = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_premium = 1')
    total_premium = cursor.fetchone()[0]
    
    conn.close()
    
    await event.respond(
        f"📊 Статистика собранных данных:\n\n"
        f"👥 Всего пользователей: {total_users}\n"
        f"🏢 Всего групп: {total_groups}\n"
        f"🤖 Ботов: {total_bots}\n"
        f"⭐ Premium пользователей: {total_premium}"
    )

@bot.on(events.NewMessage(pattern='/help'))
async def help_handler(event):
    await event.respond(
        "🔧 Помощь по использованию бота:\n\n"
        "1️⃣ Добавьте бота в группу как администратора\n"
        "2️⃣ Используйте /collect <ссылка> для сбора данных\n"
        "3️⃣ Используйте /export для выгрузки данных\n"
        "4️⃣ Используйте /stats для просмотра статистики\n\n"
        "⚠️ Внимание: Бот собирает только публично доступную информацию"
    )

# Запуск бота
async def main():
    # Инициализируем базу данных
    init_database()
    
    # Запускаем клиент
    await client.start()
    
    # Запускаем бота с токеном
    await bot.start(bot_token=BOT_TOKEN)
    
    # Запускаем бота
    await bot.run_until_disconnected()

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main()) 