# Генератор логотипов (Yandex Art + Flask / Telegram)

Веб-форма и Telegram-бот генерируют изображения через **Yandex Cloud Foundation Models** (модель **Yandex Art**). IAM-токен обновляется из OAuth-токена скриптом `update_token.py`.

## Требования

- Python 3.10+
- Каталог в [Yandex Cloud](https://console.cloud.yandex.ru/) с подключённым биллингом и доступом к генерации изображений
- OAuth-токен Yandex ID (для `update_token.py`)
- Для бота: токен от [@BotFather](https://t.me/BotFather)

## Быстрый старт

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
copy .env.example .env          # заполните переменные
python update_token.py          # создаст generated/iam_token.json
python app.py                   # http://127.0.0.1:5000
```

Telegram-бот:

```bash
python bot.py
```

Команда в чате: `/picture ваш промпт`.

## Переменные окружения

Скопируйте `.env.example` в `.env` и задайте:

| Переменная | Где используется |
|------------|------------------|
| `YANDEX_FOLDER_ID` | Все сценарии (ID каталога в облаке) |
| `YANDEX_OAUTH_TOKEN` | `update_token.py` |
| `TELEGRAM_TOKEN` | Только `bot.py` |

## Дополнительно

- **`main.py`** — одноразовая генерация в файл из командной строки (те же `YANDEX_FOLDER_ID` и `generated/iam_token.json`).
- **`dz/`** — прилагающиеся изображения (материалы задания).

## Публикация на GitHub

- В репозиторий **не** коммитьте `.env`, `generated/iam_token.json` и сгенерированные картинки — они перечислены в `.gitignore`.
- После клона: `pip install -r requirements.txt`, `.env` из `.env.example`, затем `python update_token.py`.

## Лицензия

Учебный проект; при необходимости добавьте свою лицензию.
