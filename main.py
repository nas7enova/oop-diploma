import json
import sys

import requests
from tqdm import tqdm

from settings import TOKEN

BASE_DOG = "https://dog.ceo/api"
HEADERS = {"Authorization": f"OAuth {TOKEN}"}
BASE_YD = "https://cloud-api.yandex.net/v1/disk/resources"
TIMEOUT = (10, 60)

breed = input("Порода (на англ. языке): ").strip().lower()

response = requests.get(f"{BASE_DOG}/breed/{breed}/list", timeout=TIMEOUT)
if response.status_code != 200:
    print("Порода не найдена")
    sys.exit()
subs = response.json()["message"]

targets = [(breed, s) for s in subs] if subs else [(breed, None)]

r_folder = requests.put(
    BASE_YD,
    params={"path": f"/{breed}"},
    headers=HEADERS,
    timeout=TIMEOUT,
)

if r_folder.status_code not in (201, 409):
    print("Не удалось создать папку:", r_folder.status_code, r_folder.text)
    sys.exit()

results = []
for b, s in tqdm(targets, desc=f"Загрузка {breed}"):
    api = (
        f"{BASE_DOG}/breed/{b}/{s}/images/random"
        if s
        else f"{BASE_DOG}/breed/{b}/images/random"
    )
    resp = requests.get(api, timeout=TIMEOUT)
    if resp.status_code != 200:
        tqdm.write(f"[SKIP] нет картинки для {b}/{s}: {resp.status_code}")
        continue

    url_image = resp.json()["message"]
    tail = url_image.split("/")[-1]
    filename = f"{b}_{s}_{tail}" if s else f"{b}_{tail}"

    r_upload = requests.post(
        f"{BASE_YD}/upload",
        params={"path": f"/{breed}/{filename}", "url": url_image},
        headers=HEADERS,
        timeout=TIMEOUT,
    )

    uploaded = r_upload.status_code in (200, 201, 202)

    if not uploaded:
        tqdm.write(
            f"[SKIP] upload {filename}: "
            f"{r_upload.status_code} {r_upload.text[:200]}"
        )

    results.append(
        {
            "breed": b,
            "sub_breed": s,
            "url": url_image,
            "filename": filename,
            "uploaded": uploaded,
            "upload_status": r_upload.status_code,
        }
    )

with open("results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("Готово, см. results.json")
