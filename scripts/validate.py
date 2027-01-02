#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
스파크 위키(Spark Wiki) — 빌드 결과 전수 검증 스크립트
=======================================================
1) JSON 문법/스키마/분량 검사 (articles, quizzes, flashcards, config)
2) docs/ 정적 HTML 전수 링크 검사 (내부 링크·앵커·자산 → 깨진 링크 0건 확인)
3) SEO 요소 검사 (title, description, canonical, lang, sitemap, robots, ads.txt)
4) JS 구문 검사 (node 있으면 `node --check`, 없으면 esprima 파서로 대체)
5) HTML 태그 균형 검사

실행:  python3 scripts/validate.py
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "docs"

REQUIRED_ARTICLES = [
    "formula-cheat-30", "three-phase-power",
    "wire-ampacity-breaker", "resistor-color-code",
    "practical-mistakes-top10", "multimeter-clamp-guide", "plc-basics",
    "fab-electrician-prep", "electric-interview-qa", "electrical-units-prefixes",
    # 3차 업그레이드 신규 8편
    "electrician-exam-roadmap", "substation-basics", "motor-starting-methods", "insulation-ground-testing",
    "lighting-illuminance", "power-factor-capacitor", "protective-relays", "semiconductor-fab-safety-2",
    # 4차 업그레이드 신규 10편
    "voltage-drop-calc", "short-circuit-current", "inverter-vfd-basics", "ups-battery-system",
    "esd-cleanroom-grounding", "surge-arrester-lightning", "conduit-fill-bending", "panel-wiring-ferrule",
    "electric-exam-past-trends", "electric-safety-legal-terms",
    # 5차 초대업그레이드 신규 20편
    "kirchhoff-thevenin", "rlc-resonance", "electrostatics-capacitor", "magnetic-induction-lenz", "harmonic-distortion-thd",
    "dc-motor-basics", "synchronous-generator", "servo-stepper-motor", "solar-pv-basics", "ev-charger-electrical",
    "relay-timer-pinout", "practical-drawing-reading", "cable-sizing-iec", "thermal-imaging-inspection", "ground-fault-troubleshooting",
    "cleanroom-class-hvac", "semiconductor-fab-utility", "electric-blueprint-symbols", "electrician-salary-career", "electrical-cert-roadmap",
]

NEW_4TH_ARTICLES = [
    "voltage-drop-calc", "short-circuit-current", "inverter-vfd-basics", "ups-battery-system",
    "esd-cleanroom-grounding", "surge-arrester-lightning", "conduit-fill-bending", "panel-wiring-ferrule",
    "electric-exam-past-trends", "electric-safety-legal-terms",
]

NEW_5TH_ARTICLES = [
    "kirchhoff-thevenin", "rlc-resonance", "electrostatics-capacitor", "magnetic-induction-lenz", "harmonic-distortion-thd",
    "dc-motor-basics", "synchronous-generator", "servo-stepper-motor", "solar-pv-basics", "ev-charger-electrical",
    "relay-timer-pinout", "practical-drawing-reading", "cable-sizing-iec", "thermal-imaging-inspection", "ground-fault-troubleshooting",
    "cleanroom-class-hvac", "semiconductor-fab-utility", "electric-blueprint-symbols", "electrician-salary-career", "electrical-cert-roadmap",
]

# 3차 업그레이드 주제별 퀴즈 최소 문항 수 (신규 문서당 5문항 이상)
TOPIC_QUIZ_MIN = {
    "electrician-exam-roadmap": 5, "substation-basics": 5, "motor-starting-methods": 5,
    "insulation-ground-testing": 5, "lighting-illuminance": 5, "power-factor-capacitor": 5,
    "protective-relays": 5, "semiconductor-fab-safety-2": 5,
    # 4차 업그레이드 신규 10편 (각 4문항 이상)
    "voltage-drop-calc": 4, "short-circuit-current": 4, "inverter-vfd-basics": 4, "ups-battery-system": 4,
    "esd-cleanroom-grounding": 4, "surge-arrester-lightning": 4, "conduit-fill-bending": 4,
    "panel-wiring-ferrule": 4, "electric-exam-past-trends": 4, "electric-safety-legal-terms": 4,
    # 5차 업그레이드 신규 20편 (각 4문항 이상, 실제 6문항)
    "kirchhoff-thevenin": 4, "rlc-resonance": 4, "electrostatics-capacitor": 4, "magnetic-induction-lenz": 4, "harmonic-distortion-thd": 4,
    "dc-motor-basics": 4, "synchronous-generator": 4, "servo-stepper-motor": 4, "solar-pv-basics": 4, "ev-charger-electrical": 4,
    "relay-timer-pinout": 4, "practical-drawing-reading": 4, "cable-sizing-iec": 4, "thermal-imaging-inspection": 4, "ground-fault-troubleshooting": 4,
    "cleanroom-class-hvac": 4, "semiconductor-fab-utility": 4, "electric-blueprint-symbols": 4, "electrician-salary-career": 4, "electrical-cert-roadmap": 4,
}

DIAGRAM_SLUGS = ["ohm-law", "ac-circuit", "circuit-connection", "sequence-control", "wire-color-code", "three-phase-power", "wire-ampacity-breaker",
                 "substation-basics", "motor-starting-methods", "insulation-ground-testing", "power-factor-capacitor",
                 "inverter-vfd-basics", "ups-battery-system", "surge-arrester-lightning", "conduit-fill-bending",
                 # 5차 업그레이드 신규 다이어그램 8편
                 "kirchhoff-thevenin", "rlc-resonance", "harmonic-distortion-thd", "relay-timer-pinout",
                 "solar-pv-basics", "ev-charger-electrical", "cleanroom-class-hvac", "electrical-cert-roadmap"]

MIN_ARTICLES = 64
MIN_QUIZZES = 320
MIN_QUIZ_PER_FIELD = 80
MIN_FLASHCARDS = 220
MIN_SITEMAP_URLS = 77
MIN_CALC_TABS = 12
MIN_NEW_ARTICLE_CHARS = 3000
MIN_NEW_5TH_ARTICLE_CHARS = 4000

errors = []
warnings = []

# 공개 문의 이메일 형식 · 개인 이메일 하드코딩 금지 목록
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PERSONAL_EMAIL_BLOCKLIST = ["huh1004as@gmail.com", "huh1004as@naver.com", "huh1004as"]

# 애드센스 광고 금지 페이지 — Publisher Policy: publisher 콘텐츠가 없는 조작 화면·정책·404
ADS_BLOCKED_PAGES = ["quiz.html", "flashcards.html", "about.html", "privacy.html", "terms.html", "contact.html", "404.html"]
ADS_MARKERS = ["adsbygoogle", "pagead2.googlesyndication.com", "data-ad-client", 'class="ad-slot"', "ad-placeholder"]


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def strip_tags(s):
    return re.sub(r"<[^>]+>", " ", s or "")


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(strip_tags(s))).strip()


# ---------------------------------------------------------------------------
# 1. 데이터 검사
# ---------------------------------------------------------------------------
def check_data():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    for key in ["siteName", "baseUrl", "description", "adsenseClientId"]:
        if key not in cfg:
            err(f"config.json 필수 키 누락: {key}")
    for key in ["googleSiteVerification", "naverSiteVerification"]:
        if key not in cfg:
            err(f"config.json 키 누락: {key} (검색엔진 소유확인 메타 태그 자리)")
        elif not isinstance(cfg.get(key), str):
            err(f"config.json {key} 값은 문자열이어야 함")
    if "gaMeasurementId" not in cfg:
        err("config.json 키 누락: gaMeasurementId (GA4 측정 ID 자리)")
    elif not isinstance(cfg.get("gaMeasurementId"), str):
        err("config.json gaMeasurementId 값은 문자열이어야 함")
    elif cfg.get("gaMeasurementId", "").strip() and not re.match(r"^G-[A-Z0-9]+$", cfg["gaMeasurementId"].strip()):
        err(f"config.json gaMeasurementId 형식 오류: {cfg['gaMeasurementId']!r} (G-XXXXXXXXXX 형식이어야 함)")
    # 공개 문의 이메일 자리(contactEmail) — 빈 값이면 contact.html 에 mailto 를 출력하지 않는다
    if "contactEmail" not in cfg:
        err("config.json 키 누락: contactEmail (공개 문의 이메일 자리 — 빈 값이면 표시하지 않음)")
    elif not isinstance(cfg.get("contactEmail"), str):
        err("config.json contactEmail 값은 문자열이어야 함")
    elif cfg.get("contactEmail", "").strip() and not EMAIL_RE.match(cfg["contactEmail"].strip()):
        err(f"config.json contactEmail 형식 오류: {cfg['contactEmail']!r}")
    # 커스텀 도메인 CNAME 자리(customDomain)
    if "customDomain" not in cfg:
        err("config.json 키 누락: customDomain (커스텀 도메인 CNAME 자리 — 빈 값이면 기존 docs/CNAME 보존)")
    elif not isinstance(cfg.get("customDomain"), str):
        err("config.json customDomain 값은 문자열이어야 함")
    aci = (cfg.get("adsenseClientId") or "").strip()
    if aci and not re.match(r"^ca-pub-\d{16}$", aci):
        err(f"config.json adsenseClientId 형식 오류: {aci!r} (ca-pub- + 숫자 16자)")

    arts = []
    seen = set()
    for f in sorted((DATA / "articles").glob("*.json")):
        try:
            arr = json.loads(f.read_text(encoding="utf-8"))
        except Exception as ex:
            err(f"JSON 문법 오류: {f.name}: {ex}")
            continue
        if not isinstance(arr, list):
            err(f"{f.name}: 최상위 배열이 아님")
            continue
        for a in arr:
            arts.append(a)
            slug = a.get("slug", "")
            if not re.match(r"^[a-z0-9][a-z0-9-]*$", slug):
                err(f"slug 형식 오류: {slug!r}")
            if slug in seen:
                err(f"중복 slug: {slug}")
            seen.add(slug)
            for k in ["title", "navTitle", "description", "intro", "category", "keywords", "sections", "faqs", "related"]:
                if k not in a:
                    err(f"{slug}: 필드 누락 {k}")
            if a.get("category") not in ["theory", "machines", "practical", "field"]:
                err(f"{slug}: category 값 오류 {a.get('category')}")
            desc = a.get("description", "")
            if not (40 <= len(desc) <= 200):
                warn(f"{slug}: description 길이 {len(desc)}자 (권장 50~180)")
            secs = a.get("sections", [])
            if len(secs) < 4:
                err(f"{slug}: 섹션 {len(secs)}개 (4개 이상 필요)")
            sec_ids = set()
            for s in secs:
                for k in ["id", "h", "html"]:
                    if not s.get(k):
                        err(f"{slug}: 섹션 필드 누락 {k}")
                if s.get("id") in sec_ids:
                    err(f"{slug}: 섹션 id 중복 {s.get('id')}")
                sec_ids.add(s.get("id"))
            if len(a.get("faqs", [])) < 3:
                err(f"{slug}: FAQ {len(a.get('faqs', []))}개 (3개 이상 필요)")
            if "<" in a.get("intro", "") or ">" in a.get("intro", ""):
                err(f"{slug}: intro 에 HTML 태그가 있음 — 리드 문단은 이스케이프되어 그대로 노출됨")
            for fq in a.get("faqs", []):
                if not fq.get("q") or not fq.get("a"):
                    err(f"{slug}: FAQ q/a 누락")
                if "<" in fq.get("a", ""):
                    warn(f"{slug}: FAQ 답변에 HTML 태그가 있음(JSON-LD 텍스트에 그대로 노출)")
            body_parts = [a.get("intro", "")] + [s.get("html", "") for s in secs] + [f.get("q", "") + " " + f.get("a", "") for f in a.get("faqs", [])]
            fb = a.get("formulaBox") or {}
            for it in fb.get("items", []):
                body_parts.append(it.get("name", "") + " " + it.get("eq", "") + " " + it.get("note", ""))
            n = len(plain(" ".join(body_parts)))
            if n < 1500:
                err(f"{slug}: 본문 분량 {n}자 (1,500자 이상 필요)")
            if "<h1" in " ".join(s.get("html", "") for s in secs):
                err(f"{slug}: 섹션 본문에 h1 태그 사용")
            if len(a.get("keywords", [])) < 5:
                warn(f"{slug}: keywords {len(a.get('keywords', []))}개")

    total = len(arts)
    print(f"  · 위키 문서: {total}편 (요구 {MIN_ARTICLES}편 이상)")
    if total < MIN_ARTICLES:
        err(f"위키 문서 {total}편 — {MIN_ARTICLES}편 이상 필요")
    for s in REQUIRED_ARTICLES:
        if s not in seen:
            err(f"필수 위키 문서 누락: {s}")
    cats = Counter(a.get("category") for a in arts)
    for c in ["theory", "machines", "practical", "field"]:
        if cats.get(c, 0) < 4:
            err(f"카테고리 {c}: {cats.get(c, 0)}편 — 4편 이상 필요")
    print(f"  · 카테고리별: {dict(cats)}")
    lens = [len(plain(" ".join([a.get("intro", "")] + [s.get("html", "") for s in a.get("sections", [])] + [f.get("q", "") + " " + f.get("a", "") for f in a.get("faqs", [])]))) for a in arts]
    if lens:
        print(f"  · 문서 분량: 최소 {min(lens):,}자 / 평균 {sum(lens)//len(lens):,}자 / 최대 {max(lens):,}자")
    lens_by_slug = {}
    for a in arts:
        sl = a.get("slug", "")
        n = len(plain(" ".join([a.get("intro", "")] + [s.get("html", "") for s in a.get("sections", [])] + [f.get("q", "") + " " + f.get("a", "") for f in a.get("faqs", [])])))
        lens_by_slug[sl] = n
    for sl in NEW_4TH_ARTICLES:
        if sl in lens_by_slug and lens_by_slug[sl] < MIN_NEW_ARTICLE_CHARS:
            err(f"4차 신규 문서 {sl}: 본문 {lens_by_slug[sl]}자 — {MIN_NEW_ARTICLE_CHARS:,}자 이상 필요")
    print("  · 4차 신규 10편 분량: " + ", ".join(f"{sl}={lens_by_slug.get(sl, 0):,}자" for sl in NEW_4TH_ARTICLES))
    for sl in NEW_5TH_ARTICLES:
        if sl not in seen:
            err(f"5차 신규 문서 누락: {sl}")
        elif lens_by_slug.get(sl, 0) < MIN_NEW_5TH_ARTICLE_CHARS:
            err(f"5차 신규 문서 {sl}: 본문 {lens_by_slug.get(sl, 0)}자 — {MIN_NEW_5TH_ARTICLE_CHARS:,}자 이상 필요")
    print("  · 5차 신규 20편 분량: " + ", ".join(f"{sl}={lens_by_slug.get(sl, 0):,}자" for sl in NEW_5TH_ARTICLES))

    for a in arts:
        for rs in a.get("related", []):
            if rs not in seen:
                err(f"{a.get('slug')}: related 문서 없음 {rs}")
            if rs == a.get("slug"):
                err(f"{a.get('slug')}: related에 자기 자신")

    # 퀴즈
    quizzes = json.loads((DATA / "quizzes.json").read_text(encoding="utf-8"))
    qs = quizzes.get("questions", [])
    print(f"  · 퀴즈 문항: {len(qs)}개 (요구 {MIN_QUIZZES}문항 이상 · 분야별 {MIN_QUIZ_PER_FIELD}문항 이상)")
    if len(qs) < MIN_QUIZZES:
        err(f"퀴즈 {len(qs)}문항 — {MIN_QUIZZES}문항 이상 필요")
    qids = set()
    qfields = Counter()
    for q in qs:
        qid = q.get("id", "")
        if qid in qids:
            err(f"퀴즈 id 중복: {qid}")
        qids.add(qid)
        if q.get("field") not in ["theory", "machine", "code", "practical"]:
            err(f"{qid}: field 값 오류 {q.get('field')}")
        qfields[q.get("field")] += 1
        if len(q.get("choices", [])) != 4:
            err(f"{qid}: 보기 4개가 아님")
        ans = q.get("answer")
        if not isinstance(ans, int) or not (0 <= ans <= 3):
            err(f"{qid}: answer 인덱스 오류 {ans}")
        if not q.get("explain"):
            err(f"{qid}: 해설 누락")
        if q.get("article") not in seen:
            err(f"{qid}: 관련 문서 slug 없음 {q.get('article')}")
        if not q.get("q"):
            err(f"{qid}: 문제 텍스트 누락")
        if not isinstance(q.get("pastStyle"), bool):
            err(f"{qid}: pastStyle 불리언 값 누락")
        if not str(q.get("tag", "")).strip():
            err(f"{qid}: 출제 포인트 태그(tag) 누락")
        for c in q.get("choices", []):
            if not str(c).strip():
                err(f"{qid}: 빈 보기")
        # 정답 분포 편중 체크
    for fld, cnt in qfields.items():
        if cnt < MIN_QUIZ_PER_FIELD:
            err(f"퀴즈 분야 {fld}: {cnt}문항 ({MIN_QUIZ_PER_FIELD}문항 이상 필요)")
    print(f"    분야별: {dict(qfields)}")
    q_by_article = Counter(q.get("article") for q in qs)
    for slug, need in TOPIC_QUIZ_MIN.items():
        if q_by_article.get(slug, 0) < need:
            err(f"신규 주제 퀴즈 부족 — {slug}: {q_by_article.get(slug, 0)}문항 ({need}문항 이상 필요)")
    print(f"    주제별 최소 문항: " + ", ".join(f"{k}={q_by_article.get(k, 0)}" for k in TOPIC_QUIZ_MIN))
    past_qs = [q for q in qs if q.get("pastStyle") is True]
    past_by_field = Counter(q.get("field") for q in past_qs)
    print(f"  · 기출문제 유형(pastStyle=true): {len(past_qs)}문항 — 분야별 {dict(past_by_field)}")
    if len(past_qs) < 100:
        err(f"기출문제 유형(pastStyle=true) 문항 {len(past_qs)}개 — 100문항 이상 필요")
    for fld in ["theory", "machine", "code", "practical"]:
        if past_by_field.get(fld, 0) < 20:
            err(f"기출문제 유형 문항 부족 — {fld}: {past_by_field.get(fld, 0)}문항 (20문항 이상 필요)")
    print(f"  · 퀴즈 태그: {len(set(q.get('tag') for q in qs))}종")

    # 암기 카드
    fc = json.loads((DATA / "flashcards.json").read_text(encoding="utf-8"))
    cards = fc.get("cards", [])
    tags = set(fc.get("tags", [])) | {c.get("tag") for c in cards}
    print(f"  · 암기 카드: {len(cards)}장 (요구 {MIN_FLASHCARDS}장 이상)")
    if len(cards) < MIN_FLASHCARDS:
        err(f"암기 카드 {len(cards)}장 — {MIN_FLASHCARDS}장 이상 필요")
    cids = set()
    for c in cards:
        cid = c.get("id", "")
        if cid in cids:
            err(f"카드 id 중복: {cid}")
        cids.add(cid)
        if not c.get("front") or not c.get("back"):
            err(f"{cid}: front/back 누락")
        if not c.get("tag"):
            err(f"{cid}: tag 누락")
        if c.get("article") and c.get("article") not in seen:
            err(f"{cid}: article slug 없음 {c.get('article')}")

    return cfg, arts, qs, cards


# ---------------------------------------------------------------------------
# 2. HTML 링크·SEO 검사
# ---------------------------------------------------------------------------
REQUIRED_PAGES = [
    "index.html", "calculator.html", "quiz.html", "flashcards.html", "resources.html",
    "about.html", "privacy.html", "terms.html", "contact.html",
    "sitemap.xml", "robots.txt", "ads.txt", "404.html", ".nojekyll",
]

HREF_RE = re.compile(r'(?:href|src)\s*=\s*"([^"]*)"', re.I)
ID_RE = re.compile(r'\bid="([^"]+)"')


def check_links(cfg):
    base_path = urlsplit(cfg["baseUrl"]).path.rstrip("/")
    html_files = sorted(OUT.rglob("*.html"))
    file_cache = {}
    broken = []
    anchors_checked = 0
    links_checked = 0

    def file_text(p: Path):
        if p not in file_cache:
            file_cache[p] = p.read_text(encoding="utf-8", errors="replace")
        return file_cache[p]

    for p in html_files:
        text = file_text(p)
        for m in HREF_RE.finditer(text):
            href = html.unescape(m.group(1)).strip()
            if not href or href.startswith(("#", "data:", "mailto:", "tel:", "javascript:")):
                continue
            if re.match(r"^(https?:)?//", href, re.I):
                continue
            parts = urlsplit(href)
            path = parts.path
            frag = parts.fragment
            if not path:
                target = p
            elif path.startswith("/"):
                # 사이트 루트 절대 경로는 404.html 에서만 허용 (baseUrl 경로로 시작해야 함)
                if base_path and path.startswith(base_path + "/"):
                    rel = path[len(base_path) + 1:]
                elif path == base_path or path == base_path + "/":
                    rel = ""
                else:
                    broken.append(f"{p.relative_to(OUT)} → 루트 절대경로 {href}")
                    continue
                target = OUT / rel if rel else OUT / "index.html"
                if target.is_dir():
                    target = target / "index.html"
            else:
                target = (p.parent / path).resolve()
            links_checked += 1
            if not target.exists():
                broken.append(f"{p.relative_to(OUT)} → {href} (파일 없음: {target})")
                continue
            if frag and target.suffix == ".html":
                anchors_checked += 1
                if f'id="{frag}"' not in file_text(target) and f"name=\"{frag}\"" not in file_text(target):
                    broken.append(f"{p.relative_to(OUT)} → {href} (앵커 #{frag} 없음)")
    print(f"  · 내부 링크 {links_checked:,}건 / 앵커 {anchors_checked:,}건 검사 → 깨진 링크 {len(broken)}건")
    for b in broken[:40]:
        err("깨진 링크: " + b)
    if len(broken) > 40:
        err(f"… 외 {len(broken) - 40}건")
    return len(html_files), links_checked


def check_seo(cfg):
    base = cfg["baseUrl"].rstrip("/")
    html_files = sorted(OUT.rglob("*.html"))
    bad = 0
    for p in html_files:
        text = p.read_text(encoding="utf-8", errors="replace")
        rel = p.relative_to(OUT).as_posix()
        if 'lang="ko"' not in text:
            err(f"{rel}: html lang=ko 없음"); bad += 1
        if not re.search(r"<title>[^<]+</title>", text):
            err(f"{rel}: title 없음"); bad += 1
        if rel != "404.html":
            if not re.search(r'<meta name="description" content="[^"]+"', text):
                err(f"{rel}: meta description 없음"); bad += 1
            m = re.search(r'<link rel="canonical" href="([^"]+)"', text)
            if not m:
                err(f"{rel}: canonical 없음"); bad += 1
            elif not m.group(1).startswith(base + "/"):
                err(f"{rel}: canonical 이 baseUrl({base})와 불일치: {m.group(1)}"); bad += 1
            # canonical 파일 실제 존재 확인
            if m:
                cpath = urlsplit(m.group(1)).path[len(urlsplit(base).path):]
                target = OUT / cpath.lstrip("/")
                if cpath in ("", "/"):
                    target = OUT / "index.html"
                if not target.exists():
                    err(f"{rel}: canonical 대상 파일 없음: {m.group(1)}"); bad += 1
        if 'property="og:title"' not in text:
            err(f"{rel}: og:title 없음"); bad += 1
        if 'application/ld+json' not in text and rel != "404.html":
            warn(f"{rel}: JSON-LD 없음")

    # sitemap
    sp = OUT / "sitemap.xml"
    if not sp.exists():
        err("sitemap.xml 없음")
    else:
        stext = sp.read_text(encoding="utf-8")
        locs = re.findall(r"<loc>([^<]+)</loc>", stext)
        lastmods = re.findall(r"<lastmod>([^<]+)</lastmod>", stext)
        print(f"  · sitemap URL: {len(locs)}개 (요구 {MIN_SITEMAP_URLS}개 이상)")
        if len(locs) < MIN_SITEMAP_URLS:
            err(f"sitemap URL {len(locs)}개 — {MIN_SITEMAP_URLS}개 이상 필요")
        today = cfg.get("updated", "")
        if today and any(lm != today for lm in lastmods):
            err(f"sitemap lastmod 불일치: {sorted(set(lastmods))} (기대 {today})")
        for loc in locs:
            path = urlsplit(loc).path
            if not loc.startswith(base):
                err(f"sitemap 도메인 불일치: {loc}")
            rel = path[len(urlsplit(base).path):].lstrip("/")
            target = OUT / rel if rel else OUT / "index.html"
            if not target.exists():
                err(f"sitemap URL 대상 없음: {loc}")
        loc_set = set(locs)
        for s in REQUIRED_ARTICLES:
            if f"{base}/articles/{s}.html" not in loc_set:
                err(f"sitemap 에 신규 문서 누락: articles/{s}.html")
        # 모든 indexable html 이 sitemap 에 있는지
        for p in html_files:
            rel = p.relative_to(OUT).as_posix()
            if rel in ("404.html",):
                continue
            if rel not in [path for path in (urlsplit(l).path for l in locs)] and (base + "/" + rel) not in locs:
                if rel != "index.html":
                    warn(f"sitemap 누락: {rel}")

    robots = (OUT / "robots.txt").read_text(encoding="utf-8") if (OUT / "robots.txt").exists() else ""
    if f"Sitemap: {base}/sitemap.xml" not in robots:
        err("robots.txt 에 Sitemap URL 이 없음")
    if not (OUT / "ads.txt").exists():
        err("ads.txt 없음")
    if not (OUT / ".nojekyll").exists():
        err(".nojekyll 없음")

    # 검색엔진 소유확인 메타 태그 (값이 비어 있으면 출력되지 않음)
    gv = (cfg.get("googleSiteVerification") or "").strip()
    nv = (cfg.get("naverSiteVerification") or "").strip()
    if gv:
        for p in html_files:
            rel = p.relative_to(OUT).as_posix()
            if rel == "404.html":
                continue
            if f'<meta name="google-site-verification" content="{gv}">' not in p.read_text(encoding="utf-8", errors="replace"):
                err(f"{rel}: google-site-verification 메타 태그 없음")
    if nv:
        for p in html_files:
            rel = p.relative_to(OUT).as_posix()
            if rel == "404.html":
                continue
            if f'<meta name="naver-site-verification" content="{nv}">' not in p.read_text(encoding="utf-8", errors="replace"):
                err(f"{rel}: naver-site-verification 메타 태그 없음")
    print(f"  · 검색엔진 소유확인: google={'설정됨' if gv else '빈 값(자리만 준비)'} / naver={'설정됨' if nv else '빈 값(자리만 준비)'}")

    # GA4 측정 ID — 비어 있거나 형식이 틀리면 gtag.js 미출력(0건), 유효하면 전 HTML <head>에 삽입
    ga = (cfg.get("gaMeasurementId") or "").strip()
    ga_valid = bool(re.match(r"^G-[A-Z0-9]+$", ga))
    if ga_valid:
        ga_missing = []
        for p in html_files:
            text = p.read_text(encoding="utf-8", errors="replace")
            if f"https://www.googletagmanager.com/gtag/js?id={ga}" not in text or f"gtag('config','{ga}')" not in text:
                ga_missing.append(p.relative_to(OUT).as_posix())
        for rel in ga_missing[:20]:
            err(f"{rel}: GA4 gtag.js 스니펫 누락 (gaMeasurementId={ga})")
        if len(ga_missing) > 20:
            err(f"… 외 {len(ga_missing) - 20}건 GA4 gtag.js 스니펫 누락")
        print(f"  · GA4 측정 ID: 설정됨 ({ga}) — HTML {len(html_files) - len(ga_missing)}/{len(html_files)}개에 gtag.js 삽입")
    else:
        ga_leaked = []
        for p in html_files:
            text = p.read_text(encoding="utf-8", errors="replace")
            if "googletagmanager" in text or "gtag(" in text:
                ga_leaked.append(p.relative_to(OUT).as_posix())
        for rel in ga_leaked[:20]:
            err(f"{rel}: GA 스크립트가 출력됨 — gaMeasurementId={ga!r} (비어 있으면 0건이어야 함)")
        if len(ga_leaked) > 20:
            err(f"… 외 {len(ga_leaked) - 20}건 GA 스크립트 출력")
        print(f"  · GA4 측정 ID: {'형식 오류(' + repr(ga) + ')' if ga else '빈 값(자리만 준비)'} — gtag.js 출력 {len(ga_leaked)}건(기대 0건)")

    check_feed_and_llms(cfg)
    print(f"  · SEO 요소 검사: HTML {len(html_files)}개 (문제 {bad}건)")


def check_feed_and_llms(cfg):
    """feed.xml (XML 문법·항목) 과 llms.txt (AI 검색 안내) 검사."""
    import xml.etree.ElementTree as ET

    base = cfg["baseUrl"].rstrip("/")
    arts = []
    for f in sorted((DATA / "articles").glob("*.json")):
        arts.extend(json.loads(f.read_text(encoding="utf-8")))

    fp = OUT / "feed.xml"
    if not fp.exists():
        err("feed.xml 없음")
    else:
        try:
            root = ET.fromstring(fp.read_text(encoding="utf-8"))
        except Exception as ex:
            err(f"feed.xml XML 문법 오류: {ex}")
            root = None
        if root is not None:
            if root.tag != "rss":
                err(f"feed.xml 루트가 rss 가 아님: {root.tag}")
            chan = root.find("channel")
            if chan is None:
                err("feed.xml channel 없음")
            else:
                for tag in ["title", "link", "description", "language", "lastBuildDate"]:
                    if chan.find(tag) is None or not (chan.find(tag).text or "").strip():
                        err(f"feed.xml channel/{tag} 누락")
                items = chan.findall("item")
                print(f"  · feed.xml: RSS 2.0 · item {len(items)}개 (위키 문서 {len(arts)}편)")
                if len(items) != len(arts):
                    err(f"feed.xml item {len(items)}개 — 위키 문서 {len(arts)}편과 불일치")
                links = {(it.findtext("link") or "").strip() for it in items}
                for a in arts:
                    want = f"{base}/articles/{a['slug']}.html"
                    if want not in links:
                        err(f"feed.xml 누락 문서: {a['slug']}")
                for it in items:
                    if not (it.findtext("title") or "").strip():
                        err("feed.xml item title 비어 있음")
                    if not (it.findtext("pubDate") or "").strip():
                        err("feed.xml item pubDate 비어 있음")
                    if not (it.findtext("guid") or "").strip():
                        err("feed.xml item guid 비어 있음")

    lp = OUT / "llms.txt"
    if not lp.exists():
        err("llms.txt 없음")
    else:
        ltext = lp.read_text(encoding="utf-8")
        if not ltext.startswith("# "):
            err("llms.txt 는 '# 사이트명' 으로 시작해야 함")
        if "\n> " not in ltext:
            err("llms.txt 에 '> ' 요약 줄이 없음")
        for a in arts:
            if f"{base}/articles/{a['slug']}.html" not in ltext:
                err(f"llms.txt 누락 문서: {a['slug']}")
        for key in [f"{base}/", f"{base}/calculator.html", f"{base}/quiz.html", f"{base}/flashcards.html", f"{base}/feed.xml", f"{base}/sitemap.xml", cfg.get("tistoryUrl", "")]:
            if key and key not in ltext:
                err(f"llms.txt 핵심 주소 누락: {key}")
        print(f"  · llms.txt: 문서 {len(arts)}편 링크·핵심 페이지 포함 ({len(ltext):,}자)")


def check_monetization_policy(cfg):
    """AdSense 광고 슬롯 정책 · 공개 문의 이메일 · 커스텀 도메인 CNAME · 운영자/문의 페이지 내용 검사.

    Publisher Policy: publisher 콘텐츠가 없는 화면(퀴즈·암기카드·정책 페이지·404)에는
    광고 슬롯·스크립트가 0건이어야 한다. adsenseClientId 가 설정되면 홈·카테고리·위키 문서·
    계산기·추천 자료(resources.html)에만 스크립트와 슬롯이 들어가고, 금지 페이지에는 어떤 경우에도 들어가지 않는다."""
    aci = (cfg.get("adsenseClientId") or "").strip()
    html_files = sorted(OUT.rglob("*.html"))
    rels = {p.relative_to(OUT).as_posix() for p in html_files}
    allowed_rels = {"index.html", "calculator.html", "resources.html"}
    allowed_rels |= {r for r in rels if re.match(r"^(articles|category)/[a-z0-9-]+\.html$", r)}
    blocked_rels = [r for r in ADS_BLOCKED_PAGES if r in rels]

    if "resources.html" not in rels:
        err("resources.html 누락 — 광고 허용 목록에 포함된 페이지가 빌드되지 않았습니다")

    # 1) 광고 금지 페이지 — 슬롯·스크립트·스니펫 모두 0건
    for rel in blocked_rels:
        text = (OUT / rel).read_text(encoding="utf-8", errors="replace")
        hits = {m: text.count(m) for m in ADS_MARKERS if text.count(m)}
        if hits:
            err(f"{rel}: 광고 슬롯/스크립트가 출력됨 — {hits} (퀴즈·암기카드·정책·404 페이지는 광고 금지)")

    # 2) 허용 목록 밖 페이지에 광고 코드가 새지 않았는지
    for rel in sorted(rels - allowed_rels):
        text = (OUT / rel).read_text(encoding="utf-8", errors="replace")
        if any(k in text for k in ("adsbygoogle", "pagead2.googlesyndication.com", "data-ad-client")):
            err(f"{rel}: 광고 허용 목록 밖 페이지에 AdSense 코드가 포함됨")

    # 3) adsenseClientId 상태별 기대값
    if aci:
        missing = []
        for rel in sorted(allowed_rels):
            text = (OUT / rel).read_text(encoding="utf-8", errors="replace")
            ok = (
                f"pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={aci}" in text
                and f'data-ad-client="{aci}"' in text
                and 'class="adsbygoogle"' in text
                and "adsbygoogle=window.adsbygoogle||[]" in text
            )
            if not ok:
                missing.append(rel)
        for rel in missing[:20]:
            err(f"{rel}: adsenseClientId({aci}) 설정 시 광고 스크립트·슬롯이 삽입되어야 함")
        if len(missing) > 20:
            err(f"… 외 {len(missing) - 20}건 광고 슬롯 누락")
        n_art = sum(1 for r in allowed_rels if r.startswith("articles/"))
        print(f"  · AdSense 정책: 퍼블리셔 ID 설정({aci}) — 허용 {len(allowed_rels) - len(missing)}/{len(allowed_rels)}페이지 삽입(위키 문서 {n_art}편 · 추천 자료 resources.html 포함) / 퀴즈·암기카드·정책·404 {len(blocked_rels)}개 페이지 광고 코드 0건")
    else:
        leaked = []
        for p in html_files:
            text = p.read_text(encoding="utf-8", errors="replace")
            if any(k in text for k in ("adsbygoogle", "pagead2.googlesyndication.com", "data-ad-client")):
                leaked.append(p.relative_to(OUT).as_posix())
        for rel in leaked[:20]:
            err(f"{rel}: adsenseClientId 가 비어 있는데 AdSense 스크립트가 출력됨")
        if len(leaked) > 20:
            err(f"… 외 {len(leaked) - 20}건 AdSense 스크립트 출력")
        n_slot = sum(
            1 for rel in allowed_rels
            if 'class="ad-slot"' in (OUT / rel).read_text(encoding="utf-8", errors="replace")
        )
        print(f"  · AdSense 정책: 퍼블리셔 ID 빈 값 — AdSense 스크립트 0건 / 허용 페이지 {n_slot}/{len(allowed_rels)}개 숨김 슬롯 자리(홈·카테고리·문서·계산기·추천 자료) / 퀴즈·암기카드·정책·404 {len(blocked_rels)}개 페이지 슬롯·스크립트 0건")

    # 4) 공개 문의 이메일 — contactEmail 이 비면 mailto 0건, 값이 있으면 mailto 링크 표시
    ce = (cfg.get("contactEmail") or "").strip()
    contact_path = OUT / "contact.html"
    contact = contact_path.read_text(encoding="utf-8", errors="replace") if contact_path.exists() else ""
    if ce and EMAIL_RE.match(ce):
        if f'href="mailto:{ce}"' not in contact or f">{ce}</a>" not in contact:
            err(f"contact.html: contactEmail({ce}) 이 있는데 mailto 링크가 표시되지 않음")
        else:
            print(f"  · 문의 이메일: 설정됨 ({ce}) — contact.html mailto 링크 확인")
    else:
        if "mailto:" in contact:
            err("contact.html: contactEmail 이 비어 있는데 mailto: 링크가 출력됨")
        print("  · 문의 이메일: 빈 값 — contact.html 에 mailto 없음(공개할 이메일 주소는 사용자 확정 필요)")

    # 5) 승인받지 않은 개인 이메일·계정이 공개 산출물에 하드코딩되지 않았는지
    for needle in PERSONAL_EMAIL_BLOCKLIST:
        hits = []
        for p in sorted(OUT.rglob("*")):
            if p.is_file() and p.suffix in (".html", ".txt", ".xml", ".js", ".json", ".css"):
                if needle in p.read_text(encoding="utf-8", errors="replace"):
                    hits.append(p.relative_to(OUT).as_posix())
        if hits:
            err(f"개인 이메일·계정 하드코딩 금지: '{needle}' 가 docs 에 노출됨 — {hits[:5]}")

    # 6) 커스텀 도메인 CNAME
    cd = normalize_domain(cfg.get("customDomain") or "")
    cp = OUT / "CNAME"
    if cd:
        if not cp.exists():
            err(f"config.customDomain({cd}) 이 설정됐는데 docs/CNAME 이 없음")
        else:
            got = cp.read_text(encoding="utf-8").strip()
            if got != cd:
                err(f"docs/CNAME({got!r}) 이 config.customDomain({cd!r}) 과 불일치")
            else:
                print(f"  · 커스텀 도메인: {cd} — docs/CNAME 일치")
    elif cp.exists():
        got = cp.read_text(encoding="utf-8").strip()
        if not got or "/" in got or " " in got:
            err(f"docs/CNAME 형식 오류: {got!r}")
        else:
            print(f"  · 커스텀 도메인: config.customDomain 빈 값 — 기존 docs/CNAME({got}) 보존됨")
    else:
        print("  · 커스텀 도메인: 미설정 — docs/CNAME 없음 (config.customDomain 값을 넣으면 빌드가 docs/CNAME 생성·보존)")

    # 7) 운영자 소개(about) · 문의 유형·응답 기준(contact) 내용 확인
    about_path = OUT / "about.html"
    about = about_path.read_text(encoding="utf-8", errors="replace") if about_path.exists() else ""
    for needle, label in [
        ("<h2>운영자 소개</h2>", "운영자 소개 섹션"),
        ("루카스의노트", "운영자 닉네임"),
        ("spark-note.tistory.com", "자매 블로그 언급"),
        ("<h2>검수 · 업데이트 정책</h2>", "검수·업데이트 정책 섹션"),
        ("자체 검수", "자체 검수 원칙"),
        ("한국산업인력공단의 실제 기출문제를 무단 복제", "기출 무단 복제 금지 고지"),
    ]:
        if needle not in about:
            err(f"about.html 누락: {label} ({needle})")
    for needle, label in [
        ("<h2>문의 유형별 안내</h2>", "문의 유형별 안내"),
        ("오류 · 오탈자 제보", "문의 유형: 오류·오탈자 제보"),
        ("저작권 · 삭제 요청", "문의 유형: 저작권·삭제 요청"),
        ("제휴 · 광고 문의", "문의 유형: 제휴·광고 문의"),
        ("기능 제안", "문의 유형: 기능 제안"),
        ("<h2>처리 절차 · 응답 기준</h2>", "처리 절차·응답 기준"),
    ]:
        if needle not in contact:
            err(f"contact.html 누락: {label} ({needle})")


def normalize_domain(v):
    v = (v or "").strip()
    if not v:
        return ""
    if "//" in v:
        v = urlsplit(v).netloc or urlsplit(v).path
    return v.split("/")[0].strip().lower()


# ---------------------------------------------------------------------------
# 추천 영상 · 유용한 사이트(resources.html) 검샘
# ---------------------------------------------------------------------------
RESOURCE_REQUIRED_CHANNELS = [
    "주식회사 휴지전력", "아란전기", "전병칠", "배러데이 소현쌤", "주안공구",
    "공구왕황부장", "배운장", "하다보면", "일당백경민씨_현직배관공", "현장탐구소", "직업위키",
]
RESOURCE_REQUIRED_SITES = [
    "Q-net 큐넷", "전기설비기술기준 · 한국전기설비규정(KEC)", "한국전기안전공사 KESCO",
    "국가법령정보센터", "건설근로자공제회", "고용24", "안전보건공단 KOSHA",
]
RESOURCE_REQUIRED_CATS = ["exam", "field", "tools", "fieldlife", "official"]
RESOURCE_NOTICE = "외부 링크 안내 및 본 사이트는 해당 채널과 제휴 관계가 없으며 학습·실무 참고용으로 큐레이션했습니다."
MIN_RESOURCES = 50
MIN_RESOURCE_YOUTUBE = 39
MIN_RESOURCE_SITES = 11


def check_resources(cfg):
    """data/resources.json 과 docs/resources.html 의 구조·링크·고지·필터·SEO·광고 일관성 검샘."""
    rp = DATA / "resources.json"
    if not rp.exists():
        err("data/resources.json 없음")
        return
    try:
        res = json.loads(rp.read_text(encoding="utf-8"))
    except Exception as ex:
        err(f"data/resources.json JSON 문법 오류: {ex}")
        return
    cats = res.get("categories", [])
    items = res.get("items", [])
    cat_ids = [c.get("id") for c in cats]
    for cid in RESOURCE_REQUIRED_CATS:
        if cid not in cat_ids:
            err(f"resources.json 카테고리 누락: {cid}")
    for c in cats:
        for k in ("id", "name", "icon", "desc"):
            if not str(c.get(k, "")).strip():
                err(f"resources.json 카테고리 {c.get('id')} 필드 누락: {k}")
    print(f"  · 추천 자료 데이터: {len(items)}곳 / 카테고리 {len(cats)}개")
    if len(items) < MIN_RESOURCES:
        err(f"resources.json 항목 {len(items)}곳 — {MIN_RESOURCES}곳 이상 필요")
    names = [it.get("name", "") for it in items]
    for nm in RESOURCE_REQUIRED_CHANNELS + RESOURCE_REQUIRED_SITES:
        if nm not in names:
            err(f"resources.json 필수 항목 누락: {nm}")
    yt_n = sum(1 for it in items if it.get("kind") == "youtube")
    site_n = sum(1 for it in items if it.get("kind") == "site")
    if yt_n < MIN_RESOURCE_YOUTUBE:
        err(f"resources.json 유튜브 채널 {yt_n}곳 — {MIN_RESOURCE_YOUTUBE}곳 이상 필요")
    if site_n < MIN_RESOURCE_SITES:
        err(f"resources.json 공식 사이트 {site_n}곳 — {MIN_RESOURCE_SITES}곳 이상 필요")
    print(f"    유튜브 채널 {yt_n}곳 · 공식 사이트 {site_n}곳")
    seen_ids = set()
    for it in items:
        rid = it.get("id", "")
        if not re.match(r"^[a-z0-9][a-z0-9-]*$", rid):
            err(f"resources.json id 형식 오류: {rid!r}")
        if rid in seen_ids:
            err(f"resources.json id 중복: {rid}")
        seen_ids.add(rid)
        for k in ("name", "category", "kind", "url", "displayUrl", "metric", "what", "why", "forWhom", "verified"):
            if not str(it.get(k, "")).strip():
                err(f"resources.json {rid}: 필드 누락 {k}")
        if it.get("category") not in cat_ids:
            err(f"resources.json {rid}: 카테고리 오류 {it.get('category')!r}")
        if it.get("kind") not in ("youtube", "site"):
            err(f"resources.json {rid}: kind 오류 {it.get('kind')!r}")
        tags = it.get("tags", [])
        if not isinstance(tags, list) or len(tags) < 2:
            err(f"resources.json {rid}: 태그 2개 이상 필요")
        for k in ("what", "why", "forWhom"):
            if len(str(it.get(k, "")).strip()) < 14:
                err(f"resources.json {rid}: {k} 설명이 너무 짧음")
        url = str(it.get("url", ""))
        if not url.startswith("https://"):
            err(f"resources.json {rid}: URL 은 https:// 여야 함 — {url}")
        host = urlsplit(url).netloc.lower()
        if it.get("kind") == "youtube":
            if host not in ("www.youtube.com", "youtube.com"):
                err(f"resources.json {rid}: 유튜브 채널인데 호스트가 다름 — {url}")
            if not (urlsplit(url).path.startswith("/@") or urlsplit(url).path.startswith("/channel/")):
                err(f"resources.json {rid}: 유튜브 채널 주소 형식이 아님 — {url}")
        elif host in ("www.youtube.com", "youtube.com"):
            err(f"resources.json {rid}: 공식 사이트인데 YouTube 주소 — {url}")

    page_path = OUT / "resources.html"
    if not page_path.exists():
        err("docs/resources.html 없음")
        return
    text = page_path.read_text(encoding="utf-8", errors="replace")
    plain_text = plain(text)
    if RESOURCE_NOTICE not in plain_text:
        err("resources.html: 외부 링크 안내·제휴 관계 없음 고지 문구 누락")
    if 'id="res-search"' not in text or 'id="res-chips"' not in text or 'id="res-grid"' not in text:
        err("resources.html: 검색 입력창·카테고리 칩·카드 그리드 요소 누락")
    if 'data-res-chip="all"' not in text:
        err("resources.html: 전체 보기 칩(data-res-chip=\"all\") 누락")
    for cid in RESOURCE_REQUIRED_CATS:
        if f'data-res-chip="{cid}"' not in text:
            err(f"resources.html: 카테고리 칩 누락 — {cid}")
    n_cards = len(re.findall(r'<article class="card res-card"', text))
    if n_cards != len(items):
        err(f"resources.html: 카드 {n_cards}개 — resources.json 항목 {len(items)}곳과 불일치")
    for label in ("어떤 곳인가요", "왜 추천하나요", "이런 분께 추천", "바로가기"):
        cnt = text.count(label)
        if cnt < len(items):
            err(f"resources.html: '{label}' 라벨 {cnt}개 — 항목 {len(items)}곳 모두에 필요")
    for it in items:
        rid = it["id"]
        if f'id="res-{rid}"' not in text:
            err(f"resources.html: 카드 앵커 누락 #res-{rid}")
        link_re = re.compile(r'<a\b[^>]*href="' + re.escape(html.escape(it["url"], quote=True)) + r'"[^>]*>')
        m = link_re.search(text)
        if not m:
            err(f"resources.html: 바로가기 링크 누락 — {it['name']} ({it['url']})")
        else:
            tag = m.group(0)
            if 'target="_blank"' not in tag or 'rel="noopener noreferrer"' not in tag:
                err(f"resources.html: 외부 링크에 target=\"_blank\" rel=\"noopener noreferrer\" 누락 — {it['name']}")
        if it["name"] not in plain_text:
            err(f"resources.html: 항목 이름 누락 — {it['name']}")
    n_chip_cards = text.count('<td class="res-t-cat">')
    if n_chip_cards != len(items):
        err(f"resources.html: 전체 목록 표 행 {n_chip_cards}개 — 항목 {len(items)}곳과 불일치")
    # 추천 카드·전체 목록 표의 외부 링크 전수 rel 확인 (사이트 공통 푸터 링크는 제외)
    card_links = re.findall(r'<a class="btn btn-primary res-visit"[^>]*>', text)
    if len(card_links) != len(items):
        err(f"resources.html: 바로가기 버튼 {len(card_links)}개 — 항목 {len(items)}곳과 불일치")
    for tag in card_links:
        if 'target="_blank"' not in tag or 'rel="noopener noreferrer"' not in tag:
            err(f"resources.html: 바로가기 버튼에 target=\"_blank\" rel=\"noopener noreferrer\" 누락 — {tag[:120]}")
            break
    tstart = text.find('<table class="res-table">')
    tend = text.find('</table>', tstart) if tstart != -1 else -1
    if tstart == -1 or tend == -1:
        err("resources.html: 전체 목록 표(res-table) 누락")
    else:
        for tag in re.findall(r'<a\b[^>]*target="_blank"[^>]*>', text[tstart:tend]):
            if 'rel="noopener noreferrer"' not in tag:
                err(f"resources.html: 목록 표의 외부 링크에 rel=\"noopener noreferrer\" 누락 — {tag[:120]}")
                break
    if "%%" in text:
        err("resources.html: 치환되지 않은 자리표시자(%%)가 남아 있음")
    for bad in ("TODO", "미확인", "추측", "lorem ipsum"):
        if bad in text:
            warn(f"resources.html: '{bad}' 문구가 포함되어 있음")
    # 홈·내비·푸터·사이트맵·llms·검색 인덱스 연결 확인
    idx_home = (OUT / "index.html").read_text(encoding="utf-8", errors="replace")
    if 'href="resources.html"' not in idx_home or "추천 자료" not in idx_home:
        err("index.html: 상단 내비게이션/학습 도구에 추천 자료(resources.html) 연결 누락")
    if "추천 영상 · 유용한 사이트" not in idx_home:
        err("index.html: 학습 도구 섹션에 추천 영상·유용한 사이트 카드 누락")
    for p in sorted(OUT.rglob("*.html")):
        rel = p.relative_to(OUT).as_posix()
        if rel in ("resources.html", "404.html"):
            continue
        prefix = "../" * rel.count("/")
        if f'href="{prefix}resources.html"' not in p.read_text(encoding="utf-8", errors="replace"):
            err(f"{rel}: 상단 내비게이션 또는 푸터에 추천 자료 링크 누락")
            break
    sm = (OUT / "sitemap.xml").read_text(encoding="utf-8", errors="replace")
    if f"{cfg['baseUrl'].rstrip('/')}/resources.html" not in sm:
        err("sitemap.xml 에 resources.html 누락")
    llms = (OUT / "llms.txt").read_text(encoding="utf-8", errors="replace") if (OUT / "llms.txt").exists() else ""
    if f"{cfg['baseUrl'].rstrip('/')}/resources.html" not in llms:
        err("llms.txt 에 resources.html 누락")
    for it in items:
        if it["url"] not in llms:
            err(f"llms.txt 에 추천 자료 링크 누락: {it['name']}")
    sidx = (OUT / "assets" / "search-index.js").read_text(encoding="utf-8", errors="replace") if (OUT / "assets" / "search-index.js").exists() else ""
    if '"resources.html"' not in sidx and "resources.html" not in sidx:
        err("검색 인덱스(search-index.js)에 resources.html 누락")
    if "resources.html#res-" not in sidx:
        err("검색 인덱스(search-index.js)에 추천 자료 항목 링크 누락")
    rjs = (OUT / "assets" / "resources.js").read_text(encoding="utf-8", errors="replace") if (OUT / "assets" / "resources.js").exists() else ""
    if not rjs:
        err("docs/assets/resources.js 없음")
    else:
        for needle in ("res-card", "res-search", "data-res-chip", "res-empty"):
            if needle not in rjs:
                err(f"resources.js 에 필터 기능 요소 누락: {needle}")
    if 'src="assets/resources.js' not in text:
        err("resources.html: resources.js 스크립트 연결 누락")
    # 광고 정책: 허용 페이지(resources.html)에 숨김 슬롯 자리가 있고 금지 마커는 없음
    if 'class="ad-slot"' not in text:
        err("resources.html: 광고 허용 페이지인데 광고 슬롯 자리가 없음")
    if "data-ad-client" in text and not (cfg.get("adsenseClientId") or "").strip():
        err("resources.html: adsenseClientId 빈 값인데 광고 코드가 출력됨")
    print(f"  · 추천 자료 페이지(resources.html): 카드 {n_cards}개 · 표 {n_chip_cards}행 · 고지·필터·외부 링크 rel·사이트맵·llms·검색 인덱스 확인")


def check_visual():
    """2차 업그레이드: SVG 다이어그램 · 공유 버튼 · 테마 대응 CSS 검사."""
    diagram_docs = []
    for p in sorted((OUT / "articles").glob("*.html")):
        text = p.read_text(encoding="utf-8", errors="replace")
        if '<figure class="diagram">' in text and "<svg" in text:
            diagram_docs.append(p.stem)
            if "class=\"dg-" not in text and "class='dg-" not in text:
                err(f"{p.name}: SVG 다이어그램에 테마 대응 dg-* 클래스가 없음")
            if '<figcaption>' not in text:
                err(f"{p.name}: 다이어그램 figcaption 없음")
    print(f"  · SVG 다이어그램 포함 문서: {len(diagram_docs)}편 (요구 22종 이상) — {', '.join(diagram_docs)}")
    if len(diagram_docs) < 22:
        err(f"SVG 다이어그램 문서 {len(diagram_docs)}편 — 22종 이상 필요")
    for s in DIAGRAM_SLUGS:
        if s not in diagram_docs:
            err(f"다이어그램 누락 문서: {s}")
    calc = (OUT / "calculator.html").read_text(encoding="utf-8", errors="replace")
    if "<figure class=\"diagram\">" not in calc:
        err("calculator.html 에 전압강하 개념도 SVG 없음")

    share_pages = 0
    for p in sorted((OUT / "articles").glob("*.html")):
        text = p.read_text(encoding="utf-8", errors="replace")
        if 'data-share="copy"' in text and 'data-share="native"' in text and "data-share-bar" in text:
            share_pages += 1
        else:
            err(f"{p.name}: 링크 복사·공유 버튼 없음")
    print(f"  · 링크 복사/공유 버튼 포함 문서: {share_pages}/{len(list((OUT / 'articles').glob('*.html')))}편")
    appjs = (OUT / "assets" / "app.js").read_text(encoding="utf-8", errors="replace")
    for needle in ["initShare", "clipboard", "spark-toast", "data-share"]:
        if needle not in appjs:
            err(f"app.js 에 공유 기능 요소 누락: {needle}")
    css = (OUT / "assets" / "style.css").read_text(encoding="utf-8", errors="replace")
    for needle in [".diagram", ".share-bar", ".toast", "currentColor", "var(--surface)"]:
        if needle not in css:
            err(f"style.css 에 누락: {needle}")
    # 피드 자동 발견 링크
    idx = (OUT / "index.html").read_text(encoding="utf-8", errors="replace")
    if 'type="application/rss+xml"' not in idx or "feed.xml" not in idx:
        err("index.html 에 RSS 피드 alternate 링크 없음")
    if "spark-note.tistory.com" not in idx:
        err("index.html 에 티스토리 자매 블로그 링크 없음")

    # 3차 업그레이드: 퀴즈 오답 노트·점수 공유, 계산기 확장 검사
    quizjs = (OUT / "assets" / "quiz.js").read_text(encoding="utf-8", errors="replace")
    quizhtml = (OUT / "quiz.html").read_text(encoding="utf-8", errors="replace")
    for needle in ["sparkWikiWrongNotes", "btn-clear-wrong", "btn-retry-wrong", "buildShareText", "btn-share-score", "전기기능사 미니 퀴즈", "quiz.html"]:
        if needle not in quizjs and needle not in quizhtml:
            err(f"퀴즈 3차 기능 요소 누락: {needle}")
    if 'id="btn-share-score"' not in quizhtml:
        err("quiz.html 에 점수 공유 버튼(#btn-share-score) 없음")
    if "내 점수 복사하기" not in quizhtml:
        err("quiz.html 에 '내 점수 복사하기' 문구 없음")
    if 'id="btn-wrong"' not in quizhtml or 'id="btn-clear-wrong"' not in quizhtml:
        err("quiz.html 에 오답 노트 버튼(#btn-wrong/#btn-clear-wrong) 없음")
    calc_html = (OUT / "calculator.html").read_text(encoding="utf-8", errors="replace")
    calc_js = (OUT / "assets" / "calculator.js").read_text(encoding="utf-8", errors="replace")
    n_tabs = len(re.findall(r'class="calc-tab(?:\s|")', calc_html))
    n_panels = len(re.findall(r'class="calc-panel"', calc_html))
    print(f"  · 계산기 탭 {n_tabs}개 / 패널 {n_panels}개 (요구 {MIN_CALC_TABS}종 이상)")
    if n_tabs < MIN_CALC_TABS or n_panels < MIN_CALC_TABS:
        err(f"계산기 탭/패널 {n_tabs}/{n_panels} — {MIN_CALC_TABS}종 이상 필요")
    for pid in ["motor", "lighting", "breaker", "conduit"]:
        if f'id="{pid}" data-panel="{pid}"' not in calc_html:
            err(f"calculator.html 에 신규 계산기 패널 누락: {pid}")
    for needle in ["calcMotor", "calcLight", "motor-result", "light-result", "iVfd", "totalFlux",
                   "calcBreaker", "calcConduit", "breaker-result", "conduit-result",
                   "BREAKER_RATINGS", "WIRE_AMP", "CONDUIT_TABLE", "CONDUIT_WIRE_OD"]:
        if needle not in calc_js:
            err(f"calculator.js 에 계산기 로직 누락: {needle}")
    for needle in ['id="breaker-calc"', 'id="breaker-example"', 'id="conduit-calc"', 'id="conduit-example"', 'id="breaker-phase"', 'id="conduit-size"']:
        if needle not in calc_html:
            err(f"calculator.html 에 신규 계산기 입력 요소 누락: {needle}")

    # 5차 업그레이드: 계산기 3종 신설(#power-cost · #awg · #resistor) 검사
    for pid in ["power-cost", "awg", "resistor"]:
        if f'id="{pid}" data-panel="{pid}"' not in calc_html:
            err(f"calculator.html 에 5차 신규 계산기 패널 누락: {pid}")
    for needle in ["calcPowerCost", "calcAwg", "calcResistor", "AWG_TABLE", "SQ_TABLE", "RES_DIGIT", "RES_MULT", "RES_TOL", "fmtOhm", "syncResistorBands"]:
        if needle not in calc_js:
            err(f"calculator.js 에 5차 계산기 로직 누락: {needle}")
    for needle in ['id="pc-calc"', 'id="pc-example"', 'id="pc-watt"', 'id="pc-hours"', 'id="pc-rate"', 'id="pc-result"',
                   'id="awg-calc"', 'id="awg-example"', 'id="awg-dir"', 'id="awg-value"', 'id="awg-mat"', 'id="awg-result"',
                   'id="res-calc"', 'id="res-example"', 'id="res-bands"', 'id="res-b1"', 'id="res-b2"', 'id="res-b3"', 'id="res-mult"', 'id="res-tol"', 'id="res-result"']:
        if needle not in calc_html:
            err(f"calculator.html 에 5차 신규 계산기 입력 요소 누락: {needle}")

    # 4차 업그레이드: 기출문제 유형 퀴즈 · CBT 타이머 · 배지 · 홈 강조
    for needle in ["pastStyle", "past-cbt", "past-subject", "past-rand", "data-quiz-tab", "quiz-tab-past",
                   "btn-next-timed", "btn-submit-timed", "startTimer", "submitTimed", "기출문제 유형",
                   "기출 빈출", "자체 제작한 연습 문항", "출제 포인트"]:
        if needle not in quizjs and needle not in quizhtml:
            err(f"퀴즈 4차 기능 요소 누락: {needle}")
    for needle in ['id="btn-share-score"', 'id="btn-wrong"', 'id="btn-clear-wrong"', 'id="quiz-timer-min"',
                   'id="q-timer"', 'id="setup-past"', 'id="setup-general"', 'id="past-quiz-hero"',
                   'data-quiz-start="past-cbt"', 'data-quiz-subject="theory"', 'data-quiz-subject="machine"',
                   'data-quiz-subject="code"', 'class="past-disclaimer"', 'id="btn-next-timed"', 'id="btn-submit-timed"']:
        if needle not in quizhtml:
            err(f"quiz.html 에 기출 유형·타이머 요소 누락: {needle}")
    idx_home = (OUT / "index.html").read_text(encoding="utf-8", errors="replace")
    for needle in ['id="past-quiz-cta"', 'href="quiz.html#past"', 'href="quiz.html#cbt"',
                   "CBT 기출 유형", "기출문제 유형 퀴즈", "기출문제 퀴즈 바로 풀기",
                   "자체 제작한 연습 문항", "card-feature", "quiz.html#past"]:
        if needle not in idx_home:
            err(f"index.html 에 기출문제 유형 퀴즈 노출 요소 누락: {needle}")
    if "기출 퀴즈" not in idx_home:
        err("index.html 상단 내비게이션에 '기출 퀴즈' 없음")

    # 5차 업그레이드: 실전 60문항 CBT 풀 모의고사 검사
    for needle in ["full-cbt", "FULL_CBT_TOTAL", "FULL_CBT_PASS", "buildFullCbtList", "result-full-summary",
                   "과목별 정답률 요약", "60문항", "60분", "36/60", "60점(36/60) 이상 합격! 🎉", "아쉬워요, 복습 추천", "실전 60문항 CBT 풀 모의고사"]:
        if needle not in quizjs and needle not in quizhtml:
            err(f"퀴즈 5차 기능 요소 누락: {needle}")
    for needle in ['id="full-cbt-start"', 'data-quiz-start="full-cbt"', 'data-quiz-timer="60"', 'id="mode-full-cbt"',
                   'id="result-full-summary"', 'id="full"', '실전 60문항 CBT 풀 모의고사', '60점(36/60) 이상 합격', '과목별 정답률 요약 바']:
        if needle not in quizhtml:
            err(f"quiz.html 에 실전 60문항 CBT 요소 누락: {needle}")
    for needle in ['id="full-cbt-cta"', 'href="quiz.html#full"', '실전 60문항 CBT 모의고사', '60점(36/60) 이상이면 합격', '실전 60문항 CBT 풀 모의고사']:
        if needle not in idx_home:
            err(f"index.html 에 실전 60문항 CBT 노출 요소 누락: {needle}")


# ---------------------------------------------------------------------------
# 3. JS 구문 검사
# ---------------------------------------------------------------------------
def check_js():
    js_files = sorted((OUT / "assets").glob("*.js"))
    node = shutil.which("node")
    ok = 0
    parsed = 0
    inline_scripts = []

    # 인라인 스크립트 수집
    for p in sorted(OUT.rglob("*.html")):
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"<script([^>]*)>(.*?)</script>", text, re.S | re.I):
            attrs, code = m.group(1), m.group(2)
            if "src=" in attrs:
                continue
            if re.search(r'type="application/(ld\+)?json"', attrs):
                # JSON-LD / JSON 데이터는 json 파서로 검사
                try:
                    json.loads(code)
                except Exception as ex:
                    err(f"JSON 스크립트 오류 ({p.relative_to(OUT)}): {ex}")
                continue
            if code.strip():
                inline_scripts.append((str(p.relative_to(OUT)), code))

    if node:
        for f in js_files:
            r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
            if r.returncode != 0:
                err(f"node --check 실패 {f.name}: {r.stderr.strip()[:300]}")
            else:
                ok += 1
        for name, code in inline_scripts:
            r = subprocess.run(["node", "--check", "-"], input=code, capture_output=True, text=True)
            if r.returncode != 0:
                err(f"인라인 스크립트 오류 ({name}): {r.stderr.strip()[:300]}")
            else:
                parsed += 1
        print(f"  · JS 구문 검사: node --check — 파일 {ok}/{len(js_files)}, 인라인 {parsed}/{len(inline_scripts)} 통과")
        return

    try:
        import esprima  # type: ignore
    except Exception:
        warn("node 와 esprima 모두 없어 JS 구문 검사를 건너뜀")
        return

    for f in js_files:
        try:
            esprima.parseScript(f.read_text(encoding="utf-8"))
            ok += 1
        except Exception as ex:
            err(f"JS 구문 오류 {f.name}: {ex}")
    for name, code in inline_scripts:
        try:
            esprima.parseScript(code)
            parsed += 1
        except Exception as ex:
            err(f"인라인 스크립트 구문 오류 ({name}): {ex}")
    print(f"  · JS 구문 검사: node 없음 → esprima 파서 — 파일 {ok}/{len(js_files)}, 인라인 {parsed}/{len(inline_scripts)} 통과")


# ---------------------------------------------------------------------------
# 4. HTML 태그 균형 검사 (주요 블록 태그)
# ---------------------------------------------------------------------------
BALANCE_TAGS = ["div", "section", "article", "aside", "table", "thead", "tbody", "tr", "td", "th", "ul", "ol", "details", "summary", "header", "footer", "nav", "main", "button", "select", "style", "script", "h2", "h3"]


def check_html_balance():
    issues = 0
    for p in sorted(OUT.rglob("*.html")):
        text = p.read_text(encoding="utf-8", errors="replace")
        # script / style 내부는 제외
        cleaned = re.sub(r"<script\b[^>]*>.*?</script>", "<script></script>", text, flags=re.S | re.I)
        cleaned = re.sub(r"<style\b[^>]*>.*?</style>", "<style></style>", cleaned, flags=re.S | re.I)
        for tag in BALANCE_TAGS:
            opens = len(re.findall(rf"<{tag}(?=[\s>])", cleaned, flags=re.I))
            closes = len(re.findall(rf"</{tag}>", cleaned, flags=re.I))
            if opens != closes:
                err(f"태그 불균형 {p.relative_to(OUT)}: <{tag}> {opens} vs </{tag}> {closes}")
                issues += 1
    print(f"  · HTML 태그 균형 검사: 문제 {issues}건")


# ---------------------------------------------------------------------------
# 7-2. 방문자 카운터 (?stats=1 소유자 전용 배지 · Abacus) 검사
# ---------------------------------------------------------------------------
def check_visitor_counter():
    js_path = OUT / "assets" / "visitor-counter.js"
    if not js_path.exists():
        err("docs/assets/visitor-counter.js 없음")
        return
    js = js_path.read_text(encoding="utf-8", errors="replace")
    for needle in ["spark-wiki-johan1117", "abacus.jasoncameron.dev", "sw_vc_day_v1", "sw_vc_show",
                   "nocount", "stats", "AbortController", "no-store", "toLocaleString",
                   "자체 참고 집계", "GA4", "localhost", "127.0.0.1", "file:"]:
        if needle not in js:
            err(f"visitor-counter.js 에 요소 누락: {needle}")
    if "huh1004as" in js or "@gmail.com" in js or "@naver.com" in js:
        err("visitor-counter.js 에 개인 이메일/PII 로 보이는 문자열이 있음")
    css = (OUT / "assets" / "style.css").read_text(encoding="utf-8", errors="replace")
    for needle in [".vc-badge", ".vc-main", ".vc-sub", ".vc-close", "var(--surface)", "var(--muted)"]:
        if needle not in css:
            err(f"style.css 에 방문자 배지 스타일 누락: {needle}")
    pages = 0
    missing = []
    for p in sorted(OUT.rglob("*.html")):
        rel = p.relative_to(OUT).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        if rel == "404.html":
            if "visitor-counter.js" in text:
                err("404.html 에 방문자 카운터 스크립트가 포함되어 있음(의도적 제외)")
            continue
        prefix = "../" * rel.count("/")
        if f'src="{prefix}assets/visitor-counter.js' not in text:
            missing.append(rel)
        else:
            pages += 1
    if missing:
        err(f"방문자 카운터 스크립트 누락 페이지 {len(missing)}개: {', '.join(missing[:5])}")
    print(f"  · 방문자 카운터: visitor-counter.js · 전 페이지 {pages}개 로드(404 제외) · ?stats=1 소유자 전용 배지 · ?stats=0 숨김")


def main():
    print("🔍 스파크 위키 검증 시작")
    if not OUT.exists() or not (OUT / "index.html").exists():
        print("❌ docs/ 에 빌드 결과가 없습니다. 먼저 python3 scripts/build.py 를 실행하세요.")
        sys.exit(1)

    print("[1] 데이터(JSON) 검사")
    cfg, arts, qs, cards = check_data()

    print("[2] 정적 HTML 페이지 존재 확인")
    for r in REQUIRED_PAGES:
        if not (OUT / r).exists():
            err(f"필수 파일 없음: docs/{r}")
    for a in arts:
        if not (OUT / "articles" / f"{a['slug']}.html").exists():
            err(f"위키 문서 페이지 없음: articles/{a['slug']}.html")
    for ck in ["theory", "machines", "practical", "field"]:
        if not (OUT / "category" / f"{ck}.html").exists():
            err(f"카테고리 페이지 없음: category/{ck}.html")
    n_pages = len(list(OUT.rglob("*.html")))
    print(f"  · docs/ HTML 페이지 총 {n_pages}개 (404 포함)")

    print("[3] 내부 링크·앵커 검사")
    check_links(cfg)

    print("[4] SEO·sitemap·robots·ads.txt 검사")
    check_seo(cfg)

    print("[4-1] AdSense 광고 슬롯 정책 · 문의 이메일 · CNAME 검사")
    check_monetization_policy(cfg)

    print("[5] JS 구문 검사")
    check_js()

    print("[6] HTML 태그 균형 검사")
    check_html_balance()

    print("[7] 2차 업그레이드(다이어그램·공유·피드) 검사")
    check_visual()

    print("[7-1] 추천 영상·유용한 사이트(resources.html) 검사")
    check_resources(cfg)

    print("[7-2] 방문자 카운터(?stats=1) 검사")
    check_visitor_counter()

    print("\n" + "=" * 60)
    if warnings:
        print(f"⚠️  경고 {len(warnings)}건")
        for w in warnings[:30]:
            print("   - " + w)
    if errors:
        print(f"❌ 검증 실패 — 오류 {len(errors)}건")
        for x in errors[:60]:
            print("   - " + x)
        if len(errors) > 60:
            print(f"   … 외 {len(errors) - 60}건")
        sys.exit(1)
    print("✅ 검증 통과 — JSON·링크·SEO·JS·태그 모두 문제 없음 (오류 0건)")


if __name__ == "__main__":
    main()
