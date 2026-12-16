# BorussiaReporter
Translate articles from borussia.de and post it on Naver Cafe Borussia Park Korea

## 환경 변수 / Secrets
- 기존: `GOOGLE_API_KEY`, `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET`, `NAVER_REFRESH_TOKEN`, `NAVER_CLUB_ID`, `NAVER_MENU_ID`(본 카페)
- 외부 기사(Tavily): `TAVILY_API_KEY`
- 모의 카페: `NAVER_CLUB_ID_TEST`, `NAVER_MENU_ID_TEST`
- 스위치: `TARGET=test|prod`(기본 test), `DRY_RUN=1`(번역만, 업로드 없음), `EXTERNAL_ENABLED=0`(외부 기사 끄기), `EXTERNAL_MAX_POSTS`(1회 최대 건수, 기본 5)

- 언론사별 게시판: `NAVER_MENU_ID_{RP|SKY|BILD}_TEST`(모의 카페), `NAVER_MENU_ID_{RP|SKY|BILD}`(본 카페). 미설정이면 기본 게시판(`NAVER_MENU_ID[_TEST]`)에 올라갑니다.

외부 기사는 RP Online / Sky Sport(sport.sky.de) / Bild 대상이며 유료(paywall) 기사는 건너뜁니다.
처리한 URL 메타데이터만 `data/external_history.json`에 저장합니다(원문 미저장).

외부 기사에는 기사 페이지의 대표 사진(og:image) 1장이 첨부됩니다(실패하면 사진 없이 게시). `RESET_SKIPPED=1`이면 이전에 유료/무관으로 스킵된 URL을 다시 평가합니다.

외부 기사는 기본적으로 한국어 불릿 요약 + 원문 링크로 올라가며, 제목은 `[매체명] 제목` 형태이며 `<카테고리>` 태그는 붙이지 않습니다. 인터뷰·기자회견(제목/URL에 Interview, Stimmen, Pressekonferenz 등)은 전문 번역합니다. `EXTERNAL_MODE=full`(레포 Variables)이면 전부 전문 번역합니다.

외부 기사는 게시 시각 기준 24시간 이내(`EXTERNAL_MAX_AGE_HOURS`)만 올립니다. 게시 시각은 Tavily 날짜에 시각이 없으면 기사 페이지 메타(article:published_time, JSON-LD 등)로 보강하며, 끝내 알 수 없으면 스킵합니다.

RP Online(`rp_scraper.py`)과 Bild(`bild_scraper.py`)는 Tavily 대신 직접 스크랩합니다(목록 → 기사 페이지의 게시 시각/`isAccessibleForFree`/본문). 목록을 못 읽으면 해당 매체는 자동으로 Tavily로 대체됩니다. Sky(403)는 Tavily를 씁니다. Kicker는 자동 접근을 금지(robots.txt)하고 봇 차단이 있어 대상에서 제외했습니다. 라이브티커 기사는 제외합니다.

**수집원 전환(선택)**: Variable `EXTERNAL_SOURCE=medienspiegel`로 두면 구단 [Medienspiegel](https://www.borussia.de/medienspiegel)(Playwright)에서 기사 링크를 모으고, RP/Bild는 기사 페이지를 직접 읽어 본문·게시 시각을 얻습니다(Sky는 Tavily extract). 목록의 광고(Anzeige)·미지원 매체(Kicker, spox 등)는 제외하며, 목록을 못 읽으면 기존 방식으로 자동 대체됩니다. 기본값은 `direct`(기존 방식).

Medienspiegel 방식에서는 spox·GladbachLive 기사도 수집하며(파서 없이 기사 페이지 메타 + Tavily extract), 게시판은 "기타" 1개(`NAVER_MENU_ID_OTHER`, 테스트는 `NAVER_MENU_ID_OTHER_TEST`)를 공유합니다. 미설정이면 기본 게시판으로 올라갑니다.

1회 업로드 상한은 `EXTERNAL_MAX_POSTS`(기본 8), 매체당 `EXTERNAL_MAX_PER_OUTLET`(기본 3)이며 매체별 라운드로빈으로 고릅니다. 전문 번역은 제목/URL에 Interview·Stimmen·Pressekonferenz·PK·im Gespräch가 있는 기사만 해당합니다.

여러 매체가 같은 소식을 쓴 경우 `EXTERNAL_OUTLET_PRIORITY`(기본 `RP,SKY,BILD`) 순서로 한 매체 기사만 남깁니다(인터뷰·기자회견 기사는 항상 우선).

## 웹사이트용 번역 기사 (data/news_posts.json)
카페 업로드가 성공할 때마다 번역 결과를 `data/news_posts.json`(최근 60건)에 남깁니다. BorussiaKoreaDotCom 사이트가 이 파일을 읽어 기사 상세 페이지를 보여 줍니다.
- 공식 기사: 전문 번역. 외부 매체: 카페에 올린 그대로(요약, 인터뷰·기자회견은 전문).
- 사진은 복사하지 않고 원본 URL만 저장합니다. 이 파일에 쓰다 실패해도 카페 업로드에는 영향이 없습니다(`site_posts.safe_save`).
- 테스트: `python -m unittest tests.test_site_posts`
