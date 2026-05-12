# logo-gen-yandex-art

Генератор логотипов и картинок на **Yandex Art** (Yandex Cloud Foundation Models): веб-интерфейс на **Flask**, опционально **Telegram-бот**. IAM-токен для API обновляется скриптом `update_token.py` из OAuth-токена аккаунта Yandex.

---

## Что понадобится

| Что | Зачем |
|-----|--------|
| Аккаунт **Yandex** | Вход в облако и получение OAuth-токена |
| **Yandex Cloud** с [подключённым платёжным аккаунтом](https://cloud.yandex.ru/docs/billing/concepts/billing-account) | Доступ к платным API (в т.ч. генерация изображений) |
| **Каталог** (folder) в облаке | Переменная `YANDEX_FOLDER_ID` |
| **OAuth-токен** пользователя | Переменная `YANDEX_OAUTH_TOKEN` → обмен на IAM в `update_token.py` |
| **Токен бота** (опционально) | `TELEGRAM_TOKEN` только для `bot.py` |

В репозиторий **не попадают** `.env`, `generated/iam_token.json` и сгенерированные изображения (см. `.gitignore`).

---

## 1. Регистрация и облако

1. Зайдите в [консоль Yandex Cloud](https://console.cloud.yandex.ru/).
2. Создайте **облако** и **каталог** (folder), если их ещё нет: [инструкция «Начало работы»](https://cloud.yandex.ru/docs/overview/quickstart).
3. Подключите **платёжный аккаунт** и убедитесь, что на нём нет блокировок: [Биллинг](https://console.cloud.yandex.ru/billing).

Без активного биллинга запросы к Foundation Models / генерации изображений обычно не проходят.

---

## 2. Где взять `YANDEX_FOLDER_ID` (идентификатор каталога)

1. [Консоль](https://console.cloud.yandex.ru/) → слева выберите нужный **каталог** (не обязательно верхний уровень «Облако»).
2. На странице каталога откройте блок **«Обзор»** — поле **«Идентификатор каталога»** (формат `b1g...`).
3. Либо скопируйте из URL: `.../folders/<вот_этот_id>/...`.

Это значение подставьте в `.env` как `YANDEX_FOLDER_ID`.

---

## 3. Где взять `YANDEX_OAUTH_TOKEN` (OAuth-токен Yandex)

Это **не** IAM-токен и **не** секретный ключ сервисного аккаунта. Скрипт сам запрашивает IAM по OAuth через [API создания IAM-токена](https://cloud.yandex.ru/docs/iam/api-ref/authentication#iam-token).

### Вариант A — через страницу авторизации (удобно для разработки)

1. В том же браузере войдите в аккаунт Yandex, который имеет доступ к нужному каталогу в облаке.
2. Откройте ссылку (клиент OAuth для сценариев с Yandex Cloud CLI; токен приходит в **фрагменте URL** после перенаправления):

   `https://oauth.yandex.ru/authorize?response_type=token&client_id=1a6990aa636648e9b2ef855fa7bec2e2`

3. Разрешите доступ. Браузер перенаправит на адрес вида  
   `https://localhost...#access_token=AQAAAAA...&...`  
   Скопируйте значение **`access_token`** (от `AQ` до следующего `&`).

4. Вставьте в `.env`:  
   `YANDEX_OAUTH_TOKEN=скопированное_значение`

Подробнее про обмен OAuth → IAM: [документация IAM — получение IAM-токена](https://cloud.yandex.ru/docs/iam/operations/iam-token/create).

### Вариант B — Yandex Cloud CLI (`yc`)

1. Установите [Yandex Cloud CLI](https://cloud.yandex.ru/docs/cli/quickstart).
2. Выполните `yc init` и авторизуйтесь.
3. OAuth-токен CLI сохраняет в профиле; при необходимости его можно посмотреть в конфигурации профиля или получить повторно через процесс авторизации CLI — см. [Аутентификация в CLI](https://cloud.yandex.ru/docs/cli/operations/authentication/user).

Если используете только CLI, альтернатива скрипту — команда получения IAM-токена из профиля (см. `yc iam create-token` в [справке](https://cloud.yandex.ru/docs/cli/cli-ref/managed-services/iam/create-token)); наш проект рассчитан на **`update_token.py` + `YANDEX_OAUTH_TOKEN`**.

**Важно:** OAuth-токен даёт доступ к ресурсам от имени вашего пользователя — храните его только в `.env`, не публикуйте и не коммитьте.

---

## 4. Роли и доступ к генерации изображений

У аккаунта, от имени которого вызывается API, в выбранном каталоге должны быть права на использование нужных сервисов (как минимум работа с **Foundation Models** / генерация через Art в этом каталоге). Если получаете `403` или сообщение о запрете — проверьте [роли IAM в каталоге](https://cloud.yandex.ru/docs/iam/concepts/access-control/roles) и квоты в консоли.

---

## 5. Telegram: `TELEGRAM_TOKEN` (только для `bot.py`)

1. В Telegram откройте [@BotFather](https://t.me/BotFather).
2. Команда `/newbot` (или используйте существующего бота) → скопируйте **HTTP API token**.
3. В `.env`: `TELEGRAM_TOKEN=...`

Для веб-приложения (`app.py`) токен Telegram **не нужен**.

---

## 6. Установка и запуск

```bash
git clone https://github.com/sesh84-spec/logo-gen-yandex-art.git
cd logo-gen-yandex-art

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
copy .env.example .env          # Windows: скопируйте и заполните
# cp .env.example .env          # Linux / macOS
```

Заполните `.env` значениями из шагов 2–5, затем:

```bash
python update_token.py
```

Должен появиться файл `generated/iam_token.json`. Дальше:

```bash
python app.py
```

Откройте в браузере: `http://127.0.0.1:5000`.

Telegram-бот:

```bash
python bot.py
```

В чате с ботом: `/picture ваш текст промпта`.

CLI-пример (одна картинка в файл):

```bash
python main.py "описание сцены" -o out.jpeg
```

---

## 7. Обновление IAM-токена

IAM-токен недолговечен. Если запросы начинают отвечать `401`:

```bash
python update_token.py
```

Для фонового обновления раз в час:

```bash
python update_token.py --watch
```

---

## 8. Публикация на GitHub

Репозиторий: **[logo-gen-yandex-art](https://github.com/sesh84-spec/logo-gen-yandex-art)**.

```bash
git remote add origin https://github.com/sesh84-spec/logo-gen-yandex-art.git
git push -u origin main
```

Не коммитьте `.env` и `generated/iam_token.json`.

---

## Структура проекта

| Файл | Назначение |
|------|------------|
| `app.py` | Flask, форма «форма / стиль / описание» |
| `logo_gen.py` | Вызов Yandex Art, сохранение в `static/generated/` |
| `update_token.py` | OAuth → IAM, запись в `generated/iam_token.json` |
| `bot.py` | Telegram, команда `/picture` |
| `main.py` | Одноразовая генерация из командной строки |
| `dz/` | Дополнительные изображения (материалы задания) |

---

## Лицензия

Учебный проект; при необходимости добавьте свою лицензию.
