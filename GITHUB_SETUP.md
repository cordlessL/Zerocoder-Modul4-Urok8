# Инструкция по отправке кода в GitHub

## Шаг 1: Установка Git (если не установлен)

1. Скачайте Git для Windows: https://git-scm.com/download/win
2. Установите Git с настройками по умолчанию
3. Перезапустите терминал/PowerShell

## Шаг 2: Создание репозитория на GitHub

1. Перейдите на https://github.com/new
2. Заполните:
   - **Repository name**: `modul4urok8` (или другое имя)
   - **Description**: "Мониторинг конкурентов - Мультимодальное приложение"
   - Выберите **Public** или **Private**
   - НЕ добавляйте README, .gitignore или лицензию (они уже есть)
3. Нажмите **Create repository**

## Шаг 3: Инициализация Git в проекте

Откройте PowerShell в папке проекта и выполните:

```powershell
# Перейдите в папку проекта
cd D:\Cursor\modul4urok8

# Инициализируйте git репозиторий
git init

# Добавьте все файлы (кроме тех, что в .gitignore)
git add .

# Сделайте первый коммит
git commit -m "Initial commit: Мониторинг конкурентов - мультимодальное приложение"

# Добавьте remote репозиторий (замените YOUR_USERNAME на ваш GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/modul4urok8.git

# Отправьте код в GitHub
git branch -M main
git push -u origin main
```

## Шаг 4: Если репозиторий уже существует

Если вы уже создали репозиторий на GitHub, используйте его URL:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/REPOSITORY_NAME.git
git branch -M main
git push -u origin main
```

## Шаг 5: Настройка Git (если первый раз)

Если это первый раз использования Git, настройте имя и email:

```powershell
git config --global user.name "Ваше Имя"
git config --global user.email "your.email@example.com"
```

## Важные замечания

⚠️ **НЕ коммитьте файл `.env`** - он содержит секретные ключи и уже добавлен в `.gitignore`

✅ Файлы, которые будут отправлены:
- Все Python файлы (.py)
- HTML файлы
- requirements.txt
- README.md
- config.py
- .gitignore
- env.example

❌ Файлы, которые НЕ будут отправлены (благодаря .gitignore):
- venv/ (виртуальное окружение)
- __pycache__/ (кэш Python)
- .env (секретные ключи)
- history.json (локальная история)

## Дополнительные команды

### Посмотреть статус файлов:
```powershell
git status
```

### Добавить конкретный файл:
```powershell
git add имя_файла.py
```

### Сделать коммит с сообщением:
```powershell
git commit -m "Описание изменений"
```

### Отправить изменения:
```powershell
git push
```

### Посмотреть историю коммитов:
```powershell
git log
```
