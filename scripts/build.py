#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
스파크 위키 (Spark Wiki) — 정적 사이트 빌더
=============================================
data/articles/*.json, data/quizzes.json, data/flashcards.json, config.json, site/ 을 읽어
docs/ 에 GitHub Pages / Vercel 용 완성 정적 HTML 사이트를 생성한다.

실행:  python3 scripts/build.py
"""
from __future__ import annotations

import datetime
import email.utils
import hashlib
import html
import json
import math
import re
import shutil
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"
PAGES = SITE / "pages"
ASSETS = SITE / "assets"
OUT = ROOT / "docs"

CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
BASE = CFG["baseUrl"].rstrip("/")
SITE_NAME = CFG["siteName"]
SITE_NAME_EN = CFG.get("siteNameEn", "Spark Wiki")
TAGLINE = CFG["tagline"]
TODAY_STR = CFG.get("updated") or "2026-12-30"
TODAY = datetime.date.fromisoformat(TODAY_STR)
ADSENSE_CLIENT = (CFG.get("adsenseClientId") or "").strip()
ADSENSE_SLOTS = CFG.get("adsenseSlots") or {}
TISTORY_URL = CFG.get("tistoryUrl", "https://spark-note.tistory.com")
REPO_URL = CFG.get("repoUrl", "https://github.com/johan1117/spark-wiki")
GOOGLE_VERIFY = (CFG.get("googleSiteVerification") or "").strip()
NAVER_VERIFY = (CFG.get("naverSiteVerification") or "").strip()
# GA4 측정 ID 자리 — 비어 있거나 G-XXXX 형식이 아니면 gtag.js 를 전혀 출력하지 않는다.
GA_MEASUREMENT_ID = (CFG.get("gaMeasurementId") or "").strip()
GA_ID_RE = re.compile(r"^G-[A-Z0-9]+$")
GA_ENABLED = bool(GA_ID_RE.match(GA_MEASUREMENT_ID))

# 공개 문의 이메일 자리 — 값이 비어 있으면 contact.html 에 mailto 링크를 출력하지 않는다.
CONTACT_EMAIL = (CFG.get("contactEmail") or "").strip()
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
CONTACT_EMAIL_ENABLED = bool(CONTACT_EMAIL and EMAIL_RE.match(CONTACT_EMAIL))


def normalize_domain(value: str) -> str:
    """customDomain 설정값 정리 — 스킴·경로·후행 슬래시를 떼고 호스트만 남긴다."""
    v = (value or "").strip()
    if not v:
        return ""
    if "//" in v:
        v = urlsplit(v).netloc or urlsplit(v).path
    v = v.split("/")[0].strip().lower()
    return v


CUSTOM_DOMAIN = normalize_domain(CFG.get("customDomain") or "")

# ---------------------------------------------------------------------------
# 카테고리 · 퀴즈 분야 정의
# ---------------------------------------------------------------------------
CALC_COUNT = 12  # 전기 공식 계산기 탭 수 (calculator.html)
CATEGORY_ORDER = ["theory", "machines", "practical", "field"]
CATEGORIES = {
    "theory": {
        "name": "전기이론",
        "label": "전기이론 (필기)",
        "icon": "⚡",
        "desc": "옴의 법칙, 전력·전력량, 교류 회로와 임피던스·역률, 자기학과 전자유도, 직렬·병렬·Y-Δ 결선까지 전기기능사 필기 전기이론의 A to Z.",
        "quizFields": ["theory"],
    },
    "machines": {
        "name": "전기기기 · 설비기준",
        "label": "전기기기 & 설비기준 (필기)",
        "icon": "⚙️",
        "desc": "변압기·유도전동기의 원리와 손실·슬립·기동법, KEC 접지와 누전차단기, 전선 굵기·절연저항, 전기기호·약어 사전.",
        "quizFields": ["machine", "code"],
    },
    "practical": {
        "name": "전기기능사 실기",
        "label": "전기기능사 실기",
        "icon": "🔧",
        "desc": "실기 시험 흐름과 요구사항·실격 사유, 시퀀스 기본 회로(자기유지·인터록·타이머·플리커), 전선 색상·단자대·도통시험, 필수 공구.",
        "quizFields": ["practical"],
    },
    "field": {
        "name": "현장 전기공 · 반도체",
        "label": "현장 전기공 & 반도체 기초",
        "icon": "🏭",
        "desc": "전기 현장 안전(LOTO·정전·활선·감전 응급조치), 케이블 트레이·전선관, 반도체 FAB 전력 계통 기초, 전기기능사 취득 로드맵.",
        "quizFields": ["practical", "code"],
    },
}

QUIZ_FIELD_ORDER = ["theory", "machine", "code", "practical"]
QUIZ_FIELDS = {
    "theory": {"name": "전기이론", "icon": "⚡", "desc": "옴의 법칙 · 교류 회로 · 자기학"},
    "machine": {"name": "전기기기", "icon": "⚙️", "desc": "변압기 · 유도전동기 · 직류기/동기기"},
    "code": {"name": "전기설비기준", "icon": "📘", "desc": "KEC 접지 · 누전차단기 · 전선 · 절연저항"},
    "practical": {"name": "실기·시퀀스·안전", "icon": "🔧", "desc": "실기 요구사항 · 시퀀스 · 공구 · LOTO"},
}

NAV = [
    ("index.html", "홈", "home"),
    ("category/theory.html", "전기이론", "cat:theory"),
    ("category/machines.html", "기기·설비", "cat:machines"),
    ("category/practical.html", "실기", "cat:practical"),
    ("category/field.html", "현장·반도체", "cat:field"),
    ("calculator.html", "계산기", "calculator"),
    ("quiz.html#past", "기출 퀴즈", "pastquiz"),
    ("quiz.html", "퀴즈", "quiz"),
    ("flashcards.html", "암기카드", "flashcards"),
    ("resources.html", "추천 자료", "resources"),
]

CIRCLED = ["①", "②", "③", "④"]

# 정적 자산 버전(내용 해시 앞 8자) — 배포 후 캐시된 구버전 JS/CSS 방지
_AV: dict = {}


def av(name: str) -> str:
    return "?v=" + _AV.get(name, "1")


# ---------------------------------------------------------------------------
# 유틸
# ---------------------------------------------------------------------------
def e(s) -> str:
    """HTML escape (Quotes included)."""
    return html.escape(str(s if s is not None else ""), quote=True)


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s or "")


def text_len(html_text: str) -> int:
    plain = html.unescape(strip_tags(html_text))
    plain = re.sub(r"\s+", " ", plain).strip()
    return len(plain)


def article_plain_text(a: dict) -> str:
    parts = [a.get("intro", "")]
    for s in a.get("sections", []):
        parts.append(s.get("h", ""))
        parts.append(s.get("html", ""))
    fb = a.get("formulaBox") or {}
    for it in fb.get("items", []):
        parts.append(it.get("name", "") + " " + it.get("eq", "") + " " + it.get("note", ""))
    for f in a.get("faqs", []):
        parts.append(f.get("q", "") + " " + f.get("a", ""))
    return html.unescape(strip_tags(" ".join(parts)))


def reading_time(a: dict) -> int:
    n = text_len(article_plain_text(a))
    return max(2, math.ceil(n / 480))


def is_external(href: str) -> bool:
    return bool(re.match(r"^(https?:)?//", href or "", re.I))


# ---------------------------------------------------------------------------
# 광고 슬롯 정책
# ---------------------------------------------------------------------------
# Google Publisher Policy: "publisher 콘텐츠가 없거나 가치가 낮은 화면"에는 광고를 게재하지 않는다.
# 광고 슬롯·AdSense 스크립트는 정적 콘텐츠가 충분한 페이지에만 허용하고,
# 조작 화면(퀴즈·암기 카드)과 정책 페이지·404 에는 코드 자체를 생성하지 않는다.
#   허용: 홈(index.html) · 카테고리(category/*.html) · 위키 본문(articles/*.html) · 계산기(calculator.html) · 추천 자료(resources.html)
#   금지: quiz.html · flashcards.html · about.html · privacy.html · terms.html · contact.html · 404.html
ADS_BLOCKED_PAGES = {
    "quiz.html",
    "flashcards.html",
    "about.html",
    "privacy.html",
    "terms.html",
    "contact.html",
    "404.html",
}


def ads_allowed_for(path: str) -> bool:
    """page path(docs 기준 상대 경로)가 광고 허용 페이지인지 판단한다(허용 목록만 True)."""
    p = (path or "").strip().lstrip("/")
    if not p or p in ADS_BLOCKED_PAGES:
        return False
    if p in ("index.html", "calculator.html", "resources.html"):
        return True
    return bool(re.match(r"^(articles|category)/[a-z0-9-]+\.html$", p))


def ad_slot(slot: str, page: str) -> str:
    """광고 허용 페이지일 때만 슬롯 HTML을 만든다. 허용되지 않은 페이지는 빈 문자열."""
    if not ads_allowed_for(page):
        return ""
    if ADSENSE_CLIENT:
        slot_id = str(ADSENSE_SLOTS.get(slot, "") or "")
        ins_attrs = f'data-ad-client="{e(ADSENSE_CLIENT)}"'
        if slot_id:
            ins_attrs += f' data-ad-slot="{e(slot_id)}"'
        return (
            f'<div class="ad-slot" data-slot="{e(slot)}">'
            f'<ins class="adsbygoogle" style="display:block" {ins_attrs} '
            f'data-ad-format="auto" data-full-width-responsive="true"></ins>'
            f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script>'
            f"</div>"
        )
    return (
        f'<div class="ad-slot" data-slot="{e(slot)}" hidden>'
        f'<div class="ad-placeholder">광고 영역 ({e(slot)}) — 애드센스 승인 후 이 위치에 광고가 표시됩니다</div>'
        f"</div>"
    )


# ---------------------------------------------------------------------------
# 페이지 셸
# ---------------------------------------------------------------------------
THEME_INIT = (
    "<script>(function(){try{var t=localStorage.getItem('sparkWikiTheme');"
    "if(!t){t=(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches)?'dark':'light';}"
    "document.documentElement.setAttribute('data-theme',t);}catch(e){}})();</script>"
)


def header_html(rel: str, active: str) -> str:
    links = []
    for href, label, key in NAV:
        cur = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{rel}{href}"{cur}>{label}</a>')
    nav = "".join(links)
    return (
        '<header class="site-header">'
        '<div class="container header-inner">'
        f'<a class="brand" href="{rel}index.html" aria-label="{e(SITE_NAME)} 홈">'
        '<span class="brand-mark" aria-hidden="true">⚡</span>'
        f'<span><span class="brand-text">{e(SITE_NAME)}</span><small>{e(SITE_NAME_EN)} · 전기기능사 A to Z</small></span>'
        "</a>"
        f'<nav class="site-nav" aria-label="주요 메뉴">{nav}</nav>'
        '<button type="button" class="theme-btn" id="theme-toggle" aria-label="테마 전환" title="테마 전환">🌙</button>'
        "</div>"
        "</header>"
    )


def footer_html(rel: str) -> str:
    cat_links = "".join(
        f'<li><a href="{rel}category/{k}.html">{e(CATEGORIES[k]["name"])}</a></li>' for k in CATEGORY_ORDER
    )
    return (
        '<footer class="site-footer">'
        '<div class="container">'
        '<div class="footer-grid">'
        "<div>"
        f'<div class="footer-brand"><span class="brand-mark" aria-hidden="true">⚡</span> {e(SITE_NAME)} ({e(SITE_NAME_EN)})</div>'
        f"<p>{e(TAGLINE)}</p>"
        "<p>본 사이트의 내용은 학습 참고용입니다. 실제 시공·설계·시험 기준은 최신 법령, 한국전기설비규정(KEC) 원문과 Q-net 공고를 확인하세요. 반도체 현장 관련 내용은 공개된 일반 개념만 다루며, 특정 현장의 도면·보안 자료는 포함하지 않습니다.</p>"
        f'<p class="footer-sister"><strong>자매 블로그</strong> · <a href="{e(TISTORY_URL)}" target="_blank" rel="noopener">루카스의 전기·반도체 노트 (spark-note.tistory.com)</a> — 같은 운영자(루카스의노트)가 전기기능사 공부 기록과 전기·반도체 현장 이야기를 연재합니다.</p>'
        "</div>"
        "<div>"
        "<h4>위키</h4>"
        f'<ul class="footer-links">{cat_links}<li><a href="{rel}index.html#az-index">A to Z 색인</a></li></ul>'
        "</div>"
        "<div>"
        "<h4>학습 도구 · 안내</h4>"
        '<ul class="footer-links">'
        f'<li><a href="{rel}calculator.html">전기 공식 계산기 {CALC_COUNT}종</a></li>'
        f'<li><a href="{rel}quiz.html">기출 스타일 퀴즈</a></li>'
        f'<li><a href="{rel}flashcards.html">암기 카드 · 치트시트</a></li>'
        f'<li><a href="{rel}resources.html">추천 영상 · 유용한 사이트</a></li>'
        f'<li><a href="{rel}about.html">사이트 소개</a></li>'
        f'<li><a href="{rel}privacy.html">개인정보처리방침</a></li>'
        f'<li><a href="{rel}terms.html">이용약관</a></li>'
        f'<li><a href="{rel}contact.html">문의 · 정정 요청</a></li>'
        f'<li><a href="{rel}sitemap.xml">사이트맵</a></li>'
        f'<li><a href="{e(TISTORY_URL)}" target="_blank" rel="noopener">티스토리 블로그 (루카스의 노트)</a></li>'
        f'<li><a href="{e(REPO_URL)}" target="_blank" rel="noopener">GitHub 저장소</a></li>'
        "</ul>"
        "</div>"
        "</div>"
        '<div class="footer-bottom">'
        f'<span>© <span data-current-year>2026</span> {e(SITE_NAME)} ({e(SITE_NAME_EN)}). 학습 정보 제공 목적.</span>'
        "<span>문의: 티스토리 블로그 spark-note.tistory.com</span>"
        "</div>"
        "</div>"
        "</footer>"
    )


def breadcrumb_html(items, depth: int) -> str:
    """items: [(label, href_or_None)] — href는 사이트 루트 기준 상대 경로."""
    rel = "../" * depth
    out = []
    for i, (label, href) in enumerate(items):
        if href:
            out.append(f'<a href="{rel}{href}">{e(label)}</a>')
        else:
            out.append(f'<span aria-current="page">{e(label)}</span>')
    html_items = '<span class="sep" aria-hidden="true">›</span>'.join(out)
    return f'<div class="container"><nav class="breadcrumb" aria-label="빵부스러기">{html_items}</nav></div>'


def breadcrumb_jsonld(items, depth: int):
    rel = "../" * depth
    lst = []
    for i, (label, href) in enumerate(items, 1):
        url = BASE + "/" + (href.lstrip("/") if href else "")
        if href is None:
            url = None
        item = {"@type": "ListItem", "position": i, "name": label}
        if url:
            item["item"] = url
        lst.append(item)
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": lst}


def jsonld_tag(obj) -> str:
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"


def ga_head() -> str:
    """GA4 측정 ID 가 유효한 G-XXXX 형식일 때만 표준 gtag.js 스니펫을 삽입한다."""
    if not GA_ENABLED:
        return ""
    gid = e(GA_MEASUREMENT_ID)
    return (
        "<!-- Google Analytics 4 -->\n"
        f'<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>\n'
        "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
        f"gtag('js',new Date());gtag('config','{gid}');</script>\n"
    )


def adsense_head(path: str) -> str:
    """광고 허용 페이지에서만 AdSense 스크립트를 출력한다."""
    if not ADSENSE_CLIENT or not ads_allowed_for(path):
        return ""
    return (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={e(ADSENSE_CLIENT)}" '
        f'crossorigin="anonymous"></script>'
    )


def render_page(
    *,
    path: str,
    title: str,
    description: str,
    body: str,
    depth: int = 0,
    active: str = "",
    breadcrumbs=None,
    jsonld=None,
    extra_head: str = "",
    extra_scripts: str = "",
    og_type: str = "website",
    noindex: bool = False,
    keywords: str = "",
    full_title_override: str = "",
) -> str:
    rel = "../" * depth
    page_url = BASE + "/" + path if path != "index.html" else BASE + "/"
    full_title = full_title_override or f"{title} | {SITE_NAME}"
    ld = ""
    if jsonld:
        blocks = jsonld if isinstance(jsonld, list) else [jsonld]
        ld = "".join(jsonld_tag(b) for b in blocks)
    bc = breadcrumb_html(breadcrumbs, depth) if breadcrumbs else ""
    robots = "noindex, follow" if noindex else "index, follow"

    # 광고 금지 페이지에는 AdSense 스크립트·슬롯이 새어 나오지 않았는지 빌드 시점에 확인
    ads_ok = ads_allowed_for(path)
    if not ads_ok:
        for token in ("adsbygoogle", "pagead2.googlesyndication.com", "data-ad-client"):
            if token in body:
                raise ValueError(f"광고 금지 페이지({path})에 광고 코드가 포함되어 있습니다: {token}")

    head = (
        "<!DOCTYPE html>\n"
        '<html lang="ko">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{e(full_title)}</title>\n"
        f'<meta name="description" content="{e(description)}">\n'
        + (f'<meta name="keywords" content="{e(keywords)}">\n' if keywords else "")
        + f'<meta name="robots" content="{robots}">\n'
        + (f'<meta name="google-site-verification" content="{e(GOOGLE_VERIFY)}">\n' if GOOGLE_VERIFY else "")
        + (f'<meta name="naver-site-verification" content="{e(NAVER_VERIFY)}">\n' if NAVER_VERIFY else "")
        + f'<link rel="canonical" href="{e(page_url)}">\n'
        + f'<link rel="alternate" type="application/rss+xml" title="{e(SITE_NAME)} RSS 피드" href="{rel}feed.xml">\n'
        f'<meta property="og:type" content="{e(og_type)}">\n'
        f'<meta property="og:site_name" content="{e(SITE_NAME)}">\n'
        f'<meta property="og:title" content="{e(full_title)}">\n'
        f'<meta property="og:description" content="{e(description)}">\n'
        f'<meta property="og:url" content="{e(page_url)}">\n'
        f'<meta property="og:image" content="{e(BASE)}/assets/og-image.png">\n'
        '<meta property="og:locale" content="ko_KR">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{e(full_title)}">\n'
        f'<meta name="twitter:description" content="{e(description)}">\n'
        f'<meta name="twitter:image" content="{e(BASE)}/assets/og-image.png">\n'
        '<meta name="theme-color" content="#1d5bd8">\n'
        f'<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml">\n'
        f'<link rel="stylesheet" href="{rel}assets/style.css{av("style.css")}">\n'
        + THEME_INIT + "\n"
        + ga_head() + adsense_head(path) + ld + extra_head
        + "\n</head>\n"
    )
    body_html = (
        '<body>\n'
        '<a class="skip-link" href="#main">본문 바로가기</a>\n'
        + header_html(rel, active)
        + '\n<main id="main">\n'
        + bc + "\n" + body + "\n</main>\n"
        + footer_html(rel)
        + f'\n<script src="{rel}assets/config.js{av("config.js")}"></script>\n'
        + f'<script src="{rel}assets/app.js{av("app.js")}"></script>\n'
        + f'<script src="{rel}assets/visitor-counter.js{av("visitor-counter.js")}"></script>\n'
        + extra_scripts
        + "\n</body>\n</html>\n"
    )
    return head + body_html


# ---------------------------------------------------------------------------
# 데이터 로드
# ---------------------------------------------------------------------------
def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_articles():
    arts = []
    for f in sorted((DATA / "articles").glob("*.json")):
        arr = load_json(f)
        if not isinstance(arr, list):
            raise ValueError(f"{f} 최상위는 배열이어야 합니다")
        for a in arr:
            a["_source"] = f.name
            arts.append(a)
    # 카테고리 순서 → 파일·로드 순서 유지
    order = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    indexed = list(enumerate(arts))
    indexed.sort(key=lambda t: (order.get(t[1].get("category"), 99), t[0]))
    return [x for _, x in indexed]


# ---------------------------------------------------------------------------
# 검색 인덱스용 기호 사전
# ---------------------------------------------------------------------------
SYMBOL_INDEX = [
    ("MC", "Magnetic Contactor — 전자접촉기", "전자접촉기 전동기 개폐 Magnetic Contactor"),
    ("EOCR", "Electronic Over Current Relay — 전자식 과전류계전기", "전자식 과전류계전기 과부하 보호계전기"),
    ("THR", "Thermal Overload Relay — 열동형 과부하계전기", "열동형 과부하계전기 열동계전기 바이메탈"),
    ("MCCB", "Molded Case Circuit Breaker — 배선용 차단기", "배선용 차단기 NFB 과부하 단락"),
    ("NFB", "No Fuse Breaker — 배선용 차단기의 옛 호칭", "배선용 차단기 MCCB"),
    ("ELB", "Earth Leakage Breaker — 누전차단기", "누전차단기 RCD ELCB 지락"),
    ("ZCT", "Zero-phase CT — 영상변류기", "영상변류기 누전 검출 차이전류"),
    ("PB", "Push Button — 푸시버튼 스위치", "푸시버튼 PB0 PB1 기동 정지"),
    ("SS", "Selector Switch — 셀렉터 스위치", "셀렉터 스위치 수동 자동 전환"),
    ("LS", "Limit Switch — 리밋 스위치", "리밋 스위치 한계 검출"),
    ("FLS", "Floatless Switch — 플로트레스 스위치", "플로트레스 스위치 수위 감지 E1 E2 E3"),
    ("FR", "Flicker Relay — 플리커 릴레이", "플리커 릴레이 반복 점멸 경보"),
    ("RL", "Red Lamp — 적색 표시등", "적색 램프 표시등"),
    ("GL", "Green Lamp — 녹색 표시등", "녹색 램프 표시등"),
    ("YL", "Yellow Lamp — 황색 표시등", "황색 램프 표시등"),
    ("WL", "White Lamp — 백색 표시등", "백색 램프 표시등"),
    ("BZ", "Buzzer — 부저(경보음)", "부저 경보음"),
    ("CT", "Current Transformer — 변류기", "변류기 계기용 변류기 직렬"),
    ("PT", "Potential Transformer — 계기용 변압기", "계기용 변압기 전압변성기 병렬 VT"),
    ("LA", "Lightning Arrester — 피뢰기", "피뢰기 낙뢰 서지"),
    ("SPD", "Surge Protective Device — 서지보호장치", "서지보호장치 서지흡수기 SA"),
    ("VCB", "Vacuum Circuit Breaker — 진공차단기", "진공차단기 고압 차단기"),
    ("ACB", "Air Circuit Breaker — 기중차단기", "기중차단기 저압 차단기"),
    ("GCB", "Gas Circuit Breaker — 가스차단기", "가스차단기"),
    ("GIS", "Gas Insulated Switchgear — 가스절연개폐장치", "가스절연개폐장치 수변전"),
    ("ATS", "Automatic Transfer Switch — 자동전환스위치", "자동전환스위치 예비전원 절체"),
    ("UPS", "Uninterruptible Power Supply — 무정전전원장치", "무정전전원장치 정전 배터리"),
    ("MCC", "Motor Control Center — 전동기 제어반", "전동기 제어반 MCC"),
    ("VFD", "Variable Frequency Drive — 인버터(가변주파수 구동장치)", "인버터 VFD 주파수 제어"),
    ("THD", "Total Harmonic Distortion — 고조파 왜형률", "고조파 왜형률 THD"),
    ("CD관", "콘크리트 매입용 합성수지제 가요전선관", "CD관 전선관 콘크리트 매입"),
    ("PE관", "폴리에틸렌 전선관", "PE관 전선관 지중 매설"),
    ("스틸관", "강제전선관 — 노출·충격 장소", "스틸관 강제전선관 아연도금"),
    ("PVC관", "경질 염화비닐 전선관", "PVC관 합성수지관"),
    ("LOTO", "Lockout Tagout — 잠금·표찰 안전 절차", "LOTO 잠금 표찰 정전작업 안전"),
    ("KEC", "한국전기설비규정", "KEC 한국전기설비규정 접지 전압강하"),
]


def build_search_index(articles, quiz_list, flashcards, resources=None):
    idx = []
    for a in articles:
        cat = CATEGORIES.get(a["category"], {}).get("name", "")
        idx.append({
            "t": a["title"],
            "type": "article",
            "k": " ".join(a.get("keywords", [])) + " " + a.get("navTitle", "") + " " + cat,
            "d": a.get("description", ""),
            "u": f"articles/{a['slug']}.html",
            "cat": cat,
        })
    for q in quiz_list:
        fn = QUIZ_FIELDS.get(q["field"], {}).get("name", q["field"])
        idx.append({
            "t": q["q"][:64],
            "type": "quiz",
            "k": fn + " 퀴즈 기출 " + " ".join(q["choices"]),
            "d": f"{fn} 문제 · 풀이와 해설 보기",
            "u": f"quiz.html?field={q['field']}",
        })
    for s_sym, s_title, s_keys in SYMBOL_INDEX:
        idx.append({
            "t": f"{s_sym} — {s_title}",
            "type": "symbol",
            "k": s_keys + " " + s_sym,
            "d": "전기기호·약어 A to Z 사전",
            "u": "articles/electrical-symbols.html#sec-abbr",
        })
    past_n = sum(1 for q in quiz_list if q.get("pastStyle"))
    tools = [
        ("실전 60문항 CBT 풀 모의고사", "실전 60문항 CBT 모의고사 60분 타이머 합격 36문항 과목별 정답률", "실제 전기기능사 필기 형식: 60문항·60분 타이머, 60점(36/60) 이상 합격 판정, 과목별 정답률 요약 바", "quiz.html#full"),
        (f"기출문제 유형 퀴즈 {past_n}문항 · CBT 모의고사", "기출문제 유형 기출 빈출 CBT 모의고사 타이머 과목별 세트 전기이론 전기기기 전기설비 퀴즈 오답 노트", "기출문제 유형(기출 빈출) 필터, 과목별 세트, 20문항 제한시간 CBT 타이머 모의고사, 실전 60문항 CBT, 오답 노트", "quiz.html#past"),
        (f"전기기능사 전체 퀴즈 {len(quiz_list)}문항", "퀴즈 모의고사 기출 스타일 오답 노트 시험", "랜덤 20문항 모의고사, 타이머 모의고사, 분야별 10문항 연습, 오답 노트 복습", "quiz.html"),
        (f"전기 공식 계산기 {CALC_COUNT}종", "계산기 옴의 법칙 전력 전류 전압강하 합성저항 커패시터 역률 콘덴서 전동기 기동전류 정격전류 조도 등기구 차단기 전선굵기 전선관 점유율 관경 전력량 전기요금 AWG 저항 색띠", "옴의 법칙 · 단상/3상 전력 · 전압강하 · 직렬·병렬 합성 · 역률 콘덴서 · 전동기 전류 · 조도·등기구 수 · 차단기 정격·전선 굵기 · 전선관 점유율 · 전력량·전기요금 · SQ↔AWG · 저항 색띠 판독", "calculator.html"),
        (f"암기 카드 {len(flashcards)}장 · 치트시트", "암기 카드 플래시카드 치트시트 공식 외우기", "클릭으로 뒤집는 암기 카드와 인쇄용 치트시트", "flashcards.html"),
    ]
    for t, k, d, u in tools:
        idx.append({"t": t, "type": "tool", "k": k, "d": d, "u": u})
    res_n = len((resources or {}).get("items", []))
    pages = [
        ("추천 영상 · 유용한 사이트", "추천 영상 유튜브 채널 공식 사이트 Q-net 큐넷 KEC KESCO 국가법령정보센터 건설근로자공제회 고용24 안전보건공단 한국전기기술인협회 안전보건교육포털 국세청 홈택스 전력거래소 전병칠 배러데이 소현쌤 폴리텍전준옥 전기 레시피 권원장 안녕하쌤 몽키의 전기기능사 모아 전기TV 배울학 한솔아카데미 주안공구 공구왕황부장 공구히어로TV 공구브라더스 TOOL PLAYER 툴킹 공구남자 다사와공구 배운장 하다보면 현장탐구소 직업위키 현싸장 전기쟁이 태국부인 셔터맨 건설TV 청년일꾼 일꾼킴 강남백수형 이디라TV 김세용 발송배전 전기혁명 하은전기공사 나는 전공이다 전기안전관리자 폴라베어 전실장", f"전기기능사·전기 현장·공구·반도체 현장·공식 사이트 {res_n}곳 큐레이션", "resources.html"),
        ("사이트 소개", "소개 운영 원칙 참고 기준 스파크 위키", "스파크 위키의 목적과 운영 원칙, 콘텐츠 기준", "about.html"),
        ("개인정보처리방침", "개인정보 쿠키 애드센스 광고 로그", "쿠키·Google AdSense 등 제3자 광고 안내", "privacy.html"),
        ("이용약관", "이용약관 저작권 면책 학습 참고", "학습 참고용 고지와 저작권", "terms.html"),
        ("문의 · 정정 요청", "문의 정정 연락처 티스토리", "콘텐츠 정정 요청과 문의 안내", "contact.html"),
    ]
    for t, k, d, u in pages:
        idx.append({"t": t, "type": "page", "k": k, "d": d, "u": u})
    if resources:
        cat_names = {c["id"]: c["name"] for c in resources.get("categories", [])}
        for it in resources.get("items", []):
            kind_label = "유튜브 채널" if it.get("kind") == "youtube" else "공식 사이트"
            idx.append({
                "t": it["name"],
                "type": "resource",
                "k": " ".join(it.get("tags", [])) + " " + cat_names.get(it.get("category"), "") + " " + kind_label + " 추천 자료",
                "d": it.get("forWhom", "") + " · " + it.get("displayUrl", ""),
                "u": f"resources.html#res-{it['id']}",
            })
    return idx


# ---------------------------------------------------------------------------
# 홈페이지
# ---------------------------------------------------------------------------
TODAY_FORMULAS = [
    ("옴의 법칙", "V = I × R", "전압[V] = 전류[A] × 저항[Ω]", "ohm-law"),
    ("전력", "P = VI = I²R = V²/R", "전력[W], 전압·전류·저항 중 둘을 알면 나머지가 나온다", "ohm-law"),
    ("전력량", "W = P × t", "1 kWh = 3.6 × 10⁶ J", "ohm-law"),
    ("유도 리액턴스", "XL = 2πfL", "주파수에 비례, 단위 [Ω]", "ac-circuit"),
    ("용량 리액턴스", "XC = 1 ÷ (2πfC)", "주파수에 반비례, 단위 [Ω]", "ac-circuit"),
    ("RLC 임피던스", "Z = √(R² + (XL − XC)²)", "cosθ = R/Z = 역률", "ac-circuit"),
    ("3상 전력", "P = √3 × V × I × cosθ", "V: 선간전압, I: 선전류", "ac-circuit"),
    ("변압기 유도기전력", "E = 4.44 × f × N × Φm", "Φm: 자속의 최댓값 [Wb]", "transformer"),
    ("변압기 최대효율", "철손 = 동손", "최대효율 부하율 m = √(Pi/Pc)", "transformer"),
    ("전동기 동기속도", "Ns = 120 × f ÷ P", "슬립 s = (Ns − N) ÷ Ns", "induction-motor"),
    ("전압강하", "e = k × I × R × cosθ", "단상 2선식 k=2, 3상 3선식 k=√3 · R=ρL/A", "voltage-drop-calc"),
    ("인버터 주파수 제어", "Ns = 120 × f ÷ P", "V/f 일정 제어: 380V/60Hz → 6.33V/Hz", "inverter-vfd-basics"),
]

KEY_SYMBOLS = [
    ("V", "전압 [V]", "I × R"),
    ("I", "전류 [A]", "V ÷ R"),
    ("R", "저항 [Ω]", "V ÷ I"),
    ("P", "전력 [W]", "V × I"),
    ("Z", "임피던스 [Ω]", "√(R² + X²)"),
    ("Φ", "자속 [Wb]", "B × A"),
    ("f", "주파수 [Hz]", "1/T"),
    ("cosθ", "역률", "R ÷ Z"),
]

CHOSUNG_19 = ["ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]
CHOSUNG_NORM = {"ㄲ": "ㄱ", "ㄸ": "ㄷ", "ㅃ": "ㅂ", "ㅆ": "ㅅ", "ㅉ": "ㅈ"}
CHOSUNG = ["ㄱ", "ㄴ", "ㄷ", "ㄹ", "ㅁ", "ㅂ", "ㅅ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]
GROUP_ORDER = CHOSUNG + ["0-9"] + [chr(c) for c in range(ord("A"), ord("Z") + 1)] + ["#"]


def initial_group(title: str) -> str:
    ch = (title or " ").strip()[0]
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        jamo = CHOSUNG_19[(code - 0xAC00) // 588]
        return CHOSUNG_NORM.get(jamo, jamo)
    if ch.isdigit():
        return "0-9"
    if ch.isascii() and ch.isalpha():
        return ch.upper()
    return "#"


def build_az_index(articles) -> str:
    groups = {}
    for a in articles:
        # 색인 칩에 보이는 제목(navTitle)의 첫 글자로 묶는다
        key = initial_group(a.get("navTitle") or a["title"])
        groups.setdefault(key, []).append(a)
    ordered = sorted(groups.keys(), key=lambda k: GROUP_ORDER.index(k) if k in GROUP_ORDER else 999)
    parts = ['<div class="az-index">']
    for key in ordered:
        items = "".join(
            f'<a href="articles/{e(a["slug"])}.html">{e(a.get("navTitle") or a["title"])}<small>{e(CATEGORIES[a["category"]]["name"])}</small></a>'
            for a in sorted(groups[key], key=lambda x: x["title"])
        )
        parts.append(f'<div class="az-group"><span class="az-letter">{e(key)}</span><div class="az-items">{items}</div></div>')
    parts.append("</div>")
    return "".join(parts)


def build_index(articles, quiz_list, flashcards, resources=None) -> str:
    total_chars = sum(text_len(article_plain_text(a)) for a in articles)
    res_items = (resources or {}).get("items", [])
    stats = (
        '<div class="stats-strip">'
        f'<div class="stat"><b>{len(articles)}</b><span>위키 문서 (4개 카테고리)</span></div>'
        f'<div class="stat"><b>{len(quiz_list)}</b><span>기출 스타일 퀴즈 문항</span></div>'
        f'<div class="stat"><b>{len(flashcards)}</b><span>암기 카드</span></div>'
        f'<div class="stat"><b>{CALC_COUNT}</b><span>전기 공식 계산기</span></div>'
        "</div>"
    )

    chip_queries = ["옴의 법칙", "3상 전력", "슬립", "KEC 접지", "누전차단기", "저항 색띠", "PLC", "LOTO"]

    # 카테고리 카드
    cat_cards = []
    for ck in CATEGORY_ORDER:
        c = CATEGORIES[ck]
        cat_arts = [a for a in articles if a["category"] == ck]
        lis = "".join(
            f'<li><a href="articles/{e(a["slug"])}.html">{e(a.get("navTitle") or a["title"])}</a></li>' for a in cat_arts
        )
        cat_cards.append(
            '<div class="card cat-card">'
            f'<span class="card-icon" aria-hidden="true">{c["icon"]}</span>'
            f'<h3>{e(c["name"])}</h3>'
            f'<p>{e(c["desc"])}</p>'
            f"<ul>{lis}</ul>"
            f'<a class="card-link" href="category/{ck}.html">{e(c["name"])} 전체 보기 ({len(cat_arts)}편) →</a>'
            "</div>"
        )
    cat_section = (
        '<section class="section" id="categories"><div class="container">'
        '<div class="section-head"><h2>카테고리별 위키</h2><p>전기이론 · 전기기기·설비기준 · 실기 · 현장·반도체</p></div>'
        f'<div class="grid grid-2">{"".join(cat_cards)}</div>'
        "</div></section>"
    )

    # 도구 카드
    past_n = sum(1 for q in quiz_list if q.get("pastStyle"))
    tools = [
        ("🏁", "실전 60문항 CBT 풀 모의고사", "실제 전기기능사 필기 형식: 전기이론·전기기기·전기설비·실기 각 15문항, 60문항을 60분 타이머로 풀고 60점(36문항) 이상이면 합격! 결과 화면에 과목별 정답률 요약 바를 표시합니다.", "quiz.html#full", "실전 60문항 CBT 시작 →", "card-feature"),
        ("📚", f"기출문제 유형 퀴즈 {past_n}문항", "CBT 기출 빈출·과목별 세트(전기이론·전기기기·전기설비)와 20문항 제한시간 CBT 모의고사. 문제마다 기출 빈출·출제 포인트 배지와 오답 해설. 출제 기준·빈출 유형을 반영한 자체 제작 연습 문항.", "quiz.html#past", "기출문제 유형 퀴즈 바로 풀기 →", ""),
        ("📝", f"전체 퀴즈 {len(quiz_list)}문항 · CBT 타이머", "타이머 모의고사(제한시간 카운트다운·자동 채점), 랜덤 20문항 모의고사, 분야별 10문항 연습, 오답 노트 복습. 점수·정답률·약점 분야 분석과 관련 위키 문서 추천까지.", "quiz.html", "전체 퀴즈 시작 →", ""),
        ("🧮", f"전기 공식 계산기 {CALC_COUNT}종", "옴의 법칙, 단상/3상 전력·전류, 전압강하, 직렬·병렬 합성, 역률 개선 콘덴서, 전동기 정격·기동전류, 조도·등기구 수, 차단기 정격·전선 굵기, 전선관 점유율·추천 관경, 전력량·예상 전기요금, 전선 규격 SQ↔AWG·도체 저항, 저항 색띠 4·5밴드 판독까지 12종. 각 계산기 아래에 공식 설명과 예제 수록.", "calculator.html", "계산기 열기 →", ""),
        ("🃏", f"암기 카드 {len(flashcards)}장 · 치트시트", "클릭·탭으로 뒤집는 암기 카드(기호·단위, 공식, 전선·차단기, PLC·반도체, 전압강하·단락, 인버터·UPS, ESD·SPD, 배관·판넬, 시험·법규, 키르히호프·RLC·콘덴서, 직류기·동기기, 태양광·EV, 핀배열·열화상·커리어 등 34분야). 분야 필터, 외움 체크, 인쇄용 치트시트.", "flashcards.html", "암기 카드 보기 →", ""),
        ("📺", f"추천 영상 · 유용한 사이트 {len(res_items)}곳", f"전기기능사 이론·실기 무료 강의부터 전기공사·수변전·시설관리 실무, 공구·측정 장비 리뷰, 반도체 현장 일기·취업 정보, Q-net·KEC·KESCO·한국전기기술인협회 같은 공식 사이트까지 — 직접 확인한 유튜브 채널 {sum(1 for it in res_items if it.get('kind') == 'youtube')}곳과 공식 사이트 {sum(1 for it in res_items if it.get('kind') == 'site')}곳, 총 {len(res_items)}곳을 카테고리 칩과 검색으로 골라 보는 큐레이션 페이지입니다.", "resources.html", "추천 영상·사이트 보기 →", ""),
    ]
    tool_cards = "".join(
        f'<div class="card{(" " + extra) if extra else ""}">'
        f'<span class="card-icon" aria-hidden="true">{ic}</span>'
        f"<h3>{e(t)}</h3><p>{e(d)}</p>"
        f'<a class="card-link" href="{href}">{e(cta)}</a>'
        "</div>"
        for ic, t, d, href, cta, extra in tools
    )
    tool_section = (
        '<section class="section" id="tools"><div class="container">'
        '<div class="section-head"><h2>학습 도구</h2><p>기출문제 유형 퀴즈 · CBT 타이머 모의고사 · 계산 · 암기 카드로 체류 시간과 복습 효율을 높입니다</p></div>'
        f'<div class="grid grid-4">{tool_cards}</div>'
        "</div></section>"
    )

    # 오늘의 공식 + 핵심 기호
    idx = TODAY.toordinal() % len(TODAY_FORMULAS)
    f_name, f_eq, f_note, f_slug = TODAY_FORMULAS[idx]
    sym_rows = "".join(f"<tr><td><code>{e(s)}</code></td><td>{e(n)}</td><td>{e(r)}</td></tr>" for s, n, r in KEY_SYMBOLS)
    today_section = (
        '<section class="section"><div class="container">'
        '<div class="section-head"><h2>오늘의 공식 · 핵심 기호</h2><p>매일 바뀌는 공식 한 줄과 필수 기호 8선</p></div>'
        '<div class="today-card">'
        '<div class="card formula-mini">'
        '<span class="card-icon" aria-hidden="true">📌</span>'
        '<div class="f-name">오늘의 공식 · ' + e(f_name) + "</div>"
        f'<div class="f-eq">{e(f_eq)}</div>'
        f'<div class="f-note">{e(f_note)}</div>'
        f'<p style="margin-top:12px"><a class="card-link" href="articles/{e(f_slug)}.html">관련 문서로 이동 →</a></p>'
        "</div>"
        '<div class="card">'
        '<h3>핵심 기호 8선</h3>'
        '<div class="table-wrap"><table style="min-width:0"><thead><tr><th>기호</th><th>명칭 · 단위</th><th>관계식</th></tr></thead>'
        f"<tbody>{sym_rows}</tbody></table></div>"
        '<p style="margin-top:10px"><a class="card-link" href="articles/electrical-symbols.html">전기기호·약어 A to Z 사전 →</a></p>'
        "</div>"
        "</div></div></section>"
    )

    # A to Z 색인
    az_section = (
        '<section class="section" id="az-index"><div class="container">'
        '<div class="section-head"><h2>A to Z 색인</h2><p>위키 문서 전체를 첫 글자(초성)별로 찾아보기</p></div>'
        '<div class="card">' + build_az_index(articles) + "</div>"
        "</div></section>"
    )

    # 카테고리별 바로가기 (텍스트 링크 목록, SEO)
    all_list = "".join(
        f'<li><a href="articles/{e(a["slug"])}.html">{e(a["title"])}</a> — {e(a.get("description", ""))}</li>' for a in articles
    )
    seo_section = (
        '<section class="section"><div class="container">'
        '<div class="section-head"><h2>전체 위키 문서 한눈에 보기</h2>'
        f'<p>총 {len(articles)}편 · 약 {total_chars:,}자</p></div>'
        f'<div class="card"><ul>{all_list}</ul></div>'
        "</div></section>"
    )

    sister_section = (
        '<section class="section" id="sister-blog"><div class="container">'
        '<div class="card sister-card">'
        "<div>"
        "<h2>📝 자매 블로그 — 루카스의 전기·반도체 노트</h2>"
        "<p>스파크 위키를 운영하는 같은 운영자(루카스의노트)의 티스토리 블로그 <strong>spark-note.tistory.com</strong>에서 전기기능사 공부 기록, 전기·반도체 현장 이야기, 자격증 취득 과정을 연재합니다. 위키에서 기본기를 다지고, 블로그에서 공부 기록과 현장 감각을 함께 챙겨 보세요.</p>"
        "</div>"
        f'<a class="btn btn-primary" href="{e(TISTORY_URL)}" target="_blank" rel="noopener">티스토리 블로그 방문 →</a>'
        "</div>"
        "</div></section>"
    )

    body = (
        '<section class="hero"><div class="container">'
        '<span class="hero-eyebrow">⚡ 전기기능사 · 반도체 현장 전기공 A to Z</span>'
        f'<h1><span class="grad">{e(SITE_NAME)}</span> <span style="font-weight:600;font-size:.55em;color:var(--muted)">{e(SITE_NAME_EN)}</span></h1>'
        f'<p class="lead">{e(CFG["description"])}</p>'
        '<div class="past-cta" id="past-quiz-cta">'
        '<div class="past-cta-copy">'
        '<span class="past-badge">CBT 기출 유형 · 빈출 집중</span>'
        f'<strong>📚 기출문제 유형 퀴즈 <span class="past-cta-count">{sum(1 for q in quiz_list if q.get("pastStyle"))}문항</span></strong>'
        '<p>전기이론·전기기기·전기설비 과목별 세트와 20문항 제한시간 CBT 모의고사로 실전 감각을 잡으세요. 문제마다 기출 빈출·출제 포인트 배지가 붙습니다.</p>'
        '<small class="past-disclaimer">전기기능사 출제 기준·빈출 유형을 반영해 자체 제작한 연습 문항입니다. 실제 한국산업인력공단 기출문제를 복제한 것이 아닙니다.</small>'
        '</div>'
        '<div class="past-cta-actions">'
        '<a class="btn btn-primary btn-lg" href="quiz.html#past">📚 기출문제 퀴즈 바로 풀기 →</a>'
        '<a class="btn btn-lg" href="quiz.html#cbt">⏱ CBT 기출 유형 모의고사</a>'
        '</div>'
        '</div>'
        '<div class="past-cta full-cbt-cta" id="full-cbt-cta" style="margin-top:14px">'
        '<div class="past-cta-copy">'
        '<span class="past-badge">실전 60문항 · 60분 · 36문항 합격</span>'
        '<strong>🏁 실전 60문항 CBT 모의고사</strong>'
        '<p>실제 전기기능사 필기 형식 그대로 — 전기이론·전기기기·전기설비·실기 각 15문항, 60문항을 60분 타이머로 풀고 <strong>60점(36/60) 이상이면 합격! 🎉</strong> 결과 화면에 과목별 정답률 요약 바가 표시됩니다.</p>'
        '<small class="past-disclaimer">전기기능사 출제 기준·빈출 유형을 반영해 자체 제작한 연습 문항입니다. 실제 한국산업인력공단 기출문제를 복제한 것이 아닙니다.</small>'
        '</div>'
        '<div class="past-cta-actions">'
        '<a class="btn btn-primary btn-lg" href="quiz.html#full">🏁 실전 60문항 CBT 모의고사 시작 →</a>'
        '<a class="btn btn-lg" href="quiz.html#full">60문항 풀 모의고사 안내</a>'
        '</div>'
        '</div>'
        '<div class="search-wrap">'
        '<div class="search-box" role="search">'
        '<span class="icon" aria-hidden="true">🔍</span>'
        '<label class="skip-link" for="site-search">사이트 검색</label>'
        '<input id="site-search" type="search" placeholder="옴의 법칙, 슬립, KEC 접지, 누전차단기, MC…" autocomplete="off" aria-controls="search-results">'
        '<button type="button" class="search-clear" id="search-clear" aria-label="검색어 지우기">✕</button>'
        "</div>"
        '<div id="search-results" class="search-results" aria-label="검색 결과" hidden></div>'
        "</div>"
        '<p class="search-hint">위키 문서 · 퀴즈 · 기호 · 도구를 한 번에 검색합니다. (문서 안에서 Ctrl+F를 누르면 본문 검색도 가능)</p>'
        '<div class="search-chips">'
        + "".join(f'<button type="button" data-search-chip="{e(q)}">{e(q)}</button>' for q in chip_queries)
        + "</div>"
        + stats
        + "</div></section>"
        + ad_slot("top", "index.html")
        + cat_section
        + tool_section
        + today_section
        + az_section
        + seo_section
        + sister_section
        + ad_slot("bottom", "index.html")
    )

    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "alternateName": "Spark Wiki",
        "url": BASE + "/",
        "description": CFG["description"],
        "inLanguage": "ko",
        "potentialAction": {
            "@type": "SearchAction",
            "target": {"@type": "EntryPoint", "urlTemplate": BASE + "/?q={search_term_string}"},
            "query-input": "required name=search_term_string",
        },
    }

    return render_page(
        path="index.html",
        title="홈",
        full_title_override=f"{SITE_NAME} — {TAGLINE}",
        description=CFG["description"],
        keywords="전기기능사, 전기기능사 필기, 전기기능사 실기, 스파크 위키, 옴의 법칙, 교류 회로, KEC 접지, 누전차단기, 시퀀스 회로, 반도체 현장 전기공, LOTO",
        body=body,
        depth=0,
        active="home",
        jsonld=jsonld,
        extra_scripts='<script src="assets/search-index.js' + av('search-index.js') + '"></script>\n<script src="assets/search.js' + av('search.js') + '"></script>\n',
    )


# ---------------------------------------------------------------------------
# 카테고리 페이지
# ---------------------------------------------------------------------------
def build_category_page(ck: str, cat_arts, all_articles) -> str:
    c = CATEGORIES[ck]
    cards = []
    for a in cat_arts:
        mins = reading_time(a)
        chars = text_len(article_plain_text(a))
        cards.append(
            f'<a class="card" href="../articles/{e(a["slug"])}.html" style="display:block;color:inherit;text-decoration:none">'
            f'<h3>{e(a["title"])}</h3><p>{e(a.get("description", ""))}</p>'
            f'<div class="badge-row"><span class="badge">약 {mins}분</span><span class="badge">{chars:,}자</span>'
            + "".join(f'<span class="badge">#{e(k)}</span>' for k in a.get("keywords", [])[:3])
            + "</div></a>"
        )
    quiz_links = "".join(
        f'<a class="chip" href="../quiz.html?field={qf}">{e(QUIZ_FIELDS[qf]["icon"] + " " + QUIZ_FIELDS[qf]["name"])} 10문항 연습 →</a>'
        for qf in c["quizFields"]
        if qf in QUIZ_FIELDS
    )
    others = "".join(
        f'<a class="chip" href="../category/{ok}.html">{e(CATEGORIES[ok]["icon"] + " " + CATEGORIES[ok]["name"])}</a>'
        for ok in CATEGORY_ORDER if ok != ck
    )
    body = (
        '<div class="container">'
        '<div class="page-head">'
        f'<span class="hero-eyebrow">{c["icon"]} {e(c["label"])}</span>'
        f'<h1>{e(c["name"])}</h1>'
        f'<p class="lead">{e(c["desc"])}</p>'
        "</div>"
        + ad_slot("top", f"category/{ck}.html")
        + f'<div class="grid grid-2" style="margin-top:18px">{"".join(cards)}</div>'
        + '<div class="card" style="margin-top:24px">'
        '<h3>이 분야 학습 도구</h3>'
        f'<div class="chip-list" style="margin-bottom:12px">{quiz_links}'
        '<a class="chip" href="../flashcards.html">🃏 암기 카드</a>'
        '<a class="chip" href="../calculator.html">🧮 공식 계산기</a></div>'
        '<h3 style="margin-top:16px">다른 카테고리</h3>'
        f'<div class="chip-list">{others}</div>'
        "</div>"
        + ad_slot("bottom", f"category/{ck}.html")
        + "</div>"
    )
    crumbs = [("홈", "index.html"), (c["name"], None)]
    jsonld = [
        breadcrumb_jsonld(crumbs, 1),
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": f"{c['name']} — {SITE_NAME}",
            "description": c["desc"],
            "url": f"{BASE}/category/{ck}.html",
            "inLanguage": "ko",
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": BASE + "/"},
            "hasPart": [
                {"@type": "Article", "headline": a["title"], "url": f"{BASE}/articles/{a['slug']}.html"}
                for a in cat_arts
            ],
        },
    ]
    return render_page(
        path=f"category/{ck}.html",
        title=f"{c['name']} — 위키 문서 모음",
        description=f"{c['desc']} ({len(cat_arts)}편)",
        body=body,
        depth=1,
        active=f"cat:{ck}",
        breadcrumbs=crumbs,
        jsonld=jsonld,
        og_type="website",
        keywords=", ".join(cat_arts[0].get("keywords", [])[:6]) if cat_arts else "",
    )


# ---------------------------------------------------------------------------
# 위키 문서 페이지
# ---------------------------------------------------------------------------
def share_bar_html(label: str = "") -> str:
    """위키 문서 상·하단 링크 복사·공유 버튼 (동작은 app.js의 initShare)."""
    lab = f'<span class="share-label">{e(label)}</span>' if label else ""
    return (
        '<div class="share-bar" data-share-bar>'
        + lab
        + '<div class="share-actions">'
        '<button type="button" class="btn btn-sm share-btn" data-share="copy" aria-label="이 문서 링크 복사">🔗 링크 복사</button>'
        '<button type="button" class="btn btn-sm share-btn" data-share="native" aria-label="이 문서 공유하기">📤 공유하기</button>'
        "</div></div>"
    )


def build_article_page(a, prev_a, next_a, cat_arts, all_by_slug, fc_count: int = 0) -> str:
    c = CATEGORIES[a["category"]]
    slug = a["slug"]
    mins = reading_time(a)
    chars = text_len(article_plain_text(a))

    # TOC
    toc_items = "".join(
        f'<li><a href="#sec-{e(s["id"])}">{e(s["h"])}</a></li>' for s in a["sections"]
    )
    toc_items += '<li><a href="#faq">자주 묻는 질문 (FAQ)</a></li>'

    # 수식 박스
    formula_html = ""
    fb = a.get("formulaBox")
    if fb and fb.get("items"):
        lis = "".join(
            f'<li><span class="f-name">{e(it.get("name", ""))}</span>'
            f'<span class="f-eq">{e(it.get("eq", ""))}</span>'
            + (f'<span class="f-note">{e(it.get("note", ""))}</span>' if it.get("note") else "")
            + "</li>"
            for it in fb["items"]
        )
        formula_html = (
            f'<div class="formula-box"><div class="fb-title">{e(fb.get("title", "핵심 공식"))}</div>'
            f"<ul>{lis}</ul></div>"
        )

    # 본문 섹션
    sec_html = []
    insert_ad_after = 2  # 3번째 섹션 뒤에 본문 중간 광고
    for i, s in enumerate(a["sections"], 1):
        sec_html.append(
            f'<section class="article-sec" id="sec-{e(s["id"])}">'
            f'<h2><span class="num">{i}.</span>{e(s["h"])}<a class="anchor" href="#sec-{e(s["id"])}" aria-label="이 절 링크">#</a></h2>'
            f'{s["html"]}</section>'
        )
        if i == insert_ad_after and len(a["sections"]) > 3:
            sec_html.append(ad_slot("inArticle", f"articles/{slug}.html"))

    # FAQ
    faq_html = '<section class="faq" id="faq"><h2>자주 묻는 질문 (FAQ)</h2>'
    for f in a.get("faqs", []):
        faq_html += (
            f'<details><summary>{e(f["q"])}</summary><div class="faq-a"><p>{e(f["a"])}</p></div></details>'
        )
    faq_html += "</section>"

    # 관련 문서
    rel_links = []
    for rs in a.get("related", []):
        ra = all_by_slug.get(rs)
        if ra:
            rel_links.append(
                f'<a class="chip" href="{e(rs)}.html">📄 {e(ra.get("navTitle") or ra["title"])}</a>'
            )
    related_html = (
        '<section class="related"><h2>관련 문서</h2>'
        f'<div class="chip-list">{"".join(rel_links)}</div></section>'
    )

    # 이전/다음
    sibs = [x for x in cat_arts]
    pos = next((i for i, x in enumerate(sibs) if x["slug"] == slug), 0)
    pn = []
    if pos > 0:
        pa = sibs[pos - 1]
        pn.append(
            f'<a class="pn prev" href="{e(pa["slug"])}.html"><span>← 이전 문서</span><strong>{e(pa.get("navTitle") or pa["title"])}</strong></a>'
        )
    else:
        pn.append(
            f'<a class="pn prev" href="../category/{a["category"]}.html"><span>← 카테고리</span><strong>{e(c["name"])} 전체 보기</strong></a>'
        )
    if pos < len(sibs) - 1:
        na = sibs[pos + 1]
        pn.append(
            f'<a class="pn next" href="{e(na["slug"])}.html"><span>다음 문서 →</span><strong>{e(na.get("navTitle") or na["title"])}</strong></a>'
        )
    else:
        pn.append(
            f'<a class="pn next" href="../category/{a["category"]}.html"><span>다음 →</span><strong>{e(c["name"])} 전체 보기</strong></a>'
        )
    prev_next_html = f'<nav class="prev-next" aria-label="이전·다음 문서">{"".join(pn)}</nav>'

    # 사이드바
    side_related = "".join(
        f'<li><a href="{e(rs)}.html">{e(all_by_slug[rs]["title"])}</a></li>' for rs in a.get("related", []) if rs in all_by_slug
    )
    side_cat = "".join(
        f'<li><a href="{e(x["slug"])}.html">{e(x.get("navTitle") or x["title"])}</a></li>'
        for x in cat_arts if x["slug"] != slug
    )
    side_quiz = "".join(
        f'<li><a href="../quiz.html?field={qf}">{e(QUIZ_FIELDS[qf]["icon"] + " " + QUIZ_FIELDS[qf]["name"])} 10문항 연습 →</a></li>'
        for qf in c["quizFields"] if qf in QUIZ_FIELDS
    )
    sidebar = (
        '<aside class="sidebar" aria-label="관련 정보">'
        + ('<div class="side-card"><h3>관련 문서</h3><ul>' + side_related + "</ul></div>" if side_related else "")
        + '<div class="side-card"><h3>이 분야 학습 도구</h3><ul>'
        + side_quiz
        + f'<li><a href="../flashcards.html">🃏 암기 카드 {fc_count}장</a></li>'
        + f'<li><a href="../calculator.html">🧮 전기 공식 계산기 {CALC_COUNT}종</a></li>'
        + "</ul></div>"
        + f'<div class="side-card"><h3>{e(c["name"])} 다른 문서</h3><ul>{side_cat}</ul></div>'
        + '<div class="side-card">' + ad_slot("sidebar", f"articles/{slug}.html") + "</div>"
        + "</aside>"
    )

    body = (
        '<div class="container">'
        '<div class="article-layout">'
        '<article class="article">'
        '<header class="article-head">'
        '<div class="badge-row">'
        f'<a class="badge cat-badge" href="../category/{a["category"]}.html">{c["icon"]} {e(c["name"])}</a>'
        f'<span class="badge">⏱ 약 {mins}분 읽기</span>'
        f'<span class="badge">📝 {chars:,}자</span>'
        f'<span class="badge">최근 수정 {e(a.get("updated", TODAY_STR))}</span>'
        "</div>"
        f'<h1>{e(a["title"])}</h1>'
        f'<p class="lead">{e(a.get("intro", ""))}</p>'
        "</header>"
        + share_bar_html("이 문서를 공유해 보세요")
        + ad_slot("top", f"articles/{slug}.html")
        + f'<details class="toc" open><summary>목차</summary><ol>{toc_items}</ol></details>'
        + formula_html
        + f'<div class="article-body">{"".join(sec_html)}</div>'
        + faq_html
        + share_bar_html("이 글이 도움이 되셨나요? 링크를 복사해 공유해 보세요.")
        + related_html
        + prev_next_html
        + ad_slot("bottom", f"articles/{slug}.html")
        + "</article>"
        + sidebar
        + "</div></div>"
    )

    crumbs = [("홈", "index.html"), (c["name"], f"category/{a['category']}.html"), (a.get("navTitle") or a["title"], None)]
    canonical = f"{BASE}/articles/{slug}.html"
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": a["title"],
        "description": a.get("description", ""),
        "inLanguage": "ko",
        "datePublished": TODAY_STR,
        "dateModified": a.get("updated", TODAY_STR),
        "author": {"@type": "Organization", "name": SITE_NAME, "url": BASE + "/"},
        "publisher": {
            "@type": "Organization",
            "name": SITE_NAME,
            "logo": {"@type": "ImageObject", "url": BASE + "/assets/og-image.png"},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "articleSection": c["name"],
        "keywords": ", ".join(a.get("keywords", [])),
        "image": BASE + "/assets/og-image.png",
        "wordCount": chars,
        "timeRequired": f"PT{mins}M",
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f["q"],
                "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
            }
            for f in a.get("faqs", [])
        ],
    }
    jsonld = [article_ld, breadcrumb_jsonld(crumbs, 1), faq_ld]

    return render_page(
        path=f"articles/{slug}.html",
        title=a["title"],
        description=a.get("description", ""),
        keywords=", ".join(a.get("keywords", [])),
        body=body,
        depth=1,
        active=f"cat:{a['category']}",
        breadcrumbs=crumbs,
        jsonld=jsonld,
        og_type="article",
    )


# ---------------------------------------------------------------------------
# 도구 페이지 (계산기 · 퀴즈 · 암기카드) + 정책 페이지
# ---------------------------------------------------------------------------
def read_page_template(name: str) -> str:
    p = PAGES / name
    if not p.exists():
        raise FileNotFoundError(f"페이지 템플릿이 없습니다: {p}")
    return p.read_text(encoding="utf-8")


def build_calculator_page() -> str:
    body = read_page_template("calculator.html").replace("%%AD_TOP%%", ad_slot("top", "calculator.html")).replace("%%AD_BOTTOM%%", ad_slot("bottom", "calculator.html"))
    crumbs = [("홈", "index.html"), (f"전기 공식 계산기 {CALC_COUNT}종", None)]
    desc = "옴의 법칙, 단상/3상 전력·전류, 전압강하, 직렬·병렬 합성(저항·커패시터), 역률 개선 콘덴서, 전동기 정격·기동전류, 조도·등기구 수, 차단기 정격·전선 굵기 참고, 전선관 점유율·추천 관경, 전력량·예상 전기요금, 전선 규격 SQ↔AWG·도체 저항 환산, 저항 색띠 4·5밴드 판독까지 전기기능사 필기·실기·현장 공식 12종을 즉시 계산하는 무료 계산기."
    jsonld = [
        breadcrumb_jsonld(crumbs, 0),
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": f"스파크 위키 전기 공식 계산기 {CALC_COUNT}종",
            "url": BASE + "/calculator.html",
            "description": desc,
            "applicationCategory": "EducationalApplication",
            "operatingSystem": "Any (Web)",
            "inLanguage": "ko",
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": BASE + "/"},
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
        },
    ]
    return render_page(
        path="calculator.html",
        title="전기 공식 계산기 12종 — 옴의 법칙 · 전압강하 · 전동기 · 차단기·전선 굵기 · 전력량·전기요금 · SQ↔AWG · 저항 색띠",
        description=desc,
        keywords="전기 계산기, 옴의 법칙 계산기, 3상 전류 계산, 전압강하 계산기, 합성저항 계산기, 역률 콘덴서 용량, 전동기 정격전류 계산, 기동전류 계산, 조도 계산기, 등기구 수, 차단기 정격 계산, 전선 굵기, 전선관 점유율, 관경 계산, 전력량 계산기, 전기요금 계산기, AWG 환산, SQ AWG 변환, 저항 색띠 판독기, 4밴드 5밴드 저항, 전기기능사 계산",
        body=body,
        depth=0,
        active="calculator",
        breadcrumbs=crumbs,
        jsonld=jsonld,
        extra_scripts='<script src="assets/calculator.js' + av('calculator.js') + '"></script>\n',
    )


def build_quiz_page(quizzes, articles_by_slug) -> str:
    quiz_list = quizzes["questions"]
    fields_data = {k: {"name": QUIZ_FIELDS[k]["name"], "icon": QUIZ_FIELDS[k]["icon"]} for k in QUIZ_FIELD_ORDER}
    arts_data = {
        a["slug"]: {"title": a.get("navTitle") or a["title"]} for a in articles_by_slug.values()
    }
    data = {"fields": fields_data, "articles": arts_data, "questions": quiz_list}
    data_js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    past = [q for q in quiz_list if q.get("pastStyle")]
    past_theory = sum(1 for q in past if q["field"] == "theory")
    past_machine = sum(1 for q in past if q["field"] == "machine")
    past_code = sum(1 for q in past if q["field"] in ("code", "practical"))
    body = read_page_template("quiz.html")
    # 퀴즈는 조작 화면(publisher-content 없음) — 광고 슬롯·스크립트를 넣지 않는다(ad_slot 이 빈 문자열 반환).
    body = body.replace("%%AD_TOP%%", ad_slot("top", "quiz.html")).replace("%%AD_BOTTOM%%", ad_slot("bottom", "quiz.html"))
    body = body.replace("%%QUIZ_DATA%%", data_js)
    body = body.replace("%%QUIZ_TOTAL%%", str(len(quiz_list)))
    body = body.replace("%%PAST_TOTAL%%", str(len(past)))
    body = body.replace("%%PAST_THEORY%%", str(past_theory))
    body = body.replace("%%PAST_MACHINE%%", str(past_machine))
    body = body.replace("%%PAST_CODE%%", str(past_code))
    body = body.replace("%%NONPAST_TOTAL%%", str(len(quiz_list) - len(past)))
    crumbs = [("홈", "index.html"), ("전기기능사 기출문제 유형 퀴즈 · CBT 모의고사", None)]
    desc = f"전기기능사 출제 기준·빈출 유형을 반영한 자체 제작 4지선다 {len(quiz_list)}문항(기출문제 유형 {len(past)}문항). 실제 시험 형식의 실전 60문항 CBT 풀 모의고사(60분 타이머·60점(36/60) 이상 합격·과목별 정답률 요약), 과목별 기출 세트, 20문항 제한시간 CBT 타이머 모의고사, 즉시 채점·오답 해설·오답 노트·점수 공유를 제공하는 무료 퀴즈."
    jsonld = [
        breadcrumb_jsonld(crumbs, 0),
        {
            "@context": "https://schema.org",
            "@type": "Quiz",
            "name": "전기기능사 기출문제 유형 퀴즈 · CBT 모의고사",
            "url": BASE + "/quiz.html",
            "description": desc,
            "inLanguage": "ko",
            "educationalLevel": "국가기술자격 기능사",
            "about": "전기기능사 필기 (전기이론, 전기기기, 전기설비기준, 실기·시퀀스·안전)",
            "numberOfQuestions": len(quiz_list),
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": BASE + "/"},
        },
    ]
    return render_page(
        path="quiz.html",
        title=f"전기기능사 기출문제 유형 퀴즈 {len(quiz_list)}문항 · 실전 60문항 CBT 모의고사",
        description=desc,
        keywords="전기기능사 퀴즈, 전기기능사 기출문제 유형, 기출문제 퀴즈, 기출 빈출, CBT 모의고사, 실전 60문항 CBT, 60문항 60분, 전기기능사 모의고사, 타이머 모의고사, 전기이론 문제, 전기기기 문제, 전기설비 문제, 오답 노트, 점수 공유",
        body=body,
        depth=0,
        active="pastquiz",
        breadcrumbs=crumbs,
        jsonld=jsonld,
        extra_scripts='<script src="assets/quiz.js' + av('quiz.js') + '"></script>\n',
    )


def build_flashcards_page(flashcards) -> str:
    cards = flashcards["cards"]
    tags = []
    for c in cards:
        if c["tag"] not in tags:
            tags.append(c["tag"])
    data = {"tags": tags, "cards": cards}
    data_js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    body = read_page_template("flashcards.html")
    # 암기 카드는 조작 화면(publisher-content 없음) — 광고 슬롯·스크립트를 넣지 않는다(ad_slot 이 빈 문자열 반환).
    body = body.replace("%%AD_TOP%%", ad_slot("top", "flashcards.html")).replace("%%AD_BOTTOM%%", ad_slot("bottom", "flashcards.html"))
    body = body.replace("%%FLASHCARD_DATA%%", data_js)
    body = body.replace("%%FC_TOTAL%%", str(len(cards)))
    crumbs = [("홈", "index.html"), ("암기 카드 · 핵심 공식 치트시트", None)]
    desc = f"전기기능사 필기·실기 핵심 공식과 기호, 전선 색상, 시퀀스 약어, KEC 기준, 전압강하·단락, 인버터·UPS, ESD·SPD, 배관·판넬, 시험·법규, 키르히호프·RLC 공진·콘덴서·전자기 유도·고조파, 직류기·동기기·서보/스텝모터·태양광·EV 충전, 전선 SQ/AWG·누전 고장탐지·클린룸·팹 유틸리티·도면 기호·릴레이 핀배열·열화상·커리어까지 클릭으로 뒤집는 암기 카드 {len(cards)}장과 인쇄용 치트시트로 정리."
    jsonld = [
        breadcrumb_jsonld(crumbs, 0),
        {
            "@context": "https://schema.org",
            "@type": "LearningResource",
            "name": "전기기능사 암기 카드 · 치트시트",
            "url": BASE + "/flashcards.html",
            "description": desc,
            "inLanguage": "ko",
            "learningResourceType": "Flashcards",
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": BASE + "/"},
        },
    ]
    return render_page(
        path="flashcards.html",
        title=f"전기기능사 암기 카드 {len(cards)}장 · 핵심 공식 치트시트",
        description=desc,
        keywords="전기기능사 암기 카드, 플래시카드, 전기 공식 치트시트, 전선 색상, 시퀀스 약어, KEC 기준",
        body=body,
        depth=0,
        active="flashcards",
        breadcrumbs=crumbs,
        jsonld=jsonld,
        extra_scripts='<script src="assets/flashcards.js' + av('flashcards.js') + '"></script>\n',
    )


def first_sentence(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return ""
    head = s.split(". ")[0].strip()
    return head if head.endswith(".") else head + "."


def build_resources_page(resources: dict) -> str:
    """추천 영상·유용한 사이트 페이지 — data/resources.json 의 검증된 항목으로 카드·필터·목록을 만든다."""
    cats = resources.get("categories", [])
    items = resources.get("items", [])
    cat_by_id = {c["id"]: c for c in cats}
    total = len(items)
    yt_count = sum(1 for it in items if it.get("kind") == "youtube")
    site_count = sum(1 for it in items if it.get("kind") == "site")

    counts = Counter(it.get("category") for it in items)
    chips = [
        f'<button type="button" class="res-chip active" data-res-chip="all" aria-pressed="true">전체 <small>{total}</small></button>'
    ]
    for c in cats:
        chips.append(
            f'<button type="button" class="res-chip" data-res-chip="{e(c["id"])}" aria-pressed="false">'
            f'{c["icon"]} {e(c["name"])} <small>{counts.get(c["id"], 0)}</small></button>'
        )

    cards = []
    for it in items:
        cat = cat_by_id.get(it.get("category"), {"icon": "📌", "name": ""})
        kind_label = "▶ YouTube" if it.get("kind") == "youtube" else "🏛 공식 사이트"
        kind_cls = "res-kind" if it.get("kind") == "youtube" else "res-kind is-site"
        tags_html = "".join(f'<span class="badge tag-badge">#{e(t)}</span>' for t in it.get("tags", []))
        cards.append(
            f'<article class="card res-card" id="res-{e(it["id"])}" data-res-cat="{e(it["category"])}" '
            f'data-res-kind="{e(it.get("kind", ""))}" data-res-tags="{e(" ".join(it.get("tags", [])))}">'
            '<div class="res-card-head">'
            f'<span class="res-avatar" aria-hidden="true">{cat["icon"]}</span>'
            '<div>'
            f'<h3 class="res-name">{e(it["name"])}</h3>'
            f'<div class="res-meta"><span class="badge {kind_cls}">{e(kind_label)}</span>'
            f'<span class="res-metric">{e(it.get("metric", ""))}</span></div>'
            '</div></div>'
            f'<div class="badge-row res-tags">{tags_html}</div>'
            '<dl class="res-facts">'
            f'<div class="res-fact"><dt>어떤 곳인가요</dt><dd>{e(it.get("what", ""))}</dd></div>'
            f'<div class="res-fact res-why"><dt>왜 추천하나요</dt><dd>{e(it.get("why", ""))}</dd></div>'
            f'<div class="res-fact"><dt>이런 분께 추천</dt><dd>{e(it.get("forWhom", ""))}</dd></div>'
            '</dl>'
            '<div class="res-actions">'
            f'<a class="btn btn-primary res-visit" href="{e(it["url"])}" target="_blank" rel="noopener noreferrer">바로가기 <span aria-hidden="true">↗</span></a>'
            f'<span class="res-url">{e(it.get("displayUrl", ""))}</span>'
            '</div>'
            '</article>'
        )

    table_rows = []
    for it in items:
        cat = cat_by_id.get(it.get("category"), {"name": ""})
        table_rows.append(
            f'<tr><td class="res-t-cat">{cat["icon"]} {e(cat["name"])}</td>'
            f'<td><a href="#res-{e(it["id"])}">{e(it["name"])}</a></td>'
            f'<td>{e(first_sentence(it.get("what", "")))}</td>'
            f'<td><a href="{e(it["url"])}" target="_blank" rel="noopener noreferrer">{e(it.get("displayUrl", ""))} ↗</a></td></tr>'
        )

    body = read_page_template("resources.html")
    repl = {
        "%%AD_TOP%%": ad_slot("top", "resources.html"),
        "%%AD_BOTTOM%%": ad_slot("bottom", "resources.html"),
        "%%RES_TOTAL%%": str(total),
        "%%RES_YT_COUNT%%": str(yt_count),
        "%%RES_SITE_COUNT%%": str(site_count),
        "%%RES_NOTICE_DETAIL%%": e(resources.get("noticeDetail", "")),
        "%%RES_CATEGORY_CHIPS%%": "".join(chips),
        "%%RES_CARDS%%": "".join(cards),
        "%%RES_TABLE_ROWS%%": "".join(table_rows),
        "%%RES_UPDATED%%": e(resources.get("updated", TODAY_STR)),
        "%%RES_SHARE%%": share_bar_html("이 페이지를 공유해 보세요"),
    }
    for k, v in repl.items():
        body = body.replace(k, v)
    left = re.findall(r"%%[A-Z_0-9]+%%", body)
    if left:
        raise ValueError(f"resources.html 에 치환되지 않은 자리표시자가 있습니다: {sorted(set(left))}")

    crumbs = [("홈", "index.html"), ("추천 영상 · 유용한 사이트", None)]
    desc = (
        "전기기능사 이론·실기 무료 강의부터 전기공사 현장·수변전·시설관리 실무, 공구·측정 장비 리뷰, 반도체·건설 현장 일기·취업/단가, "
        "Q-net·KEC·KESCO·한국전기기술인협회·안전보건교육포털·국세청 홈택스·전력거래소 등 공식 사이트까지 — "
        f"직접 확인한 유튜브 채널 {yt_count}곳과 공식 사이트 {site_count}곳, 총 {total}곳을 카테고리·검색으로 골라 보는 추천 자료 페이지."
    )
    faqs = [
        ("여기 소개된 채널과 사이트는 모두 공식 기관인가요?",
         "아닙니다. ‘공식 · 필수 사이트’ 카테고리의 Q-net·KEC·KESCO·국가법령정보센터·건설근로자공제회·고용24·안전보건공단·한국전기기술인협회·안전보건교육포털·국세청 홈택스·전력거래소만 공공기관·협회가 운영하는 공식 사이트입니다. 유튜브 채널은 개인·업체·학원이 운영하는 채널이며, 본 사이트와 제휴 관계가 없습니다."),
        ("구독자 수와 채널 소개는 언제 기준인가요?",
         "카드에 적힌 구독자 수·영상 수·채널 소개는 2027년 1월 2일 YouTube 채널 페이지에서 확인한 공개 정보입니다. 구독자 수는 시간이 지나며 달라지고, 채널 이름이나 주제가 바뀔 수도 있습니다. 링크는 각 채널·사이트의 공식 주소로 연결됩니다."),
        ("영상 속 일당·월급·시공 사례를 그대로 믿어도 되나요?",
         "아니요. 현장 일기·취업/단가 채널의 일당·실수령액·공종 이야기는 해당 시점과 해당 현장, 개인의 경험에 따른 값입니다. 같은 현장에서도 업체·공종·근무 일수·경력에 따라 조건이 달라지므로, 계약 전 단가·일비·급여일은 서면(문자 등)으로 확인하고 공식 기준은 Q-net·건설근로자공제회·고용24에서 확인하시기 바랍니다."),
        ("채널이나 사이트를 추천하고 싶은데 어떻게 하나요?",
         "문의 · 정정 요청 페이지나 자매 블로그 spark-note.tistory.com으로 알려 주세요. 실제로 확인한 뒤 학습·실무에 도움이 되는 자료만 추가합니다. 링크가 끊긴 자료를 알려 주실 때도 같은 곳으로 연락해 주시면 됩니다."),
    ]
    jsonld = [
        breadcrumb_jsonld(crumbs, 0),
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "추천 영상 · 유용한 사이트 — 스파크 위키",
            "description": desc,
            "url": BASE + "/resources.html",
            "inLanguage": "ko",
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": BASE + "/"},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": total,
                "itemListElement": [
                    {"@type": "ListItem", "position": i, "name": it["name"], "url": it["url"]}
                    for i, it in enumerate(items, 1)
                ],
            },
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
    ]
    return render_page(
        path="resources.html",
        title=f"추천 영상 · 유용한 사이트 {total}곳 — 전기기능사 강의 · 전기 현장 · 공구 · 반도체 현장 · 공식 사이트",
        description=desc,
        keywords="전기기능사 무료 강의, 전기기능사 유튜브, 전병칠, 배러데이 소현쌤, 한국전기TV, 대한전기학원, 폴리텍전준옥, 전기 레시피 권원장, 안녕하쌤, 몽키의 전기기능사, 모아 전기TV, 배울학, 한솔아카데미, 주식회사 휴지전력, 아란전기, 이디라TV, 김세용 발송배전, 전기혁명, 하은전기공사, 나는 전공이다, 전기안전관리자, 폴라베어 전실장, 주안공구, 공구왕황부장, 공구히어로TV, 공구브라더스, TOOL PLAYER, 툴킹, 공구남자, 다사와공구, 배운장, 하다보면, 일당백경민씨, 현장탐구소, 직업위키, 현싸장, 전기쟁이, 태국부인 셔터맨, 건설TV, 청년일꾼 일꾼킴, 강남백수형, Q-net 큐넷, 한국전기설비규정 KEC, KESCO 한국전기안전공사, 국가법령정보센터, 건설근로자공제회, 고용24, 안전보건공단, 한국전기기술인협회, 안전보건교육포털, 국세청 홈택스, 전력거래소, 반도체 현장 취업, 전기 공구 추천",
        body=body,
        depth=0,
        active="resources",
        breadcrumbs=crumbs,
        jsonld=jsonld,
        extra_scripts='<script src="assets/resources.js' + av('resources.js') + '"></script>\n',
    )


POLICY_PAGES = {
    "about.html": {
        "title": "사이트 소개",
        "desc": "스파크 위키(Spark Wiki)는 전기기능사 필기·실기와 반도체 현장 전기공 기초를 A to Z로 정리한 한국어 학습 위키입니다. 운영 원칙과 콘텐츠 기준, 참고 자료를 안내합니다.",
        "keywords": "스파크 위키, 사이트 소개, 전기기능사 위키, 운영 원칙, 참고 기준",
    },
    "privacy.html": {
        "title": "개인정보처리방침",
        "desc": "스파크 위키의 개인정보처리방침입니다. 쿠키 사용, Google AdSense 등 제3자 광고, 접속 로그, 이용자의 선택 권리를 안내합니다.",
        "keywords": "개인정보처리방침, 쿠키, Google AdSense, 제3자 광고",
    },
    "terms.html": {
        "title": "이용약관",
        "desc": "스파크 위키 이용약관입니다. 학습 참고용 콘텐츠 고지, 저작권, 면책 사항, 금지 행위를 안내합니다.",
        "keywords": "이용약관, 저작권, 학습 참고용, 면책",
    },
    "contact.html": {
        "title": "문의 · 정정 요청",
        "desc": "스파크 위키 콘텐츠의 오류 정정 요청과 문의 방법을 안내합니다. 티스토리 블로그(spark-note.tistory.com)를 통해 연락할 수 있습니다.",
        "keywords": "문의, 정정 요청, 오류 신고, spark-note",
    },
}


def contact_email_block() -> str:
    """contactEmail 이 유효한 이메일일 때만 mailto 링크 블록을 만든다. 빈 값이면 빈 문자열."""
    if not CONTACT_EMAIL_ENABLED:
        return ""
    email = e(CONTACT_EMAIL)
    return (
        '<div class="contact-email">'
        f'<p><strong>이메일</strong> — <a href="mailto:{email}">{email}</a></p>'
        '<p>오류·오탈자 제보, 저작권·삭제 요청, 제휴·광고 문의, 기능 제안을 이메일로 보내실 수 있습니다. 제목 앞에 문의 유형을 적어 주시면 분류가 빠릅니다.</p>'
        '</div>'
    )


def build_policy_page(filename: str, counts=None) -> str:
    meta = POLICY_PAGES[filename]
    body = read_page_template(filename)
    body = body.replace("%%CONTACT_EMAIL%%", contact_email_block())
    if counts:
        body = (body.replace("%%ARTICLE_COUNT%%", str(counts.get("articles", "")))
                    .replace("%%QUIZ_COUNT%%", str(counts.get("quizzes", "")))
                    .replace("%%FC_COUNT%%", str(counts.get("cards", "")))
                    .replace("%%RES_COUNT%%", str(counts.get("resources", "")))
                    .replace("%%RES_YT%%", str(counts.get("res_yt", "")))
                    .replace("%%RES_SITE%%", str(counts.get("res_site", ""))))
    crumbs = [("홈", "index.html"), (meta["title"], None)]
    jsonld = breadcrumb_jsonld(crumbs, 0)
    return render_page(
        path=filename,
        title=meta["title"],
        description=meta["desc"],
        keywords=meta["keywords"],
        body=body,
        depth=0,
        active="",
        breadcrumbs=crumbs,
        jsonld=jsonld,
    )


# ---------------------------------------------------------------------------
# 404 · sitemap · robots · ads.txt
# ---------------------------------------------------------------------------
def build_404() -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>페이지를 찾을 수 없습니다 (404) | {e(SITE_NAME)}</title>
<meta name="robots" content="noindex, follow">
<meta property="og:title" content="페이지를 찾을 수 없습니다 (404) | {e(SITE_NAME)}">
<meta property="og:type" content="website">
<link rel="icon" href="{e(BASE)}/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{e(BASE)}/assets/style.css">
{THEME_INIT}
{ga_head()}</head>
<body>
<header class="site-header"><div class="container header-inner">
<a class="brand" href="{e(BASE)}/"><span class="brand-mark" aria-hidden="true">⚡</span><span><span class="brand-text">{e(SITE_NAME)}</span><small>{e(SITE_NAME_EN)}</small></span></a>
</div></header>
<main id="main"><div class="container"><div class="prose" style="margin-top:32px">
<h1>404 — 페이지를 찾을 수 없습니다</h1>
<p>주소가 바뀌었거나 삭제된 문서입니다. 아래 링크에서 원하는 문서를 찾아보세요.</p>
<div class="chip-list">
<a class="chip" href="{e(BASE)}/">홈으로</a>
<a class="chip" href="{e(BASE)}/#az-index">A to Z 색인</a>
<a class="chip" href="{e(BASE)}/calculator.html">계산기</a>
<a class="chip" href="{e(BASE)}/quiz.html">퀴즈</a>
<a class="chip" href="{e(BASE)}/flashcards.html">암기 카드</a>
<a class="chip" href="{e(BASE)}/resources.html">추천 자료</a>
</div>
</div></div></main>
</body>
</html>
"""


def build_sitemap(pages) -> str:
    rows = []
    for p, prio, freq in pages:
        loc = BASE + "/" if p == "" else f"{BASE}/{p}"
        rows.append(
            "  <url>\n"
            f"    <loc>{html.escape(loc)}</loc>\n"
            f"    <lastmod>{TODAY_STR}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{prio}</priority>\n"
            "  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )


def _rfc822(date_str: str) -> str:
    """YYYY-MM-DD → RFC 822 형식 (KST 오전 9시 기준)."""
    try:
        d = datetime.date.fromisoformat(date_str)
    except Exception:
        d = TODAY
    dt = datetime.datetime(d.year, d.month, d.day, 9, 0, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))
    return email.utils.format_datetime(dt)


def build_feed_xml(articles) -> str:
    """RSS 2.0 피드 — 모든 위키 문서 포함 (네이버·구글·구독기 노출용)."""
    ordered = sorted(articles, key=lambda a: (a.get("updated", TODAY_STR), a["slug"]), reverse=True)
    items = []
    for a in ordered:
        link = f"{BASE}/articles/{a['slug']}.html"
        cat = CATEGORIES.get(a["category"], {}).get("name", "")
        items.append(
            "    <item>\n"
            f"      <title>{html.escape(a['title'])}</title>\n"
            f"      <link>{html.escape(link)}</link>\n"
            f'      <guid isPermaLink="true">{html.escape(link)}</guid>\n'
            f"      <pubDate>{_rfc822(a.get('updated', TODAY_STR))}</pubDate>\n"
            f"      <category>{html.escape(cat)}</category>\n"
            f"      <description>{html.escape(a.get('description', ''))}</description>\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{html.escape(SITE_NAME)} ({html.escape(SITE_NAME_EN)})</title>\n"
        f"    <link>{html.escape(BASE + '/')}</link>\n"
        f'    <atom:link href="{html.escape(BASE + "/feed.xml")}" rel="self" type="application/rss+xml"/>\n'
        f"    <description>{html.escape(CFG['description'])}</description>\n"
        "    <language>ko</language>\n"
        f"    <lastBuildDate>{_rfc822(TODAY_STR)}</lastBuildDate>\n"
        "    <generator>스파크 위키 정적 빌더 (scripts/build.py)</generator>\n"
        "    <image>\n"
        f"      <url>{html.escape(BASE + '/assets/og-image.png')}</url>\n"
        f"      <title>{html.escape(SITE_NAME)}</title>\n"
        f"      <link>{html.escape(BASE + '/')}</link>\n"
        "    </image>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def build_llms_txt(articles, quiz_list, cards, sitemap_count: int, resources=None) -> str:
    """llms.txt — AI 검색·답변 엔진이 사이트 구조와 핵심 주소를 읽게 하는 안내 파일."""
    L = []
    L.append(f"# {SITE_NAME} ({SITE_NAME_EN})")
    L.append("")
    L.append(f"> {TAGLINE}")
    L.append("")
    L.append(f"{SITE_NAME}는 {CFG['description']}")
    L.append("")
    L.append("한국어로 작성된 공개 학습 자료입니다. 인용할 때는 출처(스파크 위키, 해당 URL)를 표기해 주세요. 모든 내용은 학습 참고용이며, 시험·현장 적용 시 최신 KEC(한국전기설비규정)·전기설비기술기준·산업안전보건기준·Q-net 공고를 확인해야 합니다. 특정 반도체 현장의 도면·설비 수치·보안 자료는 다루지 않습니다.")
    L.append("")
    L.append("## 핵심 페이지")
    L.append("")
    L.append(f"- [홈]({BASE}/): 사이트 소개, 통합 검색, 카테고리 카드, 오늘의 공식, A to Z 색인")
    past_n = sum(1 for q in quiz_list if q.get("pastStyle"))
    L.append(f"- [실전 60문항 CBT 풀 모의고사]({BASE}/quiz.html#full): 실제 전기기능사 필기 형식 — 60문항(전기이론·전기기기·전기설비·실기 각 15문항) · 60분 타이머 · 60점(36/60) 이상 합격 판정 · 과목별 정답률 요약 바")
    L.append(f"- [기출문제 유형 퀴즈 {past_n}문항 · CBT 모의고사]({BASE}/quiz.html#past): 기출 빈출(pastStyle) 문항, 과목별 세트(전기이론·전기기기·전기설비), 20문항 제한시간 CBT 타이머 모의고사, 즉시 채점·오답 해설. 전기기능사 출제 기준·빈출 유형을 반영한 자체 제작 연습 문항(실제 기출 복제 아님)")
    L.append(f"- [전기 공식 계산기 {CALC_COUNT}종]({BASE}/calculator.html): 옴의 법칙, 단상/3상 전력·전류, 전압강하, 직렬·병렬 합성, 역률 개선 콘덴서, 전동기 정격·기동전류, 조도·등기구 수, 차단기 정격·전선 굵기 참고, 전선관 점유율·추천 관경, 전력량·예상 전기요금, 전선 규격 SQ↔AWG·도체 저항 환산, 저항 색띠 4·5밴드 판독기")
    L.append(f"- [전기기능사 전체 기출 스타일 퀴즈 {len(quiz_list)}문항]({BASE}/quiz.html): 4개 분야 4지선다, 랜덤 20문항 모의고사, 타이머 모의고사, 분야별 10문항, 오답 노트, 해설과 관련 문서 링크")
    L.append(f"- [암기 카드 {len(cards)}장 · 치트시트]({BASE}/flashcards.html): 공식·기호·단위·전선 색상·시퀀스 약어·KEC·안전·저항 색띠·전선/차단기·PLC/반도체·전압강하/단락·인버터/UPS·ESD/SPD·배관/판넬·시험/법규·키르히호프/테브난·RLC 공진·정전기/콘덴서·전자기 유도·고조파/THD·직류기·동기기·서보/스텝모터·태양광 PV·EV 충전·전선 SQ/AWG·누전/고장탐지·클린룸/공조·팹 유틸리티·도면 기호·릴레이 핀배열·실기도면·열화상·커리어/자격증 카드와 인쇄용 치트시트")
    if resources:
        rc = resources.get("categories", [])
        ri = resources.get("items", [])
        rcat = {c["id"]: c["name"] for c in rc}
        L.append(f"- [추천 영상 · 유용한 사이트 {len(ri)}곳]({BASE}/resources.html): 전기기능사 이론·실기 무료 강의, 전기공사 현장 실무, 공구 리뷰, 반도체 현장 일기·취업 정보, Q-net·KEC·KESCO 등 공식 사이트를 카테고리·검색으로 골라 보는 큐레이션 페이지. 외부 채널·기관과 제휴 관계 없음")
    L.append("")
    for ck in CATEGORY_ORDER:
        c = CATEGORIES[ck]
        cat_arts = [a for a in articles if a["category"] == ck]
        L.append(f"## 위키 문서 — {c['name']} ({len(cat_arts)}편)")
        L.append("")
        L.append(f"카테고리 페이지: {BASE}/category/{ck}.html — {c['desc']}")
        L.append("")
        for a in cat_arts:
            L.append(f"- [{a['title']}]({BASE}/articles/{a['slug']}.html): {a.get('description', '')}")
        L.append("")
    if resources:
        L.append(f"## 추천 영상 · 유용한 사이트 ({len(resources.get('items', []))}곳)")
        L.append("")
        for c in resources.get("categories", []):
            citems = [it for it in resources.get("items", []) if it.get("category") == c["id"]]
            L.append(f"### {c['icon']} {c['name']} ({len(citems)}곳)")
            L.append("")
            for it in citems:
                L.append(f"- [{it['name']}]({it['url']}): {it['what']} / 왜 추천: {it['why']} / 이런 분께: {it['forWhom']}")
            L.append("")
    L.append("## 사이트 안내")
    L.append("")
    L.append(f"- [사이트 소개]({BASE}/about.html): 운영 원칙과 콘텐츠 기준")
    L.append(f"- [문의 · 정정 요청]({BASE}/contact.html): 오류 정정과 문의 안내")
    L.append(f"- [개인정보처리방침]({BASE}/privacy.html)")
    L.append(f"- [이용약관]({BASE}/terms.html)")
    L.append("")
    L.append("## 피드 · 사이트맵")
    L.append("")
    L.append(f"- [RSS 2.0 피드 feed.xml]({BASE}/feed.xml): 위키 문서 {len(articles)}편 전체")
    L.append(f"- [sitemap.xml]({BASE}/sitemap.xml): 전체 URL {sitemap_count}개")
    L.append(f"- [robots.txt]({BASE}/robots.txt)")
    L.append("")
    L.append("## 자매 블로그")
    L.append("")
    L.append(f"- [루카스의 전기·반도체 노트 (티스토리)]({TISTORY_URL}): 스파크 위키와 같은 운영자(루카스의노트)가 운영하는 티스토리 블로그. 전기기능사 공부 기록과 전기·반도체 현장 이야기.")
    L.append(f"- [GitHub 저장소]({REPO_URL}): 정적 사이트 빌더·데이터 원본")
    L.append("")
    return "\n".join(L)


def build_og_image(dest: Path, n_articles: int = 26, n_quiz: int = 112, n_cards: int = 107):
    """OG 이미지(1200x630) 생성 — Pillow·한글 폰트가 없으면 기존 파일을 유지한다."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False
    font_path = None
    for cand in [
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]:
        if Path(cand).exists():
            font_path = cand
            break
    if not font_path:
        return False
    bold_path = font_path
    for cand in [
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.otf",
    ]:
        if Path(cand).exists():
            bold_path = cand
            break
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (13, 23, 44))
    dr = ImageDraw.Draw(img)
    # 대각 그라데이션 배경
    for y in range(H):
        for_x = y / H
        r = int(12 + 18 * (1 - for_x))
        g = int(22 + 40 * (1 - for_x))
        b = int(44 + 86 * (1 - for_x))
        dr.line([(0, y), (W, y)], fill=(r, g, b))
    # 장식 원
    dr.ellipse([820, -180, 1380, 380], fill=(24, 64, 140))
    dr.ellipse([900, 380, 1300, 780], fill=(10, 110, 140))
    dr.rounded_rectangle([70, 86, 144, 160], radius=18, fill=(37, 99, 235))
    dr.polygon([(110, 100), (88, 128), (105, 128), (100, 148), (124, 120), (107, 120)], fill=(255, 255, 255))
    f_small = ImageFont.truetype(font_path, 28)
    f_title = ImageFont.truetype(bold_path, 92)
    f_en = ImageFont.truetype(font_path, 44)
    f_sub = ImageFont.truetype(font_path, 30)
    f_chip = ImageFont.truetype(font_path, 26)
    dr.text((170, 104), "전기기능사 · 반도체 현장 전기공 A to Z", font=f_small, fill=(165, 210, 255))
    dr.text((70, 196), "스파크 위키", font=f_title, fill=(255, 255, 255))
    dr.text((72, 312), "Spark Wiki", font=f_en, fill=(125, 195, 255))
    dr.text((72, 384), "전기기능사 · 반도체 현장 전기공", font=f_sub, fill=(220, 232, 248))
    dr.text((72, 424), "A to Z 백과사전 & 학습 도구", font=f_sub, fill=(220, 232, 248))
    chips = [f"위키 문서 {n_articles}편", f"공식 계산기 {CALC_COUNT}종", f"퀴즈 {n_quiz}문항", f"암기 카드 {n_cards}장"]
    x = 72
    for ch in chips:
        w = dr.textlength(ch, font=f_chip)
        dr.rounded_rectangle([x, 494, x + w + 40, 550], radius=28, fill=(24, 45, 84), outline=(70, 130, 230), width=2)
        dr.text((x + 20, 506), ch, font=f_chip, fill=(225, 238, 255))
        x += int(w) + 56
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, "PNG", optimize=True)
    return True


# ---------------------------------------------------------------------------
# 메인 빌드
# ---------------------------------------------------------------------------
def clean_out() -> str:
    """docs/ 를 비우고 다시 만든다. docs/CNAME(커스텀 도메인)은 지우기 전에 읽어서 반환한다."""
    preserved_cname = ""
    cname_path = OUT / "CNAME"
    if cname_path.exists():
        preserved_cname = cname_path.read_text(encoding="utf-8").strip()
    if OUT.exists():
        for child in OUT.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    return preserved_cname


def copy_assets():
    dest = OUT / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    for f in sorted(ASSETS.iterdir()):
        if f.is_file() and f.name != "og-image.png":
            shutil.copy2(f, dest / f.name)


def build():
    articles = load_articles()
    quizzes = load_json(DATA / "quizzes.json")
    flashcards = load_json(DATA / "flashcards.json")
    resources = load_json(DATA / "resources.json")
    quiz_list = quizzes["questions"]
    cards = flashcards["cards"]

    by_slug = {a["slug"]: a for a in articles}
    if len(by_slug) != len(articles):
        raise ValueError("중복된 article slug가 있습니다")

    preserved_cname = clean_out()
    copy_assets()

    # 설정 · 검색 인덱스
    cfg_js = {
        "siteName": SITE_NAME,
        "siteNameEn": SITE_NAME_EN,
        "baseUrl": BASE,
        "adsenseClientId": ADSENSE_CLIENT,
        "adsenseSlots": ADSENSE_SLOTS,
        "updated": TODAY_STR,
    }
    (OUT / "assets" / "config.js").write_text(
        "window.SPARK_WIKI_CONFIG = " + json.dumps(cfg_js, ensure_ascii=False) + ";\n", encoding="utf-8"
    )
    search_index = build_search_index(articles, quiz_list, cards, resources)
    (OUT / "assets" / "search-index.js").write_text(
        "window.SPARK_SEARCH_INDEX = " + json.dumps(search_index, ensure_ascii=False) + ";\n", encoding="utf-8"
    )

    # 자산 버전 해시 계산
    _AV.clear()
    for f in sorted((OUT / "assets").iterdir()):
        if f.is_file() and f.suffix in (".css", ".js"):
            _AV[f.name] = hashlib.md5(f.read_bytes()).hexdigest()[:8]

    # OG 이미지
    ok_og = build_og_image(OUT / "assets" / "og-image.png", len(articles), len(quiz_list), len(cards))
    if not ok_og and (ASSETS / "og-image.png").exists():
        shutil.copy2(ASSETS / "og-image.png", OUT / "assets" / "og-image.png")

    pages_for_sitemap = []
    written = []

    # 홈
    (OUT / "index.html").write_text(build_index(articles, quiz_list, cards, resources), encoding="utf-8")
    written.append("index.html")
    pages_for_sitemap.append(("", "1.0", "daily"))

    # 카테고리
    (OUT / "category").mkdir(exist_ok=True)
    for ck in CATEGORY_ORDER:
        cat_arts = [a for a in articles if a["category"] == ck]
        html_text = build_category_page(ck, cat_arts, articles)
        (OUT / "category" / f"{ck}.html").write_text(html_text, encoding="utf-8")
        written.append(f"category/{ck}.html")
        pages_for_sitemap.append((f"category/{ck}.html", "0.7", "weekly"))

    # 위키 문서
    (OUT / "articles").mkdir(exist_ok=True)
    for ck in CATEGORY_ORDER:
        cat_arts = [a for a in articles if a["category"] == ck]
        for i, a in enumerate(cat_arts):
            prev_a = cat_arts[i - 1] if i > 0 else None
            next_a = cat_arts[i + 1] if i < len(cat_arts) - 1 else None
            html_text = build_article_page(a, prev_a, next_a, cat_arts, by_slug, len(cards))
            (OUT / "articles" / f"{a['slug']}.html").write_text(html_text, encoding="utf-8")
            written.append(f"articles/{a['slug']}.html")
            pages_for_sitemap.append((f"articles/{a['slug']}.html", "0.8", "weekly"))

    # 도구 페이지
    (OUT / "calculator.html").write_text(build_calculator_page(), encoding="utf-8")
    written.append("calculator.html")
    pages_for_sitemap.append(("calculator.html", "0.8", "weekly"))

    (OUT / "quiz.html").write_text(build_quiz_page(quizzes, by_slug), encoding="utf-8")
    written.append("quiz.html")
    pages_for_sitemap.append(("quiz.html", "0.8", "weekly"))

    (OUT / "flashcards.html").write_text(build_flashcards_page(flashcards), encoding="utf-8")
    written.append("flashcards.html")
    pages_for_sitemap.append(("flashcards.html", "0.8", "weekly"))

    # 추천 영상 · 유용한 사이트
    (OUT / "resources.html").write_text(build_resources_page(resources), encoding="utf-8")
    written.append("resources.html")
    pages_for_sitemap.append(("resources.html", "0.8", "weekly"))

    # 정책 페이지
    counts = {"articles": len(articles), "quizzes": len(quiz_list), "cards": len(cards)}
    _res_items = resources.get("items", []) if resources else []
    counts["resources"] = len(_res_items)
    counts["res_yt"] = sum(1 for it in _res_items if it.get("kind") == "youtube")
    counts["res_site"] = sum(1 for it in _res_items if it.get("kind") == "site")
    for fn in POLICY_PAGES:
        (OUT / fn).write_text(build_policy_page(fn, counts), encoding="utf-8")
        written.append(fn)
        pages_for_sitemap.append((fn, "0.3", "monthly"))

    # 404 · sitemap · robots · ads.txt · .nojekyll
    (OUT / "404.html").write_text(build_404(), encoding="utf-8")
    (OUT / "sitemap.xml").write_text(build_sitemap(pages_for_sitemap), encoding="utf-8")
    (OUT / "feed.xml").write_text(build_feed_xml(articles), encoding="utf-8")
    (OUT / "llms.txt").write_text(build_llms_txt(articles, quiz_list, cards, len(pages_for_sitemap), resources), encoding="utf-8")
    (OUT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: " + BASE + "/sitemap.xml\n", encoding="utf-8"
    )
    (OUT / "ads.txt").write_text(
        "# Google AdSense ads.txt\n"
        "# 애드센스 승인 후 아래 둘째 줄의 맨 앞 '#'을 지우고 pub-0000000000000000 자리에\n"
        "# 본인의 퍼블리셔 ID(예: pub-1234567890123456)를 넣으면 됩니다.\n"
        "# google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0\n",
        encoding="utf-8",
    )
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    # 커스텀 도메인 CNAME 보존/생성 — config.customDomain 이 있으면 그 값으로, 없으면 기존 docs/CNAME 을 유지
    cname = CUSTOM_DOMAIN or preserved_cname
    if cname:
        (OUT / "CNAME").write_text(cname + "\n", encoding="utf-8")

    # 요약 출력
    total_chars = sum(text_len(article_plain_text(a)) for a in articles)
    print("✅ 스파크 위키 빌드 완료")
    print(f"   출력 폴더: {OUT}")
    print(f"   생성 페이지: {len(written)}개 (위키 문서 {len(articles)}편, 카테고리 {len(CATEGORY_ORDER)}개, 도구 3개, 추천 자료 1개, 정책 4개, 홈 1개)")
    print(f"   위키 문서 본문 분량: 총 {total_chars:,}자 (평균 {total_chars // max(1, len(articles)):,}자/편)")
    print(f"   퀴즈: {len(quiz_list)}문항 (기출문제 유형 {sum(1 for q in quiz_list if q.get('pastStyle'))}문항) / 암기 카드: {len(cards)}장 / 검색 인덱스: {len(search_index)}건")
    print(f"   OG 이미지 생성: {'성공' if ok_og else '건너뜀(기존 파일 유지)'}")
    print(f"   sitemap URL: {len(pages_for_sitemap)}개 / feed.xml 항목: {len(articles)}개 / llms.txt 생성 / 추천 자료 {len(resources.get('items', []))}곳(유튜브 {sum(1 for it in resources.get('items', []) if it.get('kind') == 'youtube')} · 공식 사이트 {sum(1 for it in resources.get('items', []) if it.get('kind') == 'site')})")
    print(f"   커스텀 도메인 CNAME: {cname + ' (docs/CNAME 생성)' if cname else '없음 (config.customDomain 빈 값 · 기존 CNAME 없음)'}")
    print(f"   문의 이메일(contactEmail): {'설정됨 — contact.html mailto 표시' if CONTACT_EMAIL_ENABLED else '빈 값 — contact.html 에 mailto 미출력'}")
    print(f"   AdSense 광고 슬롯: {'퍼블리셔 ID 설정됨 — 허용 페이지(홈·카테고리·문서·계산기·추천 자료)에만 삽입, 퀴즈·암기카드·정책·404 제외' if ADSENSE_CLIENT else '퍼블리셔 ID 빈 값 — 스크립트 미삽입(허용 페이지에 숨김 자리만)'}")
    print(f"   SVG 다이어그램 포함 문서: {sum(1 for a in articles if '<svg' in ' '.join(s.get('html', '') for s in a.get('sections', [])))}편")


if __name__ == "__main__":
    build()
