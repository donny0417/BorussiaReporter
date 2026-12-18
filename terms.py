"""표기 고정 용어집(data/terms.json): 번역 프롬프트에 주입하고, 번역 결과에서 어긋난 표기를 바로잡는다."""
import json
import re

import config

_KO = "가-힣"


def load_terms(path=None):
    try:
        with open(path or config.TERMS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return []
    return [t for t in data if isinstance(t, dict) and t.get("ko") and t.get("de")]


def rule_text(terms=None):
    """번역 프롬프트에 덧붙일 용어 표기 규칙. 용어가 없으면 빈 문자열."""
    terms = load_terms() if terms is None else terms
    lines = [f"- {' / '.join(t['de'])} → {t['ko']}" + (f" ({t['note']})" if t.get("note") else "") for t in terms]
    if not lines:
        return ""
    return ("\n\n[용어 표기 (반드시 준수)]\n아래 용어는 항상 이 한글 표기만 사용하고 다른 음역으로 바꿔 쓰지 마세요. "
            "첫 언급 시 원어 병기 규칙은 그대로 따릅니다.\n" + "\n".join(lines) + "\n")


def apply_terms(text, terms=None):
    """원어(예: Jünter)가 글에 있으면 그 용어의 한글 표기를 고정 표기로 바로잡는다.
    - '한글(원어)' 꼴이면 괄호 앞 한글 단어를 고정 표기로 바꾼다.
    - 알려진 잘못된 표기(variants)는 같은 글 안에서 고정 표기로 바꾼다(독일 인명 '귄터 네처'는 건드리지 않는다)."""
    if not text:
        return text
    terms = load_terms() if terms is None else terms
    for t in terms:
        des = [re.escape(d) for d in t["de"]]
        if not any(re.search(d, text, re.I) for d in des):
            continue
        ko = t["ko"]
        text = re.sub(rf"(?<![{_KO}])[{_KO}]{{1,4}}(?=\**\s*\(\s*(?:{'|'.join(des)})\s*\))", ko, text, flags=re.I)
        for v in t.get("variants", []):
            text = re.sub(rf"(?<![{_KO}]){re.escape(v)}(?! ?네처)", ko, text)
    return text
