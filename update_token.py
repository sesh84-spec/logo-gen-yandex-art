import argparse
import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

OAUTH_TOKEN = os.getenv("YANDEX_OAUTH_TOKEN")
TOKEN_PATH = Path("generated/iam_token.json")
IAM_URL = "https://iam.api.cloud.yandex.net/iam/v1/tokens"


def update_iam_token() -> str | None:
    if not OAUTH_TOKEN:
        print("ERROR: env YANDEX_OAUTH_TOKEN is not set")
        return None

    try:
        TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)

        resp = requests.post(
            IAM_URL,
            headers={"Content-Type": "application/json"},
            json={"yandexPassportOauthToken": OAUTH_TOKEN},
            timeout=30,
        )
        resp.raise_for_status()

        iam_token = resp.json().get("iamToken")
        if not iam_token:
            print(f"ERROR: iamToken not found in response: {resp.text}")
            return None

        with open(TOKEN_PATH, "w", encoding="utf-8") as f:
            json.dump({"iam_token": iam_token, "ts": int(time.time())}, f, ensure_ascii=False)

        print("OK: IAM token updated")
        return iam_token

    except Exception as e:
        print(f"ERROR updating IAM token: {e}")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Обновление IAM-токена для Yandex Cloud API.")
    parser.add_argument(
        "--watch",
        action="store_true",
        help="После первого обновления повторять каждый час (для долгоживущих процессов).",
    )
    args = parser.parse_args()

    update_iam_token()
    if not args.watch:
        return

    while True:
        time.sleep(3600)
        update_iam_token()


if __name__ == "__main__":
    main()
