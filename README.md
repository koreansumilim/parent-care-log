# 안심돌봄노트 — 부모님 돌봄·병원 기록 정리기 (`parent-care-log`)

`https://koreansumilim.github.io/parent-care-log/`

부모님 돌봄 기록을 한 노트에 정리하는 무료 웹툴입니다. 복약 체크, 식사·수분 기록, 가족 카톡용 5줄 인수인계 요약(원클릭 복사), 다음 진료 D-day와 의사 질문 메모, 병원비·실손 청구 대기 집계, 응급 카드를 담았습니다. 2026-12-23 배포. 2팀(`임출판`, `@limsumi71`) HTML 시안 `0-index.html`을 바탕으로 4팀에서 리디자인·구현했습니다.

> ⚠️ 기록 정리 도구이며 의학적 진단·처방을 대신하지 않습니다. 응급 상황은 즉시 119에 연락하세요.

## 구성

| 파일 | 설명 |
| --- | --- |
| `index.html` | 노트 헤더 · 안전 안내 리본 · 탭 3개(오늘 돌봄 / 병원·의료비 / 응급 카드) · 가이드 슬롯 · FAQ 8문항 · JSON-LD(WebApplication·FAQPage) |
| `styles.css` | 살구·세이지·크림 파스텔 노트 테마(라이트 기본 + `prefers-color-scheme` 다크), 큰 글씨·넉넉한 터치 영역, 모바일 390px~데스크톱 반응형 |
| `app.js` | 복약(날짜별 자동 초기화)·식사·수분·5줄 인수인계 요약·복사·D-day·병원비·응급 카드 저장 로직 (`localStorage` 전용) |
| `config.js` | `siteUrl`, 2팀 유료 풀키트 자리(`guide`), 쿠팡 파트너스 자리(`coupangBanner`) |
| `robots.txt` / `sitemap.xml` | 검색 크롤링·사이트맵 (lastmod 2026-12-23) |
| `previews/` | OG 이미지(1200×630) · 스크린샷 |
| `tests/verify.py` | 로컬 Playwright 검증 (`python3 tests/verify.py` → `tests/report.json`) |

## 기능 요약

- **복약 체크** — 하루 단위로 체크(`parentcare.v1.med_done`)되고 자정이 지나면 새로 시작합니다. ‘목록 편집’에서 약 이름·시간을 바꾸거나 추가·삭제할 수 있습니다.
- **식사·수분** — 식사량 칩(거의 못 드심 / 반 그릇 / 한 그릇), 물 컵 카운터(목표 6컵, 진행 막대).
- **가족 카톡 인수인계** — 오늘 기록을 정확히 5줄로 자동 요약하고 `📋 인수인계 문구 복사하기` 버튼으로 클립보드에 복사합니다.
- **다음 진료** — 예약일·병원·진료과·의사에게 물어볼 것 메모. D-day 자동 계산(오늘 `D-day (오늘)`, 이후 `D-n`, 지나면 `D+n (지난 진료)`).
- **병원비·실손** — 항목·금액·날짜 추가, 배지 탭으로 `실손 대기 ↔ 청구 완료` 전환, 미청구 합계를 오늘 돌봄 탭 통계에 반영. 항목 삭제 가능.
- **응급 카드** — 성함·연령, 혈액형, 알레르기·금기 약물, 기저질환, 복용 중인 약, 보호자 연락처 + `119` 바로 걸기 버튼.
- **저장** — 서버·DB 없이 브라우저 `localStorage`(접두사 `parentcare.v1.`)에만 저장. 외부 요청 0건. 푸터에서 ‘예시 데이터로 되돌리기’ / ‘모두 지우고 빈 노트로 시작’이 가능합니다.

## 2팀 유료 풀키트(PDF+엑셀) 연결 방법 — `config.js`

`projects/parent-care-log/config.js`의 `guide` 객체만 고치면 됩니다. (현재는 `enabled: false` → 하단에 “함께 보면 좋은 실전 가이드 / 실전 풀키트 준비 중” 비클릭 안내만 표시)

```js
guide: {
  enabled: true,                                  // ← 켜기
  url: 'https://ctee.kr/item/store/XXXXXX',       // ← 2팀 크티(또는 크몽) 상품 링크
  priceLabel: '9,900원',                          // 선택
  priceNote: 'PDF + 엑셀 풀키트',                  // 선택
  bullets: ['병원비 정산·실손 청구 체크리스트', '인수인계 노트 엑셀', 'PDF 가이드'], // 선택
  title: '함께 보면 좋은 실전 가이드',              // 필요 시 수정
  description: '...',                              // 필요 시 수정
  ctaLabel: '실전 가이드 살펴보기',                  // 필요 시 수정
  rel: 'noopener'
}
```

- 쿠팡 파트너스 자리: `coupangBanner.enabled: true` + `coupangBanner.url` (1팀 단축 링크 수령 후). 꺼져 있으면 영역이 통째로 숨겨지고 임의 링크·빈 `#` 링크는 표시되지 않습니다.
- AI 부수익 진단기 등 다른 광고 배너는 넣지 않았습니다.

## 검증

```bash
cd projects/parent-care-log
python3 tests/verify.py        # 로컬 HTTP 서버 + Playwright, tests/report.json 생성
```

- 데스크톱 1280px / 모바일 390px: 콘솔 에러 0 · 페이지 예외 0 · 외부 요청 0 · 가로 스크롤 0
- 주요 기능 전부(복약, 식사·수분, 5줄 요약·복사, D-day·메모, 병원비·실손, 응급 카드, 새로고침 후 유지)
- 필수 문구: `의학적 진단·처방을 대신하지 않아요`, `응급 상황은 즉시 119`, `localStorage` 전용·외부 전송 0건
- `config.js` 슬롯 활성/비활성 양쪽 동작 (mock 라우팅)
