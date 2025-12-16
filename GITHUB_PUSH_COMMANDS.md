# 🚀 Команды для отправки кода на GitHub

После создания репозитория на GitHub выполните эти команды:

## Если вы НЕ включили "Add README" на GitHub:

```bash
# Добавьте все файлы
git add .

# Создайте коммит
git commit -m "Initial commit: VidSumAI - Video Summary Bot with Whisper AI"

# Добавьте remote репозиторий
git remote add origin https://github.com/pofactu/VidSumAI.git

# Переименуйте ветку в main (если нужно)
git branch -M main

# Отправьте код
git push -u origin main
```

## Если вы ВКЛЮЧИЛИ "Add README" на GitHub:

Сначала нужно получить README с GitHub и объединить:

```bash
# Добавьте remote репозиторий
git remote add origin https://github.com/pofactu/VidSumAI.git

# Получите изменения с GitHub
git fetch origin

# Объедините ветки (разрешите конфликт, если нужно)
git pull origin main --allow-unrelated-histories

# Если был конфликт README, выберите наш вариант:
# git checkout --ours README.md
# git add README.md
# git commit -m "Merge: Use local README.md"

# Добавьте все файлы
git add .

# Создайте коммит
git commit -m "Initial commit: VidSumAI - Video Summary Bot with Whisper AI"

# Отправьте код
git push -u origin main
```

## Проверка

После успешной отправки:
1. Обновите страницу репозитория на GitHub
2. Убедитесь, что все файлы загружены
3. Проверьте, что `config.py` НЕ попал в репозиторий (он должен быть в .gitignore)

