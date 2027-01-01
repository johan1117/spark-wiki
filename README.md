# ⚡ 스파크 위키 (Spark Wiki)

> 전기기능사 · 반도체 현장 전기공 **A to Z 백과사전 & 학습 도구**
> 배포 주소: **https://johan1117.github.io/spark-wiki/**

전기기능사 필기·실기와 반도체 현장 전기공 기초를 정리한 **프레임워크 없는 순수 정적 멀티페이지 HTML 사이트**입니다.
위키 문서 **64편**(4개 카테고리 theory 15 · machines 17 · practical 15 · field 17) · 전기 공식 계산기 **12종** · 기출문제 유형 퀴즈 **320문항**(분야별 80, `pastStyle=true` 기출문제 유형 288문항, **실전 60문항 CBT 풀 모의고사(60분·36문항 합격)**, CBT 타이머 모의고사) · 암기 카드 **271장**(34분야) · 추천 영상·유용한 사이트 **50곳**(유튜브 39 · 공식 사이트 11) · 정책 페이지 4종을 포함하며, 인라인 SVG 다이어그램 **23편**·기출문제 유형 퀴즈 강조 배너·실전 60문항 CBT·타이머 모의고사·링크 복사/공유 버튼·오답 노트·점수 공유 버튼·`feed.xml`(RSS 2.0)·`llms.txt`(AI 검색용)·`sitemap.xml`(77 URL)·`robots.txt`·`canonical`·JSON-LD를 갖추고 있습니다.

### 추천 영상 · 유용한 사이트 페이지 신설·50곳 확장(2027-01-02)
- **`resources.html` 신설·확장** — 전기기능사 이론·실기 강의 11곳(전병칠·배러데이 소현쌤·한국전기TV·대한전기학원 + 폴리텍전준옥·전기 레시피 | 권원장·안녕하쌤·몽키의 전기기능사·모아 전기TV·배울학·한솔아카데미), 전기 실무·전력/설비 9곳(주식회사 휴지전력·아란전기 + 이디라 TV·김세용 발송배전·전기혁명·하은전기공사·나는 전공이다·전기안전관리자(전기과장)·폴라베어 전실장), 공구·장비 리뷰 8곳(주안공구·공구왕황부장 + 공구히어로TV·공구브라더스·TOOL PLAYER·툴킹·공구남자·다사와공구), 현장 일기·취업/단가 11곳(배운장·하다보면·일당백경민씨_현직배관공·현장탐구소·직업위키 + 현싸장·전기쟁이·태국부인 셔터맨·건설TV·청년일꾼 일꾼킴·강남백수형), 공식 사이트 11곳(Q-net·KEC·KESCO·국가법령정보센터·건설근로자공제회·고용24·안전보건공단 + 한국전기기술인협회 KEEA·안전보건교육포털(KOSHA)·국세청 홈택스·전력거래소 KPX) — **직접 확인한 50곳**을 카테고리 칩 필터·검색창으로 골라 보는 큐레이션 페이지. 기존 20곳은 100% 그대로 두고 30곳을 추가
- 신규 항목은 모두 YouTube 채널 페이지(채널명·핸들·구독자·영상 수·소개)와 공식 사이트 접속으로 확인했고, 50개 URL 전수 `curl` HTTP 200 확인 · `verified: "2027-01-02"`
- 데이터 분리 관리 — `data/resources.json`(카테고리 5개·항목 50곳: 이름·태그·URL·구독자/운영 정보·어떤 곳인가요/왜 추천하나요/이런 분께 추천·확인일)만 수정하면 카드·전체 목록 표·JSON-LD·검색 인덱스·llms.txt가 자동 갱신됩니다
- 상단에 외부 링크 안내 및 제휴 관계 없음 고지 — “외부 링크 안내 및 본 사이트는 해당 채널과 제휴 관계가 없으며 학습·실무 참고용으로 큐레이션했습니다.”
- 상단 내비 `추천 자료` · 홈 학습 도구 카드(총 50곳) · About 사이트 구성(유튜브 39·공식 사이트 11·총 50) · 푸터 · `sitemap.xml`(77 URL) · `llms.txt` · `search-index.js`(480건, `resource` 타입) · 404 페이지에 연결
- 광고 정책 — `resources.html`은 큐레이션 해설 텍스트가 충분한 콘텐츠 페이지로 보고 광고 허용 목록에 추가(허용 71페이지: 홈·카테고리·위키 문서·계산기·추천 자료). `validate.py`의 `allowed_rels`·`ads_allowed_for`를 일치시켜 검증
- 검증 — `validate.py`의 `check_resources()`(데이터 스키마·`MIN_RESOURCES=50`·`MIN_RESOURCE_YOUTUBE=39`·`MIN_RESOURCE_SITES=11`·카드 50개·3종 설명 라벨·고지·외부 링크 `rel="noopener noreferrer"`·필터 요소·표 50행·사이트맵/llms/검색 인덱스 연결·광고 슬롯 자리 확인) · jsdom 기능 테스트 30/30 통과


### 5차 초대업그레이드(2027-01-02) 요약
- 롱테일 위키 **20편 추가(44 → 64편)**: 기초이론·계산 5편(`kirchhoff-thevenin`·`rlc-resonance`·`electrostatics-capacitor`·`magnetic-induction-lenz`·`harmonic-distortion-thd`), 기기·제어·신재생 5편(`dc-motor-basics`·`synchronous-generator`·`servo-stepper-motor`·`solar-pv-basics`·`ev-charger-electrical`), 실기·시공·측정 5편(`relay-timer-pinout`·`practical-drawing-reading`·`cable-sizing-iec`·`thermal-imaging-inspection`·`ground-fault-troubleshooting`), 반도체 팹·현장·취업 5편(`cleanroom-class-hvac`·`semiconductor-fab-utility`·`electric-blueprint-symbols`·`electrician-salary-career`·`electrical-cert-roadmap`) — 신규 20편 각 5,045~6,826자(본문 6~7섹션·FAQ 5개·표·예제·내부링크)
- **실전 60문항 CBT 풀 모의고사(`quiz.html#full`)**: 실제 전기기능사 필기 형식 — 4개 분야 각 15문항 총 60문항 · 60분 타이머 · 60점(36/60) 이상 합격 판정(`60점(36/60) 이상 합격! 🎉` / `아쉬워요, 복습 추천 (X/60)`) · 과목별 정답률 요약 바 · 점수 공유 연동. 홈(`#full-cbt-cta`·학습 도구 첫 카드)·퀴즈 상단 배너·모드 목록(`#mode-full-cbt`)에 강조 노출, `quiz.html#full`·`?mode=full` 진입 지원
- **퀴즈 200 → 320문항**(4분야 각 80문항, 신규 20편 관련 120문항·해설 포함, `pastStyle=true` 288문항, 태그 58종) — 기존 200문항 ID·내용 보존
- **암기 카드 147 → 271장**(신규 124장, 19개 태그 신설: 키르히호프·테브난 / RLC·공진 / 정전기·콘덴서 / 전자유도·인덕턴스 / 고조파·THD / 직류기 / 동기기 / 서보·스텝모터 / 태양광·PV / EV 충전 / 전선·AWG / 누전·고장탐지 / 클린룸·공조 / 팹 유틸리티 / 도면·기호 / 릴레이 핀배열 / 실기도면·시공 / 열화상·점검 / 커리어·자격증)
- **계산기 9 → 12종**: ⑩ 전력량·예상 전기요금 계산기(`#power-cost`), ⑪ 전선 규격 SQ↔AWG·도체 저항 환산기(`#awg`), ⑫ 저항 색띠 4·5밴드 인터랙티브 판독기(`#resistor`)
- **인라인 SVG 다이어그램 8종 추가(15 → 23편)**: 테브난 등가회로(`kirchhoff-thevenin`), RLC 공진 곡선(`rlc-resonance`), 기본파+3고조파 합성파형(`harmonic-distortion-thd`), 8핀·11핀 릴레이 핀배열(`relay-timer-pinout`), 태양광 PV 계통연계 블록도(`solar-pv-basics`), EV 충전기 분전반 구성도(`ev-charger-electrical`), 클린룸·유틸리티 전력 계통도(`cleanroom-class-hvac`), 자격증 로드맵(`electrical-cert-roadmap`) — CSS 변수·`dg-*` 클래스로 다크/라이트 모드 대응
- **SEO·검증**: sitemap 77 URL · feed.xml item 64개 · llms.txt 위키 64편+실전 60문항 CBT+계산기 12종+추천 자료 20곳 안내 · 검색 인덱스 450건 · 본문 총 348,529자(평균 5,445자) · GA4 `G-XS0N02CJ72`·`googleSiteVerification` 보존 · `validate.py` 오류 0건 · `node --check` 파일 8/8·인라인 156/156 통과 · jsdom 기능 테스트(추천 자료 28/28) 통과

### 4차 업그레이드(2027-01-02) 요약
- 롱테일 위키 **10편 추가(34 → 44편)**: `voltage-drop-calc`(전압강하 계산 공식·허용 기준), `short-circuit-current`(단락전류·차단용량과 차단기 선정), `inverter-vfd-basics`(인버터 VFD 원리·속도제어·파라미터), `ups-battery-system`(UPS·축전지 설비와 팹 정전 대응), `esd-cleanroom-grounding`(반도체 클린룸 ESD·등전위 본딩), `surge-arrester-lightning`(SPD·피뢰설비와 KEC 기준), `conduit-fill-bending`(전선관 점유율·노멀 벤딩·새들), `panel-wiring-ferrule`(제어반 판넬 결선·페룰·넘버링), `electric-exam-past-trends`(출제 경향·과목별 빈출 키워드), `electric-safety-legal-terms`(전기안전관리법·산업안전보건법 핵심 용어) — 신규 10편 각 5,300~6,800자(본문 6섹션·FAQ 4개·표·예제·내부링크)
- 인라인 **SVG 다이어그램 4종 추가(11 → 15편)**: 인버터(VFD) 블록도(`inverter-vfd-basics`), 온라인 이중변환 UPS 구조도(`ups-battery-system`), SPD 서지 보호 경로도(`surge-arrester-lightning`), 전선관 점유율 단면 개념도(`conduit-fill-bending`) — CSS 변수·`dg-*` 클래스로 다크/라이트 모드 대응
- **계산기 7 → 9종**: ⑧ 차단기 정격·전선 굵기 참고 계산기(`#breaker` — 단상/3상, kW, 역률, 연속부하 여유율 125%, 표준 정격·B1 30℃ 허용전류표 기반 협조 확인), ⑨ 전선관 점유율·추천 관경 계산기(`#conduit` — HFIX 외경 참고값·가닥수·CD/HI-VE/후강 내경표·KEC 1/3 기준)
- **퀴즈 156 → 200문항**(4분야 각 50문항, 신규 10편 관련 44문항·해설 포함) — 모든 문항에 `pastStyle`(기출문제 유형)과 `tag`(출제 포인트) 부여(기출문제 유형 174문항)
- **기출문제 유형 퀴즈 · CBT 타이머 모의고사**: 홈 히어로 최상단 `CBT 기출 유형 · 빈출 집중` CTA 배너·학습 도구 첫 카드·상단 내비 `기출 퀴즈`로 노출, `quiz.html#past`/`#cbt` 해시 진입, 기출 탭(과목별 전기이론·전기기기·전기설비 세트 10문항 + 통합 CBT 20문항 15분 + 랜덤 10문항)과 일반 탭 분리. 문제 상단 `[기출 빈출]`·과목·`출제 포인트` 배지, 제한시간 카운트다운(10/15/20분)·종료 시 자동 제출·즉시 채점·미응답 오답 처리·오답 해설·기존 `#btn-share-score` 공유 연동. 실제 기출 복제가 아닌 자체 제작 연습 문항임을 홈·퀴즈·안내에 명시
- **암기 카드 107 → 147장**(신규 5분야 × 8장: 전압강하·단락 / 인버터·UPS / ESD·SPD / 배관·판넬 / 시험·법규, 총 15분야)
- **SEO·검증**: sitemap 56 URL · feed.xml item 44개 · llms.txt 위키 44편+도구 안내 · 검색 인덱스 288건 · GA4 `G-XS0N02CJ72`·`googleSiteVerification` 보존 · `validate.py` 오류 0건 · jsdom 기능 테스트 97/97 통과

### 3차 업그레이드(2026-12-31) 요약
- 롱테일 위키 **8편 추가(26 → 34편)**: `electrician-exam-roadmap`(필기·실기 합격 로드맵·독학 공부법), `substation-basics`(수변전 설비 기초), `motor-starting-methods`(전동기 기동 방식 비교), `insulation-ground-testing`(절연저항계·접지저항계 측정법과 KEC 판정), `lighting-illuminance`(조명·조도 계산), `power-factor-capacitor`(역률 개선·콘덴서 용량), `protective-relays`(보호계전기·차단기 용어), `semiconductor-fab-safety-2`(반도체 현장 고압·분전반 작업 안전) — 신규 8편 각 4,700~6,200자
- 인라인 **SVG 다이어그램 4종 추가(7 → 11편)**: 수변전 단선결선도(`substation-basics`), 기동 방식별 기동전류 비교(`motor-starting-methods`), 절연저항 측정 회로(`insulation-ground-testing`), 역률 개선 전력 삼각형(`power-factor-capacitor`)
- **퀴즈 112 → 156문항** (신규 8개 주제에서 각 5~6문항 추가, 분야별 39문항), 결과 화면에 **“내 점수 복사하기 (스레드·카페 공유)”** 버튼 + 토스트(예: `전기기능사 미니 퀴즈 9/10 맞았어요 ⚡ ... 도전해 보기 → …/quiz.html`), 오답 노트(자동 저장·오답 다시 풀기·비우기) 유지
- **계산기 5 → 7종**: ⑥ 전동기 정격전류·기동전류 계산기(DOL·Y-Δ·직렬 리액터·VFD 비교), ⑦ 조도·등기구 수 계산기(N = E×A÷(F×U×M), 설치 후 평균 조도)
- **SEO**: sitemap 46 URL · feed.xml item 34개 · llms.txt 위키 34편 목록 자동 갱신, GA4 `G-XS0N02CJ72`·`googleSiteVerification` 보존

### 2차 업그레이드(2026-12-31) 요약
- 롱테일 위키 **10편 추가**: `formula-cheat-30`, `three-phase-power`, `wire-ampacity-breaker`, `resistor-color-code`, `practical-mistakes-top10`, `multimeter-clamp-guide`, `plc-basics`, `fab-electrician-prep`, `electric-interview-qa`, `electrical-units-prefixes` (각 편 본문 4,700~6,600자, 표·공식·FAQ 4개·내부 교차링크)
- 인라인 **SVG 다이어그램 7종**: 옴의 법칙 삼각형(`ohm-law`), 직렬·병렬 회로(`circuit-connection`), Y-Δ 결선(`three-phase-power`), 교류 전력 삼각형 P/Q/S(`ac-circuit`), 자기유지+인터록 시퀀스(`sequence-control`), KEC 전선 색상 바(`wire-color-code`), 전압강하 개념도(`wire-ampacity-breaker`, `calculator.html`) — CSS 변수·`currentColor` 기반으로 다크 모드에서도 동일하게 선명
- 위키 문서 상·하단 **링크 복사 / 공유하기** 버튼 + 토스트 피드백(`app.js`의 `initShare`, Web Share API 미지원 시 링크 복사 대체)
- **퀴즈 56 → 112문항**, **암기 카드 56 → 107장** (단위·접두어 / 저항·색띠 / 전선·차단기 / PLC·반도체 분야 신설)
- **SEO**: `docs/feed.xml`(RSS 2.0, 위키 26편 전체) · `docs/llms.txt` · `config.json`의 `googleSiteVerification` / `naverSiteVerification` 메타 태그 자동 삽입 · sitemap 38 URL·`lastmod 2026-12-31` · 티스토리 `spark-note.tistory.com` 자매 블로그 백링크(푸터 + 홈 카드)

---

## 폴더 구조

```
spark-wiki/
├── config.json              # 사이트 이름·baseUrl·GA4 측정 ID·애드센스 퍼블리셔 ID/슬롯·검색엔진 소유확인 값 설정
├── data/
│   ├── articles/            # 위키 문서 데이터 (카테고리별 JSON 4개 파일, 64편: theory 15 / machines 17 / practical 15 / field 17)
│   │   ├── theory.json      #   전기이론 15편
│   │   ├── machines.json    #   전기기기·설비기준 17편
│   │   ├── practical.json   #   전기기능사 실기 15편
│   │   └── field.json       #   현장 전기공·반도체 17편
│   ├── quizzes.json         # 4지선다 퀴즈 320문항 (분야별 80문항, pastStyle 288문항·tag·해설·관련 문서 링크)
│   ├── flashcards.json      # 암기 카드 271장 (34개 분야 태그·관련 문서 링크)
│   └── resources.json       # 추천 영상·유용한 사이트 50곳 (카테고리 5개·유튜브 39·공식 사이트 11)
├── site/
│   ├── assets/              # style.css, app.js, search.js, calculator.js, quiz.js, flashcards.js, resources.js, favicon.svg
│   └── pages/               # calculator·quiz·flashcards·resources·about·privacy·terms·contact 페이지 템플릿
├── scripts/
│   ├── build.py             # 정적 사이트 빌더 → docs/ 생성
│   └── validate.py          # JSON·링크·SEO·JS 구문·태그 균형 전수 검증
├── docs/                    # ★ 빌드 산출물 = GitHub Pages 배포 폴더 (커밋 대상)
├── vercel.json              # Vercel 연결용 설정 (outputDirectory: docs)
└── .gitignore
```

## 빌드 · 검증

```bash
python3 scripts/build.py      # docs/ 에 전체 정적 HTML 생성
python3 scripts/validate.py   # JSON 문법, 내부 링크/앵커, SEO, JS 구문(node/esprima), 태그 균형 검증
```

- 빌드에는 **Python 3 표준 라이브러리만** 사용합니다(Pillow·한글 폰트가 있으면 OG 이미지 `docs/assets/og-image.png`도 자동 생성).
- `python3 scripts/validate.py`는 `node`가 있으면 `node --check`로 모든 JS(파일 + 인라인)를 검사하고, 없으면 `esprima`(pip) 파서로 대체 검사합니다.

## 콘텐츠 추가 방법

### 1) 위키 문서 추가
`data/articles/<카테고리 파일>.json` 배열에 객체를 하나 추가하고 `python3 scripts/build.py`를 다시 실행합니다.

```json
{
  "slug": "unique-slug",
  "category": "theory | machines | practical | field",
  "title": "문서 제목",
  "navTitle": "짧은 제목",
  "description": "검색·OG에 쓰이는 80~150자 설명",
  "keywords": ["키워드", "..."],
  "updated": "2026-12-30",
  "intro": "도입 문단",
  "formulaBox": {"title": "핵심 공식", "items": [{"name": "옴의 법칙", "eq": "V = I × R", "note": "[V]"}]},
  "sections": [{"id": "sec-id", "h": "절 제목", "html": "<p>본문 HTML</p>"}],
  "faqs": [{"q": "질문?", "a": "답변."}],
  "related": ["다른-slug"]
}
```

- 본문 HTML에서 쓸 수 있는 클래스: `.table-wrap`(표 감싸기), `.callout` / `.callout.tip` / `.callout.warn` / `.callout.exam`(+`.c-title`), `.formula-box`(+`.fb-title`, `.f-name`, `.f-eq`, `.f-note`).
- `validate.py`가 본문 1,500자 이상, 섹션 4개 이상, FAQ 3개 이상, related slug 존재 여부를 검사합니다. 위키 문서 64편(4차 신규 10편 3,000자 이상·5차 신규 20편 4,000자 이상)·퀴즈 320문항 이상(분야별 80문항 이상, `pastStyle`·`tag` 필수, 기출문제 유형 100문항 이상, 신규 주제별 4문항 이상)·암기 카드 220장 이상, `feed.xml` XML 문법, `llms.txt`, SVG 다이어그램 22편·공유 버튼·퀴즈 오답 노트/점수 공유·기출문제 유형 탭·CBT 타이머 모의고사·실전 60문항 CBT·계산기 12종 탭, 추천 자료(resources.json 50곳·resources.html 카드 50개·고지·필터·외부 링크 rel·사이트맵/llms/검색 인덱스 연결)까지 검사합니다.
- 목차(TOC)·빵부스러기·이전/다음·관련 문서·JSON-LD(Article/BreadcrumbList/FAQPage)·사이트맵은 빌드 시 자동 생성됩니다.

### 2) 퀴즈 추가
`data/quizzes.json`의 `questions` 배열에 4지선다 객체를 추가합니다 (`id`, `field`: theory|machine|code|practical, `q`, `choices`[4], `answer` 0~3, `explain`, `article`: 관련 위키 slug, `pastStyle`: 기출문제 유형 여부(true/false), `tag`: 출제 포인트 태그). `pastStyle: true` 문항은 `quiz.html#past` 기출 탭·과목별 세트·CBT 모의고사 풀에 포함됩니다.

### 3) 암기 카드 추가
`data/flashcards.json`의 `cards` 배열에 `id`, `tag`, `front`, `back`, `article`을 추가합니다. 태그는 `tags` 배열에도 넣으면 필터 칩에 표시됩니다.

## 🔑 애드센스(Google AdSense) 연동 방법

### 승인 신청 전
1. **사이트를 공개 상태로 배포**합니다(이 저장소의 GitHub Pages URL). 승인 신청 시 사이트 URL을 제출합니다.
2. 정책 페이지(`about.html`, `privacy.html`, `terms.html`, `contact.html`)가 이미 포함되어 있습니다. `contact.html`의 연락처(티스토리 블로그 주소)를 실제 운영 정보로 확인해 두세요.
3. 애드센스 승인에는 **사이트 소유권 확인**이 필요하므로, 애드센스에서 받은 확인 코드(`<meta name="google-adsense-account" ...>`)를 `scripts/build.py`의 `render_page` head 부분에 넣거나, `ads.txt`를 사용합니다.
4. **광고 슬롯 정책** — 광고 슬롯·AdSense 스크립트는 정적 콘텐츠가 충분한 **홈 · 카테고리 · 위키 문서(`articles/*.html`) · 계산기(`calculator.html`) · 추천 자료(`resources.html`)** 에만 생성됩니다. 조작 화면인 `quiz.html`·`flashcards.html`과 정책 페이지(`about`·`privacy`·`terms`·`contact`)·`404.html`에는 `adsenseClientId`가 채워져도 광고 코드가 0건이며, `validate.py`가 이를 검사합니다(근거: Publisher Policy "publisher 콘텐츠가 없는 화면").
5. **공개 문의 이메일** — `config.json`의 `contactEmail`에 값을 넣으면 `contact.html`에 `mailto:` 링크와 안내가 표시됩니다. 빈 값(기본)이면 이메일 영역 없이 티스토리 방명록·GitHub 이슈 안내만 나옵니다. 공개에 동의한 주소만 넣으세요.
6. **커스텀 도메인 CNAME** — `config.json`의 `customDomain`(예: `"spark-wiki.com"`)을 넣으면 빌드가 `docs/CNAME`을 생성합니다. 빈 값이면 기존 `docs/CNAME`을 지우지 않고 보존합니다(`clean_out()`).

### 승인 후 켜는 방법 (2단계)
1. **퍼블리셔 ID 넣기** — `config.json`의 `adsenseClientId`를 본인 ID로 바꿉니다.
   ```json
   "adsenseClientId": "ca-pub-1234567890123456",
   "adsenseSlots": { "top": "", "inArticle": "", "sidebar": "", "bottom": "" }
   ```
   - `adsenseClientId`가 비어 있으면 광고 영역은 **기본 숨김** 상태입니다(빈 박스 없음).
   - 위치 미리보기는 페이지 URL 뒤에 `?ads=preview`를 붙이면 됩니다(예: `index.html?ads=preview`).
   - 값이 비어 있지 않으면 `<head>`에 AdSense 스크립트가 자동 삽입되고, **상단(top)·본문 중간(inArticle)·사이드바(sidebar)·하단(bottom)** 슬롯이 자동 활성화됩니다. 단, **광고 허용 페이지(홈·카테고리·위키 문서·계산기·추천 자료)에만** 삽입되며 `quiz.html`·`flashcards.html`·정책 페이지·`404.html`에는 `<head>` 스크립트까지 출력되지 않습니다.
   - `adsenseSlots`에 광고 단위 숫자 ID(`data-ad-slot`)를 넣으면 해당 슬롯에 매칭되고, 비워 두면 자동 광고(`data-ad-format="auto"`) 형식으로 게재됩니다.
2. **`ads.txt` 수정** — `docs/ads.txt`(또는 저장소 루트의 `scripts/build.py` 안 `ads.txt` 생성 부분)에서 주석을 풀고 `pub-0000000000000000`을 본인 퍼블리셔 ID로 바꿉니다.
   ```
   google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0
   ```
3. 다시 빌드·커밋·푸시: `python3 scripts/build.py && python3 scripts/validate.py` → 변경 파일 푸시 → GitHub Pages에 반영됩니다.

> 💡 **팁**: 애드센스 승인은 `github.io` 하위 경로보다 **커스텀 도메인**이 유리한 경우가 있습니다. Vercel에 이 저장소를 연결(`vercel.json`의 `outputDirectory: "docs"` 사용)하거나 커스텀 도메인을 연결하면 루트 도메인(`https://spark-wiki.example.com/`)으로 서빙할 수 있어 승인·SEO에 더 유리합니다. (이 사이트는 상대 경로 링크로 만들어져 있어 Vercel·커스텀 도메인에서도 그대로 동작합니다. 도메인을 바꾸면 `config.json`의 `baseUrl`을 바꾸고 다시 빌드하세요.)

## 📈 Google Analytics(GA4) 연동 방법

`config.json`의 `gaMeasurementId`에 GA4 웹 스트림 측정 ID(`G-XXXXXXXXXX`)를 넣으면 모든 생성 HTML의 `<head>`에 표준 `gtag.js` 스니펫이 자동 삽입됩니다.

1. **측정 ID 만들기** — [Google Analytics](https://analytics.google.com) → 관리 → 속성 만들기 → 데이터 스트림(웹, 사이트 URL `https://johan1117.github.io/spark-wiki/`) → 측정 ID(`G-`로 시작) 복사.
2. **`config.json`에 값 넣기** — 기본값은 빈 문자열이며, 이 상태에서는 **gtag.js가 전혀 출력되지 않습니다**(불필요한 외부 요청·콘솔 오류 0건).
   ```json
   "gaMeasurementId": "G-XXXXXXXXXX"
   ```
   - `G-` + 영문 대문자·숫자 형식(`^G-[A-Z0-9]+$`)일 때만 삽입됩니다. 비어 있거나 형식이 다르면 삽입되지 않고, `validate.py`가 오류로 잡습니다.
   - 값이 유효하면 `validate.py`가 모든 HTML(404 포함)에 `gtag.js`와 측정 ID가 들어갔는지 확인하고, 빈 값이면 `docs/` 전체에 `googletagmanager` 태그가 0건인지 확인합니다.
3. **다시 빌드·검증·배포**
   ```bash
   python3 scripts/build.py && python3 scripts/validate.py
   bash scripts/deploy_gh_pages.sh
   ```
4. GA4의 **실시간** 보고서에서 방문이 잡히면 정상입니다(표준 보고서는 24~48시간 후 집계).

> 개인정보처리방침(`site/pages/privacy.html`) 4·6항에 GA4 쿠키(`_ga`, `_ga_*`)와 방문 통계 수집·거부 방법 안내가 포함되어 있습니다.

## 배포

### GitHub Pages (현재)
- 저장소: https://github.com/johan1117/spark-wiki
- 공개 URL: **https://johan1117.github.io/spark-wiki/**
- Pages 설정: `Deploy from a branch` → **`gh-pages` / `(root)`** (레거시 빌드). `main` 브랜치의 `docs/` 가 빌드 산출물이며, `scripts/deploy_gh_pages.sh` 가 `docs/` 를 `gh-pages` 브랜치로 그대로 미러링합니다.
- `docs/.nojekyll` 파일로 Jekyll 처리를 비활성화합니다.
- Pickle GitHub 연결 토큰은 새 저장소 생성·Pages API 변경·워크플로 파일 푸시 권한이 없어서, 처음에는 `gh-pages` 브랜치 푸시로 Pages를 자동 활성화했습니다. (설정 화면에서 Pages 소스를 `main / docs` 로 바꾸고 싶다면 저장소 Settings → Pages 에서 변경할 수 있습니다.)

### 배포 명령
```bash
bash scripts/deploy_gh_pages.sh   # 빌드 → 검증 → main 푸시 → gh-pages 미러 (1~3분 뒤 사이트 반영)
```

### Vercel
- 저장소를 Vercel에 Import → Framework Preset: Other → Output Directory: `docs` (또는 `vercel.json`의 `outputDirectory: "docs"` 자동 적용).

## 🔍 검색엔진 등록 (Google Search Console · 네이버 서치어드바이저)

1. **소유확인 메타 태그** — Search Console/서치어드바이저에서 발급한 확인값을 `config.json`에 넣고 다시 빌드합니다.
   ```json
   "googleSiteVerification": "여기에-구글-확인값",
   "naverSiteVerification": "여기에-네이버-확인값"
   ```
   값이 비어 있지 않으면 모든 페이지 `<head>`에 `<meta name="google-site-verification" ...>` / `<meta name="naver-site-verification" ...>`가 자동 삽입됩니다(비워 두면 출력되지 않음).
2. **사이트맵 제출** — `https://johan1117.github.io/spark-wiki/sitemap.xml`
3. **RSS 피드 제출(네이버)** — `https://johan1117.github.io/spark-wiki/feed.xml`
4. 네이버 서치어드바이저는 소유확인 후 "요청 → RSS 제출"에 `feed.xml`, "사이트맵 제출"에 `sitemap.xml`을 넣으면 됩니다. 구글은 `robots.txt`에 `Sitemap`이 이미 연결되어 있습니다.

## 보안·콘텐츠 원칙

- 용인·삼성 반도체 현장 전기공 주제는 **공개된 일반 전기공학·안전·자격증 개념만** 다룹니다. 특정 현장의 비공개 도면·설비 수치·보안 사진·기밀 자료는 포함하지 않습니다.
- 모든 콘텐츠는 학습 참고용이며, 시험·현장 적용 시 최신 KEC·전기설비기술기준·산업안전보건기준·Q-net 공고를 확인해야 합니다(각 페이지 하단 고지).
- 퀴즈 문항은 공개 출제 범위와 출제 기준·빈출 유형을 바탕으로 자체 작성한 학습용 연습 문제이며, 실제 한국산업인력공단 기출문제의 복제가 아닙니다.

## 라이선스 / 출처

- 사이트 콘텐츠 © 스파크 위키(Spark Wiki). 개인 학습 목적 인용 가능(출처 표기), 무단 대량 복제·재배포 금지.
- 같은 운영자(루카스의노트)의 티스토리 블로그: https://spark-note.tistory.com (루카스의 전기·반도체 노트)
