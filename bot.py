import base64
import json
import os
import time
from io import BytesIO
from pathlib import Path

import requests
import telebot
from telebot import types
from dotenv import load_dotenv

load_dotenv()

TOKEN_FILE = Path("generated/iam_token.json")
GIF_LOADER = Path("static/loading.gif")
GEN_DIR = Path("generated")

GEN_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync"
OP_URL = "https://llm.api.cloud.yandex.net:443/operations/{}"


def get_iam_token() -> str:
    if not TOKEN_FILE.exists():
        raise RuntimeError("IAM token file not found. Run update_token.py first.")
    with open(TOKEN_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    token = data.get("iam_token")
    if not token:
        raise RuntimeError("iam_token is missing in iam_token.json")
    return token


def poll_image(request_id: str, iam_token: str, folder_id: str, timeout_sec: int = 60, interval_sec: int = 3) -> bytes:
    headers = {
        "Authorization": f"Bearer {iam_token}",
        "x-folder-id": folder_id,
    }
    deadline = time.time() + timeout_sec

    while time.time() < deadline:
        r = requests.get(OP_URL.format(request_id), headers=headers, timeout=30)
        r.raise_for_status()
        payload = r.json()

        resp = payload.get("response") or {}
        img_b64 = resp.get("image")
        if img_b64:
            return base64.b64decode(img_b64)

        time.sleep(interval_sec)

    raise TimeoutError(f"Image generation timeout after {timeout_sec}s (request_id={request_id})")


def generate_image(prompt: str, folder_id: str) -> Path:
    iam_token = get_iam_token()

    headers = {
        "Authorization": f"Bearer {iam_token}",
        "x-folder-id": folder_id,
        "Content-Type": "application/json",
    }

    data = {
        "modelUri": f"art://{folder_id}/yandex-art/latest",
        "generationOptions": {
            "seed": str(int(time.time()) % 1000000),
            "aspectRatio": {"widthRatio": "2", "heightRatio": "1"},
        },
        "messages": [{"weight": "1", "text": prompt}],
    }

    r = requests.post(GEN_URL, headers=headers, json=data, timeout=30)
    r.raise_for_status()

    request_id = r.json().get("id")
    if not request_id:
        raise RuntimeError(f"No request id in response: {r.text}")

    image_bytes = poll_image(request_id, iam_token, folder_id, timeout_sec=90, interval_sec=3)

    GEN_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GEN_DIR / f"image_{request_id}.jpeg"
    out_path.write_bytes(image_bytes)
    return out_path


def register_handlers(bot: telebot.TeleBot, folder_id: str) -> None:
    @bot.message_handler(commands=["picture"])
    def on_picture(message):
        try:
            parts = message.text.split(" ", 1)
            if len(parts) < 2 or not parts[1].strip():
                bot.reply_to(message, "Формат: /picture <описание изображения>")
                return

            prompt = parts[1].strip()

            if GIF_LOADER.exists():
                gif_bytes = GIF_LOADER.read_bytes()
                loading_message = bot.send_animation(
                    message.chat.id,
                    BytesIO(gif_bytes),
                    caption="Генерирую изображение…",
                )
            else:
                loading_message = bot.send_message(message.chat.id, "Генерирую изображение…")

            image_path = generate_image(prompt, folder_id)

            with open(image_path, "rb") as img:
                if isinstance(loading_message, types.Message) and loading_message.content_type == "animation":
                    bot.edit_message_media(
                        media=types.InputMediaPhoto(img),
                        chat_id=message.chat.id,
                        message_id=loading_message.message_id,
                    )
                else:
                    bot.send_photo(message.chat.id, img)

        except Exception as e:
            bot.reply_to(message, f"Ошибка: {e}")


def main() -> None:
    telegram_token = os.getenv("TELEGRAM_TOKEN")
    folder_id = os.getenv("YANDEX_FOLDER_ID")
    if not telegram_token:
        raise RuntimeError("env TELEGRAM_TOKEN is not set")
    if not folder_id:
        raise RuntimeError("env YANDEX_FOLDER_ID is not set")

    bot = telebot.TeleBot(telegram_token)
    register_handlers(bot, folder_id)
    print("Bot started")
    bot.polling(none_stop=True)


if __name__ == "__main__":
    main()
