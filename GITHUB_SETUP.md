# 📦 Настройка GitHub репозитория

## Шаг 1: Создание репозитория на GitHub

1. Перейдите на https://github.com
2. Нажмите "New repository" (или "+" → "New repository")
3. Заполните данные:
   - **Repository name:** `VidSumAI` (или `vid-sum-ai-bot`)
   - **Description:** "VidSumAI - Telegram bot for video summarization using Whisper AI"
   - **Visibility:** Private (рекомендуется) или Public
   - **НЕ** добавляйте README, .gitignore или лицензию (у нас уже есть)
4. Нажмите "Create repository"

## Шаг 2: Настройка Git (если еще не настроено)

Перед первым коммитом настройте ваше имя и email:

```bash
git config --global user.name "Ваше Имя"
git config --global user.email "ваш@email.com"
```

Или только для этого репозитория:

```bash
git config user.name "Ваше Имя"
git config user.email "ваш@email.com"
```

## Шаг 3: Подключение локального репозитория к GitHub

Выполните следующие команды в терминале (в директории проекта):

```bash
# Добавьте все файлы
git add .

# Создайте первый коммит
git commit -m "Initial commit: VidSumAI - Video Summary Bot with Whisper AI"

# Добавьте remote репозиторий (замените YOUR_USERNAME и YOUR_REPO_NAME)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Переименуйте ветку в main (если нужно)
git branch -M main

# Отправьте код на GitHub
git push -u origin main
```

## Шаг 4: Проверка

1. Обновите страницу репозитория на GitHub
2. Убедитесь, что все файлы загружены
3. Проверьте, что `config.py` НЕ попал в репозиторий (он должен быть в .gitignore)

## Важные замечания

⚠️ **Безопасность:**
- Убедитесь, что `config.py` в `.gitignore`
- НЕ коммитьте файлы с токенами и паролями
- Используйте `config.example.py` как шаблон

## Обновление кода

Когда вы внесете изменения:

```bash
# Проверьте статус
git status

# Добавьте измененные файлы
git add .

# Создайте коммит
git commit -m "Описание изменений"

# Отправьте на GitHub
git push
```

## Клонирование на сервере

После создания репозитория, на сервере выполните:

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

См. `DEPLOY.md` для полной инструкции по установке на сервер.

