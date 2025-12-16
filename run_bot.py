#!/usr/bin/env python3
"""
Скрипт запуска Telegram Data Collector Bot
"""

import sys
import os
import logging
from pathlib import Path

# Добавляем текущую директорию в путь
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Импортируем основной модуль
try:
    from telegram_data_collector_bot import main
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    print("Убедитесь, что все файлы находятся в одной папке")
    sys.exit(1)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

if __name__ == '__main__':
    try:
        print("🚀 Запуск Telegram Data Collector Bot...")
        print("⚙️ Убедитесь, что бот настроен в config.py")
        print("⏳ Запуск...")
        
        # Запускаем бота
        import asyncio
        asyncio.run(main())
        
    except KeyboardInterrupt:
        print("\n⏹️ Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        print(f"❌ Критическая ошибка: {e}")
        sys.exit(1) 