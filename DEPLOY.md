# 🚀 Инструкция по деплою на сервер через PuTTY

## Подготовка на локальной машине

1. **Убедитесь, что проект готов к коммиту:**
   ```bash
   git status
   ```

2. **Добавьте все файлы:**
   ```bash
   git add .
   ```

3. **Создайте коммит:**
   ```bash
   git commit -m "Initial commit: VidSumAI - Video Summary Bot with Whisper AI"
   ```

4. **Подключите удаленный репозиторий (если еще не подключен):**
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   ```

5. **Отправьте код на GitHub:**
   ```bash
   git push -u origin main
   ```
   (или `master` вместо `main`, в зависимости от вашего репозитория)

## Подключение к серверу через PuTTY

1. **Откройте PuTTY**
2. **Введите данные сервера:**
   - Host Name (or IP address): `ваш_сервер_ip`
   - Port: `22` (обычно для SSH)
   - Connection type: `SSH`
3. **Нажмите "Open"**
4. **Введите логин и пароль** (или используйте SSH ключ)

## Установка на сервере

### Шаг 1: Обновление системы

```bash
sudo apt update
sudo apt upgrade -y
```

### Шаг 2: Установка Python и pip

```bash
sudo apt install python3 python3-pip python3-venv -y
```

### Шаг 3: Установка FFmpeg

```bash
sudo apt install ffmpeg -y
```

Проверьте установку:
```bash
ffmpeg -version
```

### Шаг 4: Установка Git (если не установлен)

```bash
sudo apt install git -y
```

### Шаг 5: Клонирование репозитория

```bash
# Перейдите в нужную директорию
cd ~
# или
cd /opt

# Клонируйте репозиторий
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Перейдите в директорию проекта
cd YOUR_REPO_NAME
```

### Шаг 6: Создание виртуального окружения

```bash
python3 -m venv venv
source venv/bin/activate
```

### Шаг 7: Установка зависимостей

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Важно:** Установка Whisper может занять время и требует достаточно места на диске.

### Шаг 8: Настройка конфигурации

```bash
# Скопируйте пример конфигурации
cp config.example.py config.py

# Откройте файл для редактирования
nano config.py
```

Вставьте ваши данные:
- `API_ID` и `API_HASH`
- `SUMMARY_BOT_TOKEN`

Сохраните: `Ctrl+O`, затем `Enter`, затем `Ctrl+X`

### Шаг 9: Создание директории для временных файлов

```bash
mkdir -p temp_videos
```

### Шаг 10: Тестовый запуск

```bash
python3 run_summary_bot.py
```

Если всё работает, остановите бота (`Ctrl+C`).

## Настройка автозапуска (systemd)

### Создание сервиса

```bash
sudo nano /etc/systemd/system/vidsumai.service
```

Вставьте следующее содержимое (замените пути на ваши):

```ini
[Unit]
Description=VidSumAI - Video Summary Bot
After=network.target

[Service]
Type=simple
User=ваш_пользователь
WorkingDirectory=/home/ваш_пользователь/YOUR_REPO_NAME
Environment="PATH=/home/ваш_пользователь/YOUR_REPO_NAME/venv/bin"
ExecStart=/home/ваш_пользователь/YOUR_REPO_NAME/venv/bin/python3 /home/ваш_пользователь/YOUR_REPO_NAME/run_summary_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Важно:** Замените:
- `ваш_пользователь` на ваше имя пользователя
- `YOUR_REPO_NAME` на название вашего репозитория

### Активация сервиса

```bash
# Перезагрузите systemd
sudo systemctl daemon-reload

# Включите автозапуск
sudo systemctl enable vidsumai.service

# Запустите сервис
sudo systemctl start vidsumai.service

# Проверьте статус
sudo systemctl status vidsumai.service
```

### Полезные команды для управления сервисом

```bash
# Остановить бота
sudo systemctl stop vidsumai.service

# Запустить бота
sudo systemctl start vidsumai.service

# Перезапустить бота
sudo systemctl restart vidsumai.service

# Посмотреть логи
sudo journalctl -u vidsumai.service -f

# Посмотреть последние логи
sudo journalctl -u vidsumai.service -n 100
```

## Обновление бота

Когда вы обновите код на GitHub:

```bash
# Перейдите в директорию проекта
cd ~/YOUR_REPO_NAME

# Остановите сервис
sudo systemctl stop vidsumai.service

# Получите обновления
git pull

# Активируйте виртуальное окружение (если нужно)
source venv/bin/activate

# Установите новые зависимости (если есть)
pip install -r requirements.txt

# Запустите сервис снова
sudo systemctl start vidsumai.service
```

## Мониторинг и логи

### Просмотр логов в реальном времени

```bash
sudo journalctl -u vidsumai.service -f
```

### Просмотр последних 100 строк логов

```bash
sudo journalctl -u vidsumai.service -n 100
```

### Проверка использования ресурсов

```bash
# Использование памяти и CPU
htop
# или
top

# Использование диска
df -h

# Размер директории проекта
du -sh ~/YOUR_REPO_NAME
```

## Решение проблем

### Бот не запускается

1. Проверьте логи:
   ```bash
   sudo journalctl -u vidsumai.service -n 50
   ```

2. Проверьте конфигурацию:
   ```bash
   python3 -c "from config import *; print('Config OK')"
   ```

3. Проверьте виртуальное окружение:
   ```bash
   source venv/bin/activate
   python3 --version
   pip list
   ```

### Ошибка "FFmpeg not found"

```bash
which ffmpeg
ffmpeg -version
```

Если не установлен:
```bash
sudo apt install ffmpeg -y
```

### Ошибка при установке Whisper

Whisper требует много места. Проверьте свободное место:
```bash
df -h
```

Очистите кэш pip:
```bash
pip cache purge
```

### Проблемы с правами доступа

```bash
# Убедитесь, что у пользователя есть права на директорию
chmod -R 755 ~/YOUR_REPO_NAME
chown -R $USER:$USER ~/YOUR_REPO_NAME
```

## Безопасность

1. **Не храните токены в Git:**
   - Убедитесь, что `config.py` в `.gitignore`
   - Используйте `config.example.py` для примера

2. **Ограничьте доступ к конфигурации:**
   ```bash
   chmod 600 config.py
   ```

3. **Регулярно обновляйте систему:**
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

## Полезные команды

```bash
# Проверка статуса бота
sudo systemctl status vidsumai.service

# Перезапуск бота
sudo systemctl restart vidsumai.service

# Просмотр логов
sudo journalctl -u vidsumai.service -f

# Проверка портов (если нужно)
netstat -tulpn | grep python
```

