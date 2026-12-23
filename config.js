/* ==========================================================================
   안심돌봄노트 — 부모님 돌봄·병원 기록 정리기 (parent-care-log) — 사이트 설정
   --------------------------------------------------------------------------
   이 파일만 수정하면 사이트에 바로 반영됩니다. (빌드 과정 없음)

   1) 배포 주소 — siteUrl
      - canonical·og:url·og:image 와 안내 문구에 쓰이는 절대 주소입니다.

   2) 2팀 유료 풀키트(크티·크몽, PDF+엑셀) 연결 자리 — guide
      - 지금은 enabled: false / url: '' 상태라서 하단 “함께 보면 좋은 실전 가이드”
        영역에 클릭되지 않는 “실전 풀키트 준비 중” 안내 카드만 보입니다.
      - 2팀에서 링크를 받으면 아래 4가지만 바꾸면 바로 연결됩니다.
            enabled: true
            url: 'https://ctee.kr/item/store/XXXXXX'     ← 크티(또는 크몽) 상품 링크
            priceLabel: '9,900원'                         ← 선택
            bullets: ['병원비 정산·실손 청구 체크리스트', '인수인계 노트 엑셀', 'PDF 가이드']  ← 선택
        제목·설명·버튼 문구는 아래 title / description / ctaLabel 에서 바꿀 수 있습니다.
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

  /* 2팀 크티·크몽 유료 풀키트(PDF+엑셀) 연결 자리 — 링크 확정 전에는 비활성(준비 중 안내만 노출) */
  guide: {
    enabled: false,
    showPlaceholder: true,
    badge: '실전 가이드',
    title: '함께 보면 좋은 실전 가이드',
    description: '병원비 정산·실손 청구 서류·인수인계 체크리스트를 담은 PDF + 엑셀 실전 풀키트를 2팀에서 준비하고 있어요.',
    placeholderNote: '실전 풀키트 준비 중',
    bullets: [],
    priceLabel: '',
    priceNote: '',
    ctaLabel: '실전 가이드 살펴보기',
    url: '',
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
