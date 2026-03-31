# SmartCommAI LinkedIn Content Bot 🤖

Telegram-бот, который автоматически генерирует статьи для LinkedIn
и отправляет их вам в Telegram по расписанию.

## Что делает бот

- 📅 **Вторник 12:00 MSK** — генерирует статью на **английском**
- 📅 **Четверг 12:00 MSK** — генерирует статью на **французском**
- 🤖 Использует **2 AI-агента**: Writer (пишет) → Editor (редактирует)
- 📋 Отправляет готовую статью в Telegram — вы копируете и публикуете в LinkedIn
- 🔄 Кнопка "Новая версия" — если статья не понравилась

## Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Приветствие и справка |
| `/generate_en` | Сгенерировать статью на EN прямо сейчас |
| `/generate_fr` | Сгенерировать статью на FR прямо сейчас |
| `/topics` | Посмотреть оставшиеся темы |
| `/status` | Статус бота |

## Быстрый старт

### 1. Получите ключи

- **Anthropic API Key**: зайдите на [console.anthropic.com](https://console.anthropic.com) → API Keys → Create Key
- **Telegram Bot Token**: напишите [@BotFather](https://t.me/BotFather) → `/newbot` → скопируйте токен
- **Ваш Chat ID**: напишите [@userinfobot](https://t.me/userinfobot) → он пришлёт ваш ID

### 2. Деплой на Railway (рекомендуется)

1. Создайте репозиторий на GitHub и загрузите все файлы
2. Зайдите на [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Выберите ваш репозиторий
4. Добавьте переменные окружения (Variables):
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   TELEGRAM_BOT_TOKEN=1234567890:ABC...
   TELEGRAM_CHAT_ID=123456789
   ```
5. Railway автоматически подхватит Dockerfile и запустит бот

### 3. Или запуск локально

```bash
# Клонируйте и перейдите в папку
cd linkedin-bot

# Установите зависимости
pip install -r requirements.txt

# Задайте переменные окружения
export ANTHROPIC_API_KEY="sk-ant-..."
export TELEGRAM_BOT_TOKEN="1234567890:ABC..."
export TELEGRAM_CHAT_ID="123456789"

# Запустите
python bot.py
```

## Альтернативные хостинги

| Платформа | Бесплатно? | Сложность |
|-----------|-----------|-----------|
| **Railway.app** | ~$5/мес (Trial бесплатный) | ⭐ Легко |
| **Render.com** | Бесплатный тариф | ⭐ Легко |
| **Fly.io** | Бесплатный тариф | ⭐⭐ Средне |
| **VPS (Hetzner)** | от €4/мес | ⭐⭐⭐ Сложнее |

## Стоимость

- **Claude API**: ~$0.10-0.15 за статью (Sonnet) × 8 статей/мес ≈ **$1/мес**
- **Хостинг**: $0-5/мес
- **Итого**: ~$1-6/мес

## Структура файлов

```
linkedin-bot/
├── bot.py              # Основной скрипт бота
├── requirements.txt    # Python-зависимости
├── Dockerfile          # Для деплоя на Railway/Render
├── .env.example        # Пример переменных окружения
└── README.md           # Эта инструкция
```
