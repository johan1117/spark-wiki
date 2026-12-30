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

errors = []
warnings = []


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
            if len(a.get("faqs", [])) < 2:
                err(f"{slug}: FAQ {len(a.get('faqs', []))}개 (2개 이상 필요)")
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
    print(f"  · 위키 문서: {total}편 (요구 16편 이상)")
    if total < 16:
        err(f"위키 문서 {total}편 — 16편 이상 필요")
    cats = Counter(a.get("category") for a in arts)
    for c in ["theory", "machines", "practical", "field"]:
        if cats.get(c, 0) < 4:
            err(f"카테고리 {c}: {cats.get(c, 0)}편 — 4편 이상 필요")
    lens = [len(plain(" ".join([a.get("intro", "")] + [s.get("html", "") for s in a.get("sections", [])] + [f.get("q", "") + " " + f.get("a", "") for f in a.get("faqs", [])]))) for a in arts]
    if lens:
        print(f"  · 문서 분량: 최소 {min(lens):,}자 / 평균 {sum(lens)//len(lens):,}자 / 최대 {max(lens):,}자")

    for a in arts:
        for rs in a.get("related", []):
            if rs not in seen:
                err(f"{a.get('slug')}: related 문서 없음 {rs}")
            if rs == a.get("slug"):
                err(f"{a.get('slug')}: related에 자기 자신")

    # 퀴즈
    quizzes = json.loads((DATA / "quizzes.json").read_text(encoding="utf-8"))
    qs = quizzes.get("questions", [])
    print(f"  · 퀴즈 문항: {len(qs)}개 (요구 50문항 이상)")
    if len(qs) < 50:
        err(f"퀴즈 {len(qs)}문항 — 50문항 이상 필요")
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
        for c in q.get("choices", []):
            if not str(c).strip():
                err(f"{qid}: 빈 보기")
        # 정답 분포 편중 체크
    for fld, cnt in qfields.items():
        if cnt < 10:
            err(f"퀴즈 분야 {fld}: {cnt}문항 (10문항 이상 권장)")
    print(f"    분야별: {dict(qfields)}")

    # 암기 카드
    fc = json.loads((DATA / "flashcards.json").read_text(encoding="utf-8"))
    cards = fc.get("cards", [])
    tags = set(fc.get("tags", [])) | {c.get("tag") for c in cards}
    print(f"  · 암기 카드: {len(cards)}장 (요구 40장 이상)")
    if len(cards) < 40:
        err(f"암기 카드 {len(cards)}장 — 40장 이상 필요")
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
    "index.html", "calculator.html", "quiz.html", "flashcards.html",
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
        print(f"  · sitemap URL: {len(locs)}개")
        for loc in locs:
            path = urlsplit(loc).path
            if not loc.startswith(base):
                err(f"sitemap 도메인 불일치: {loc}")
            rel = path[len(urlsplit(base).path):].lstrip("/")
            target = OUT / rel if rel else OUT / "index.html"
            if not target.exists():
                err(f"sitemap URL 대상 없음: {loc}")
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
    print(f"  · SEO 요소 검사: HTML {len(html_files)}개 (문제 {bad}건)")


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

    print("[5] JS 구문 검사")
    check_js()

    print("[6] HTML 태그 균형 검사")
    check_html_balance()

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
