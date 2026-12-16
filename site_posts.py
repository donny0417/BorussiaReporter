"""웹사이트(BorussiaKoreaDotCom)용 번역 기사 저장.

카페에 올린 번역 결과(공식 기사는 전문, 외부 매체는 카페에 올린 그대로: 요약 또는 인터뷰 전문)를
data/news_posts.json 에 남깁니다. 사진은 복사하지 않고 원본 URL만 기록합니다.
저장 실패는 기존 업로드 흐름에 영향을 주지 않습니다(safe_save).
"""
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import config

POSTS_FILE = os.path.join(config.DATA_DIR, "news_posts.json")
LIMIT = 60


def post_id(link):
    return hashlib.sha1(link.encode("utf-8")).hexdigest()[:10]


def to_iso(value):
    """RFC 822 / ISO 문자열을 UTC ISO로. 해석 불가면 현재 시각."""
    text = (value or "").strip()
    dt = None
    for parse in (datetime.fromisoformat, parsedate_to_datetime):
        try:
            dt = parse(text)
            break
        except (ValueError, TypeError):
            continue
    if dt is None:
        dt = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _http_image(img):
    url = img.get("url") or ""
    return url.startswith(("http://", "https://"))


def build_entry(kind, mode, link, source, translated_text, images=None, lead_image=None, published_at=None):
    """kind: official|external, mode: full|summary. translated_text는 '## 제목' 첫 줄 + 본문."""
    head, _, body = translated_text.strip().partition("\n")
    title = re.sub(r"^#+\s*", "", head).strip()
    return {
        "id": post_id(link),
        "kind": kind,
        "mode": mode,
        "title": title,
        "body": body.strip(),
        "link": link,
        "source": source,
        "published_at": to_iso(published_at),
        "lead_image": lead_image if (lead_image or "").startswith(("http://", "https://")) else None,
        "images": [{"marker": i["marker"], "url": i["url"]} for i in (images or []) if _http_image(i)],
    }


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save(entry, path=POSTS_FILE):
    posts = [p for p in _load(path) if p.get("id") != entry["id"]]
    posts.insert(0, entry)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(posts[:LIMIT], f, ensure_ascii=False, indent=1)


def safe_save(entry, path=POSTS_FILE):
    try:
        save(entry, path)
    except Exception as e:  # 웹사이트용 기록 실패가 카페 업로드를 막으면 안 된다
        print(f"⚠️ 웹사이트용 기사 저장 실패(무시): {e}")
