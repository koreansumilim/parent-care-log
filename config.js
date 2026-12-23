/* ==========================================================================
   안심돌봄노트 — 부모님 돌봄·병원 기록 정리기 (parent-care-log) — 사이트 설정
   --------------------------------------------------------------------------
   이 파일만 수정하면 사이트에 바로 반영됩니다. (빌드 과정 없음)

   1) 배포 주소 — siteUrl
      - canonical·og:url·og:image 와 안내 문구에 쓰이는 절대 주소입니다.

   2) 2팀 유료 풀키트(크티·크몽, PDF+엑셀) 연결 자리 — guide
      - 2026-12-23 2팀 크티 공개 상품(https://ctee.kr/item/store/135766, 9,900원) 연결로 활성.
      - enabled: false 로 되돌리면 하단 “함께 보면 좋은 실전 가이드” 영역에
        클릭되지 않는 “실전 풀키트 준비 중” 안내 카드만 보입니다.
      - title / description / priceLabel / priceNote / note / ctaLabel / url 을 바꾸면
        카드 문구와 링크가 바로 교체됩니다(크몽 등 다른 상품 링크로도 교체 가능).
            url: 'https://ctee.kr/item/store/XXXXXX'     ← 크티(또는 크몽) 상품 링크
      - preparedButComingSoon: 준비 중 안내 문구(비클릭). showPlaceholder: false 로 하면
        영역 자체를 숨깁니다.

   3) 쿠팡 파트너스 배너 자리 — coupangBanner
      - 1팀(@limsumi58)에서 단축 링크를 받기 전까지는 enabled: false / url: '' 로 두세요.
        (꺼져 있으면 영역이 통째로 숨겨지고, 깨진 링크나 임의 링크는 표시되지 않습니다.)
      - 링크를 받으면 url 에 넣고 enabled: true 로 바꾸면, 아래 disclosure
        (대가성 고지 문구)와 함께 새 창으로 열립니다.

   4) 이 노트는 부모님 돌봄·병원 기록이라는 민감한 주제라서 AI 부수익 진단기 등
      다른 광고 배너는 의도적으로 넣지 않았습니다.
   ========================================================================== */

window.PARENT_CARE_CONFIG = {
  siteName: '안심돌봄노트',
  siteTagline: '부모님 돌봄·병원 기록 정리기',
  siteUrl: 'https://koreansumilim.github.io/parent-care-log/',

  /* 2팀 크티 유료 풀키트(PDF+엑셀) 연결 — 2026-12-23 크티 공개 상품(9,900원) 연결로 활성
     담백한 1줄 안내 · 부드러운 에디터 카드 톤(불릿 없음) */
  guide: {
    enabled: true,
    showPlaceholder: true,
    badge: '실전 가이드',
    title: '부모님 돌봄·병원 기록 노트',
    description: '병원비·실손·복약·인수인계를 종이와 엑셀로 함께 정리하는 A4 PDF 18쪽 + 자동계산 엑셀 5시트 풀키트예요.',
    placeholderNote: '실전 풀키트 준비 중',
    bullets: [],
    priceLabel: '9,900원',
    priceNote: 'A4 PDF 18쪽 + 자동계산 엑셀 5시트 · 구매 즉시 다운로드',
    note: '일부 AI로 제작 · KJI 출판',
    ctaLabel: '실전 가이드 살펴보기',
    url: 'https://ctee.kr/item/store/135766',
    rel: 'noopener'
  },

  /* 쿠팡 파트너스 배너 자리 — 1팀 단축 링크 발급 전에는 비활성(숨김) */
  coupangBanner: {
    enabled: false,
    badge: '쿠팡 파트너스',
    title: '',
    description: '',
    imageUrl: '',
    ctaLabel: '쿠팡에서 보기',
    url: '',
    disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'
  }
};
