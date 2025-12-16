# 🚀 Быстрый старт VidSumAI

## Шаг 1: Установка зависимостей

```bash
pip install -r requirements.txt
```

## Шаг 2: Установка FFmpeg

**Windows:**
1. Скачайте FFmpeg с https://ffmpeg.org/download.html
2. Распакуйте и добавьте в PATH

**Linux:**
```bash
sudo apt-get install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

## Шаг 3: Настройка конфигурации

Откройте `config.py` и укажите:

1. **Telegram API:**
   - `API_ID` и `API_HASH` - получите на https://my.telegram.org/
   - `SUMMARY_BOT_TOKEN` - получите у @BotFather

2. **Настройки оплаты:**
   - `SUBSCRIPTION_PRICE` - цена подписки
   - `SUBSCRIPTION_DURATION_DAYS` - длительность подписки

## Шаг 4: Запуск бота

```bash
python run_summary_bot.py
```

## Шаг 5: Тестирование

1. Найдите вашего бота в Telegram
2. Отправьте `/start`
3. Активируйте тестовую подписку: `/activate TEST2026`
4. Отправьте видео файл боту
5. Дождитесь саммари!

## ⚠️ Важно

- Первый запуск может занять время (загрузка модели Whisper)
- Убедитесь, что FFmpeg установлен и доступен в PATH
- Для продакшена используйте переменные окружения вместо config.py

## 🔧 Решение проблем

**Ошибка "FFmpeg not found":**
- Убедитесь, что FFmpeg установлен
- Проверьте PATH: `ffmpeg -version`

**Ошибка при обработке видео:**
- Проверьте формат видео (поддерживаются: mp4, mkv, avi, mov)
- Убедитесь, что видео содержит аудио
- Проверьте размер и длительность видео

