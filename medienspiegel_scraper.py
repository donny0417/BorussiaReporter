"""구단 공식 사이트 언론 보도 모음(Medienspiegel)에서 외부 기사 링크를 모은다.

페이지는 Next.js 클라이언트 렌더링이라 Playwright로 연다. 각 항목은 제목·매체명·날짜(dd.mm.yyyy, 시각 없음)와
외부 기사로 바로 가는 링크를 가진다. 본문/게시 시각/유료 여부는 기사 페이지에서 따로 읽는다(external_news).
"""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date

URL = "https://www.borussia.de/medienspiegel"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36")
MAX_CLICKS = 2   # "WEITERE MELDUNGEN LADEN" 추가 클릭 횟수(첫 화면 9건이므로 하루치에는 충분)

_ITEMS_JS = """() => Array.from(document.querySelectorAll('li a[target="_blank"]'))
  .filter(a => /Mehr lesen/i.test(a.innerText))
  .map(a => ({href: a.href, text: a.innerText}))"""
_LAUNCH = {}   # 필요하면 executable_path 등 지정(테스트용)
_DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(20\d{2})")


def parse_item(href, text):
    """항목 하나의 (링크, 텍스트) -> dict(url, title, outlet_name, date, sponsored). 해석 불가면 None."""
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    lines = [l for l in lines if not re.fullmatch(r"mehr lesen", l, re.I)]
    if not href or not lines:
        return None
    sponsored = any(re.fullmatch(r"anzeige", l, re.I) for l in lines)
    published = None
    rest = []
    for l in lines:
        m = _DATE_RE.fullmatch(l)
        if m and not published:
            d, mo, y = map(int, m.groups())
            try:
                published = date(y, mo, d).isoformat()
            except ValueError:
                pass
        elif not re.fullmatch(r"anzeige", l, re.I):
            rest.append(l)
    if not rest:
        return None
    return {"url": href, "title": rest[0], "outlet_name": rest[1] if len(rest) > 1 else "",
            "date": published, "sponsored": sponsored}


def _scrape():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(**_LAUNCH)
        try:
            page = browser.new_context(user_agent=UA, locale="de-DE").new_page()
            page.goto(URL, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(2000)
            for _ in range(MAX_CLICKS):
                btn = page.get_by_role("button", name=re.compile("WEITERE MELDUNGEN", re.I))
                if not btn.count():
                    break
                before = len(page.evaluate(_ITEMS_JS))
                btn.first.click()
                page.wait_for_timeout(2000)
                if len(page.evaluate(_ITEMS_JS)) <= before:
                    break
            return page.evaluate(_ITEMS_JS)
        finally:
            browser.close()


def collect(skip_urls=()):
    """[{url, title, outlet_name, date}] 또는 실패/없음 시 None. asyncio 루프 안에서도 안전하도록 별도 스레드에서 실행."""
    try:
        with ThreadPoolExecutor(max_workers=1) as ex:
            raw = ex.submit(_scrape).result(timeout=180)
    except Exception as e:
        print(f"⚠️ Medienspiegel 수집 실패: {e}")
        return None
    items, seen = [], set(skip_urls)
    for r in raw:
        it = parse_item(r["href"], r["text"])
        if not it or it["url"] in seen:
            continue
        if it["sponsored"]:
            print(f"   ⏭️ [Medienspiegel] 광고(Anzeige) 제외: {it['title'][:50]}")
            continue
        seen.add(it["url"])
        items.append(it)
    print(f"📰 Medienspiegel: {len(raw)}건 중 새 항목 {len(items)}건")
    return items or None
