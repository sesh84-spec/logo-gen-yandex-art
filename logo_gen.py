import base64
import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv
from flask import url_for

load_dotenv()

FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")

TOKEN_FILE = Path("generated/iam_token.json")

GEN_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync"
OP_URL = "https://llm.api.cloud.yandex.net:443/operations/{}"


def _get_iam_token() -> str:
    if not TOKEN_FILE.exists():
        raise RuntimeError("Файл generated/iam_token.json не найден. Запусти update_token.py.")
    with open(TOKEN_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    token = data.get("iam_token")
    if not token:
        raise RuntimeError("В generated/iam_token.json нет поля iam_token.")
    return token


def _poll_image_base64(request_id: str, headers: dict, timeout_sec: int = 120, interval_sec: int = 3) -> str:
    deadline = time.time() + timeout_sec

    while time.time() < deadline:
        r = requests.get(OP_URL.format(request_id), headers=headers, timeout=30)
        r.raise_for_status()
        payload = r.json()

        resp = payload.get("response") or {}
        img_b64 = resp.get("image")
        if img_b64:
            return img_b64

        time.sleep(interval_sec)

    raise TimeoutError(f"Генерация не завершилась за {timeout_sec} секунд (request_id={request_id}).")


def generate_logo(forma: str, style: str, description: str) -> str:
    """
    Возвращает URL до картинки для вставки в HTML (через /static/...).
    В случае ошибки — бросает исключение (его обработает Flask).
    """
    if not FOLDER_ID:
        raise RuntimeError("Переменная окружения YANDEX_FOLDER_ID не задана в .env.")

    iam_token = _get_iam_token()

    headers = {
        "Authorization": f"Bearer {iam_token}",
        "x-folder-id": FOLDER_ID,
        "Content-Type": "application/json",
    }

    prompt = (
        f"Нарисуй логотип в форме {forma} под описание: {description}. "
        f"Стиль: {style}. "
        f"Логотип, чистый однотонный фон, высокая читабельность, без текста, высокое качество."
    )

    data = {
        "modelUri": f"art://{FOLDER_ID}/yandex-art/latest",
        "generationOptions": {
            "seed": str(int(time.time() * 1000) % 1_000_000),
            "aspectRatio": {"widthRatio": "1", "heightRatio": "1"},
        },
        "messages": [{"weight": "1", "text": prompt}],
    }

    r = requests.post(GEN_URL, headers=headers, json=data, timeout=30)
    r.raise_for_status()

    request_id = r.json().get("id")
    if not request_id:
        raise RuntimeError("В ответе нет id запроса генерации.")

    op_headers = {
        "Authorization": f"Bearer {iam_token}",
        "x-folder-id": FOLDER_ID,
    }

    img_b64 = _poll_image_base64(request_id, op_headers, timeout_sec=180, interval_sec=3)
    img_bytes = base64.b64decode(img_b64)

    out_dir = Path("static/generated")
    out_dir.mkdir(parents=True, exist_ok=True)

    filename = f"logo_{request_id}.jpeg"
    out_path = out_dir / filename
    out_path.write_bytes(img_bytes)

    return url_for("static", filename=f"generated/{filename}")
