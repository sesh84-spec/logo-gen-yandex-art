"""
Пример одноразовой генерации картинки через Yandex Art API.
Нужны: .env с YANDEX_FOLDER_ID и файл generated/iam_token.json (см. update_token.py).
Результат сохраняется в файл (по умолчанию image.jpeg в текущей директории).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import random
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

GEN_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync"
OP_URL = "https://llm.api.cloud.yandex.net:443/operations/{}"
TOKEN_FILE = Path("generated/iam_token.json")


def _load_iam_token() -> str:
    if not TOKEN_FILE.exists():
        raise SystemExit("Нет generated/iam_token.json — сначала выполни: python update_token.py")
    data = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    token = data.get("iam_token")
    if not token:
        raise SystemExit("В iam_token.json отсутствует iam_token")
    return token


def _poll_image(request_id: str, iam_token: str, folder_id: str, timeout_sec: int = 120) -> str:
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
            return img_b64
        time.sleep(3)
    raise TimeoutError(f"Таймаут ожидания операции {request_id}")


def run(prompt: str, out_path: Path, folder_id: str) -> None:
    iam_token = _load_iam_token()
    headers = {
        "Authorization": f"Bearer {iam_token}",
        "x-folder-id": folder_id,
        "Content-Type": "application/json",
    }
    data = {
        "modelUri": f"art://{folder_id}/yandex-art/latest",
        "generationOptions": {
            "seed": str(random.randint(0, 1_000_000)),
            "aspectRatio": {"widthRatio": "2", "heightRatio": "1"},
        },
        "messages": [{"weight": "1", "text": prompt}],
    }

    response = requests.post(GEN_URL, headers=headers, json=data, timeout=30)
    response.raise_for_status()
    request_id = response.json().get("id")
    if not request_id:
        raise SystemExit(f"Нет id в ответе: {response.text}")

    img_b64 = _poll_image(request_id, iam_token, folder_id)
    out_path.write_bytes(base64.b64decode(img_b64))
    print(f"Сохранено: {out_path.resolve()}")


def main() -> None:
    folder_id = os.getenv("YANDEX_FOLDER_ID")
    if not folder_id:
        raise SystemExit("Задай YANDEX_FOLDER_ID в .env")

    parser = argparse.ArgumentParser(description="CLI: одна генерация через Yandex Art")
    parser.add_argument(
        "prompt",
        nargs="?",
        default="нейрокот в толстовке сидит за ноутбуком и программирует",
        help="Текст промпта",
    )
    parser.add_argument("-o", "--output", type=Path, default=Path("image.jpeg"), help="Файл вывода")
    args = parser.parse_args()

    run(args.prompt, args.output, folder_id)


if __name__ == "__main__":
    main()
