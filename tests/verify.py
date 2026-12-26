#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
안심돌봄노트 — 부모님 돌봄·병원 기록 정리기 (parent-care-log) 로컬 Playwright 전수 검증

실행 (프로젝트 루트 기준):
    python3 tests/verify.py

  1) 프로젝트 폴더를 로컬 HTTP 서버(python http.server)로 띄움
  2) Playwright headless Chromium으로 아래를 검증
     - 정적 파일 · SEO 메타 · OG · JSON-LD(FAQPage 8문항 화면 일치 · WebApplication)
     - 필수 안내 문구(의학적 진단·처방 대체 아님, 응급 시 119, localStorage 전용 · 외부 전송 0건)
     - 복약 체크 · 식사·수분 · 5줄 인수인계 요약 · 원클릭 복사 · D-day · 의사 질문 메모
     - 병원비·실손 청구 대기 집계 · 항목 추가/삭제 · 응급 카드
     - 새로고침 후 localStorage 유지 · 날짜가 바뀌면 복약 체크 새로 시작
     - config.js 슬롯: 기본(가이드 준비 중 · 쿠팡 숨김) / 모의 활성(가이드 링크 · 쿠팡 배너)
     - 빈 노트로 시작 / 예시 데이터로 되돌리기
     - 데스크톱 1280px · 모바일 390px 콘솔 에러 0 · 페이지 예외 0 · 외부 요청 0 · 가로 스크롤 0
  3) 스크린샷(previews/*.png, downloads/parent_care_log_desktop.png, downloads/parent_care_log_mobile.png)
     과 OG 이미지(previews/og.png) 저장, 결과를 tests/report.json 에 기록
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKSPACE = os.path.dirname(os.path.dirname(ROOT))
PREVIEWS = os.path.join(ROOT, "previews")
DOWNLOADS = os.path.join(WORKSPACE, "downloads")
REPORT_PATH = os.path.join(HERE, "report.json")
TODAY = "2026-12-23"
DEPLOY_URL = "https://koreansumilim.github.io/parent-care-log/"
NS = "parentcare.v1."
DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
MOCK_GUIDE_URL = "https://ctee.kr/item/store/131759"
MOCK_COUPANG_URL = "https://link.coupang.com/a/MOCKCARE1"
GUIDE_URL = "https://ctee.kr/item/store/135766"

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

results = []
metrics = {}


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} — {name}" + (f" :: {detail}" if detail and not ok else ""))
    return ok


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def start_server():
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    end = time.time() + 10
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc, f"http://127.0.0.1:{port}"
        time.sleep(0.1)
    raise RuntimeError("server did not start")


class ConsoleTracker:
    def __init__(self, base_origin):
        self.base_origin = base_origin
        self.console_errors = []
        self.page_errors = []
        self.external_requests = []
        self.failed_requests = []
        self.requests = []

    def attach(self, page, label=""):
        def on_console(msg):
            if msg.type == "error":
                self.console_errors.append(f"{label}: {msg.text}")

        def on_pageerror(err):
            self.page_errors.append(f"{label}: {err}")

        def on_request(req):
            url = req.url
            self.requests.append(f"{req.resource_type}:{url}")
            if url.startswith("data:") or url.startswith("blob:"):
                return
            if not url.startswith(self.base_origin):
                (self.external_requests.append(f"{label}: {url}") if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

        def on_failed(req):
            if req.url.startswith("data:"):
                return
            self.failed_requests.append(f"{label}: {req.url}")

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("request", on_request)
        page.on("requestfailed", on_failed)


def overflow_info(page):
    return page.evaluate("""() => {
        const de = document.documentElement; const win = window.innerWidth; const offenders = [];
        document.querySelectorAll('body *').forEach(el => {
            if (el.closest('.skip-link')) return;
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            let anc = el.parentElement, inScroll = false;
            while (anc && anc !== document.body) {
                const acs = getComputedStyle(anc);
                if (/(auto|scroll|hidden)/.test(acs.overflowX)) { inScroll = true; break; }
                anc = anc.parentElement;
            }
            if (inScroll) return;
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right)});
            }
        });
        return {docScrollWidth: de.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 8)};
    }""")


def no_overflow(page, label):
    o = overflow_info(page)
    check("mobile.overflow." + label, f"모바일 390 가로 스크롤 없음 ({label})",
          o["docScrollWidth"] <= o["innerWidth"] + 1 and not o["offenders"], o)


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def make_og_image(browser, path):
    html = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>
      * { box-sizing:border-box; margin:0; padding:0; }
      body { width:1200px; height:630px; overflow:hidden; font-family:"Noto Sans CJK KR","Liberation Sans",sans-serif; background:#FBF3E7; }
      .wrap { width:100%; height:100%; padding:44px 64px 40px; display:flex; flex-direction:column; justify-content:space-between; position:relative;
        background:radial-gradient(620px 420px at 100% 0%,#FCE6D5,transparent 68%),radial-gradient(520px 380px at 0% 100%,#E5F0E1,transparent 68%),#FBF3E7; }
      .topline { display:flex; justify-content:space-between; font-size:15px; font-weight:800; letter-spacing:1px; color:#8A7767; border-top:3px solid #3A3028; border-bottom:1.5px solid #E3D2BC; padding:10px 0; }
      .brand { display:flex; align-items:center; gap:14px; font-weight:900; font-size:30px; color:#3A3028; margin-top:18px; }
      .mark { width:56px; height:56px; border-radius:18px; background:#F3B78E; display:flex; align-items:center; justify-content:center; }
      h1 { font-weight:900; font-size:62px; line-height:1.14; letter-spacing:-3px; color:#3A3028; margin-top:12px; }
      h1 em { font-style:normal; color:#8F4A21; }
      p.sub { margin-top:12px; font-size:20px; color:#655649; font-weight:700; }
      .chips { display:flex; gap:10px; margin-top:14px; flex-wrap:wrap; }
      .chips span { font-size:17px; font-weight:800; padding:8px 15px; border-radius:999px; border:1.5px solid #E3D2BC; background:#FFFCF6; color:#655649; }
      .note { position:absolute; right:60px; top:150px; width:318px; background:#FFFCF6; border:1.5px solid #EEDFCB; border-radius:22px; padding:20px 22px; box-shadow:0 22px 40px -26px rgba(96,66,40,.5); }
      .note small { display:block; font-size:12px; font-weight:800; color:#92816F; letter-spacing:1px; }
      .note b { display:block; font-size:21px; font-weight:900; color:#3A3028; margin:4px 0 10px; }
      .row { display:flex; align-items:center; gap:10px; font-size:15px; font-weight:700; color:#3A3028; padding:8px 0; border-bottom:1px dotted #E3D2BC; }
      .tick { width:24px; height:24px; border-radius:50%; background:#3F6B4B; color:#FFFDF7; display:flex; align-items:center; justify-content:center; font-size:14px; font-weight:900; }
      .tick.off { background:transparent; border:2px solid #92816F; }
      .msg { margin-top:12px; background:#F8EFE0; border:1.5px dashed #DFCAB0; border-radius:14px; padding:10px 12px; font-size:13px; line-height:1.7; font-weight:700; color:#3A3028; white-space:pre-line; }
    </style></head><body><div class="wrap">
      <div>
        <div class="topline"><span>부모님 돌봄·병원 기록 정리기</span><span>복약 · 식사·수분 · 병원비 · 응급 카드</span><span>FREE NOTE</span></div>
        <div class="brand"><span class="mark"><svg width="34" height="34" viewBox="0 0 48 48" fill="none"><path d="M24 39s-11-6.8-11-15.2c0-3.9 2.8-6.8 6.2-6.8 2 0 3.8 1 4.8 2.6 1-1.6 2.8-2.6 4.8-2.6 3.4 0 6.2 2.9 6.2 6.8C35 32.2 24 39 24 39Z" fill="#FFF9F0"/><path d="M24 17v14M17 24h14" stroke="#8F4A21" stroke-width="4.2" stroke-linecap="round"/></svg></span>안심돌봄노트</div>
        <h1 style="max-width:720px">부모님 돌봄,<br><em>한 노트에</em> 차곡차곡</h1>
        <p class="sub">복약 체크부터 5줄 인수인계 요약까지 · 서버 전송 없이 내 브라우저에만 저장</p>
      </div>
      <div class="chips"><span>💊 복약 체크</span><span>💌 카톡 인수인계 5줄</span><span>🧾 실손 청구 대기</span><span>🚨 응급 카드 119</span></div>
      <div class="note"><small>오늘의 인수인계</small><b>12/23(수) 돌봄 요약</b>
        <div class="row"><span class="tick">✓</span>아침 혈압약 · 위보호제</div>
        <div class="row"><span class="tick">✓</span>점심 영양제 · 비타민D</div>
        <div class="row"><span class="tick off"></span>저녁 혈당조절제</div>
        <div class="msg">• 복약: 2/3 완료 (아침, 점심)
• 식사·수분: 한 그릇 / 물 4컵
• 다음 진료: D-7 · 실손 대기 54,000원</div>
      </div>
    </div></body></html>"""
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(200)
    page.screenshot(path=path)
    page.close()


def wait_reload(page, ms=900):
    page.wait_for_timeout(ms)
    try:
        page.wait_for_load_state("load", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(200)


def main():
    os.makedirs(PREVIEWS, exist_ok=True)
    os.makedirs(DOWNLOADS, exist_ok=True)
    proc, base = start_server()
    origin = base
    try:
        # ---------- static file & SEO checks ----------
        html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        cfg_src = open(os.path.join(ROOT, "config.js"), encoding="utf-8").read()
        app_src = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
        css_src = open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
        robots = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
        sitemap = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()

        check("static.files", "핵심 파일 존재 (index/styles/app/config/robots/sitemap/.nojekyll)", all(
            os.path.exists(os.path.join(ROOT, f)) for f in
            ["index.html", "styles.css", "app.js", "config.js", "robots.txt", "sitemap.xml", ".nojekyll", "README.md"]))
        check("static.lang", "html lang=ko · viewport 메타", '<html lang="ko">' in html and 'name="viewport"' in html)
        check("seo.title", "title에 브랜드·주제 포함", "안심돌봄노트" in html and "부모님 돌봄·병원 기록" in html)
        check("seo.description", "meta description 포함", 'name="description"' in html and "localStorage" in html and "복약" in html)
        check("seo.keywords", "meta keywords 포함", 'name="keywords"' in html and "복약 체크" in html and "응급 카드" in html)
        check("seo.canonical", "canonical = 배포 URL", f'rel="canonical" href="{DEPLOY_URL}"' in html)
        check("seo.og", "OG title/description/url/image/type/locale ko_KR", all(x in html for x in [
            'property="og:title"', 'property="og:description"', f'property="og:url" content="{DEPLOY_URL}"',
            f'property="og:image" content="{DEPLOY_URL}previews/og.png"', 'property="og:type" content="website"',
            'property="og:locale" content="ko_KR"', 'property="og:image:width" content="1200"', 'property="og:image:height" content="630"']))
        check("seo.twitter", "twitter summary_large_image + image", 'name="twitter:card" content="summary_large_image"' in html and f'name="twitter:image" content="{DEPLOY_URL}previews/og.png"' in html)
        check("seo.verify_meta", "google-site-verification meta tag", '<meta name="google-site-verification" content="mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0" />' in html)
        check("seo.robots_meta", "meta robots index,follow", 'name="robots" content="index, follow"' in html)
        check("seo.robots_txt", "robots.txt Allow + Sitemap", "Allow: /" in robots and "parent-care-log/sitemap.xml" in robots)
        check("seo.sitemap", "sitemap.xml loc + lastmod 2026-12-23", f"<loc>{DEPLOY_URL}</loc>" in sitemap and f"<lastmod>{TODAY}</lastmod>" in sitemap)

        # 필수 안내 문구 (정적 HTML)
        check("safety.html_medical", "필수 문구: 의학적 진단·처방 대체 아님 (HTML)", "의학적 진단·처방을 대신하지 않아요" in html)
        check("safety.html_119", "필수 문구: 응급 시 119 연락 (HTML)", "응급 상황은 즉시" in html and "119" in html and 'href="tel:119"' in html)
        check("safety.html_local", "필수 문구: localStorage 전용 · 외부 전송 0건 (HTML)", "localStorage" in html and "외부 전송 0건" in html and "서버 전송 없이" in html)
        check("safety.html_faq_disclaimer", "FAQ에 진단·처방 대체 아님 안내 포함", "의학적 진단·처방을 대신하지 않아요. 응급 상황이 생기면 즉시 119에 연락하세요." in html)

        # 로컬 전용 (외부 호출 코드 없음)
        check("privacy.no_network_code", "app.js에 fetch/XHR/sendBeacon/WebSocket 없음",
              not re.search(r"\bfetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket", app_src))
        check("privacy.no_external_script", "index.html 외부 스크립트/스타일/폰트 없음",
              not re.search(r'<script[^>]+src="https?://', html)
              and not re.search(r'<link[^>]+rel="(?:stylesheet|preload|preconnect|dns-prefetch)"[^>]+href="https?://', html)
              and not re.search(r'@import|fonts\.googleapis|fonts\.gstatic', html + css_src + app_src))
        check("privacy.no_ads", "AI 진단기 등 광고 배너 없음 (ai-income-finder 문자열 0건)",
              "ai-income-finder" not in html + cfg_src + app_src)
        g_block = cfg_src.split("guide: {")[1].split("\n  },")[0]
        c_block = cfg_src.split("coupangBanner: {")[1].split("\n  }")[0]
        check("privacy.guide_active", "config: guide 활성(enabled:true) · 크티 135766 URL · 9,900원 · noopener · 불릿 없음",
              "enabled: true" in g_block and f"url: '{GUIDE_URL}'" in g_block and "priceLabel: '9,900원'" in g_block
              and "rel: 'noopener'" in g_block and "bullets: []" in g_block and "coupang" not in g_block.lower())
        check("privacy.coupang_disabled", "config: coupangBanner 비활성(enabled:false)·url 빈값",
              "enabled: false" in c_block and "url: ''" in c_block and "coupangBanner" in cfg_src and "link.coupang.com" not in cfg_src)
        check("html.no_hash_links", "빈 링크(href=\"#\") 없음", 'href="#"' not in html and "href='#'" not in html)

        # JSON-LD
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        ld = [json.loads(b) for b in blocks]
        faq = next((x for x in ld if x.get("@type") == "FAQPage"), None)
        appld = next((x for x in ld if x.get("@type") == "WebApplication"), None)
        check("jsonld.faq_count", "JSON-LD FAQPage 8문항", faq is not None and len(faq["mainEntity"]) == 8, len(faq["mainEntity"]) if faq else 0)
        check("jsonld.webapp", "JSON-LD WebApplication (url·무료)", appld is not None and appld.get("url") == DEPLOY_URL and appld.get("offers", {}).get("price") == "0")

        summaries = re.findall(r"<summary>(.*?)</summary>", html, re.S)
        answers = re.findall(r"<details>\s*<summary>.*?</summary>\s*<p>(.*?)</p>\s*</details>", html, re.S)
        match = len(summaries) == 8 and len(answers) == 8
        for i, q in enumerate(faq["mainEntity"] if faq else []):
            if i >= len(summaries) or i >= len(answers):
                match = False
                break
            if norm(q["name"]) != norm(summaries[i]) or norm(q["acceptedAnswer"]["text"]) != norm(answers[i]):
                match = False
                check("jsonld.faq_match_" + str(i + 1), f"FAQ {i + 1} JSON-LD ↔ 화면 일치", False,
                      f"Q:{norm(q['name'])} vs {norm(summaries[i])} / A:{norm(q['acceptedAnswer']['text'])[:60]} vs {norm(answers[i])[:60]}")
        check("jsonld.faq_match", "JSON-LD FAQ 8문항이 화면 summary/답변과 완전 일치", match)
        check("css.dark_mode", "다크모드(prefers-color-scheme) 스타일 포함", "prefers-color-scheme: dark" in css_src)
        check("css.readable", "큰 글씨 기준 (body 17px · 입력 17px)", "font-size: 17px" in css_src)

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)

            # ================= desktop 1280 =================
            ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                                      permissions=["clipboard-read", "clipboard-write"])
            page = ctx.new_page()
            tracker = ConsoleTracker(origin)
            tracker.attach(page, "desktop")
            page.goto(base + "/", wait_until="load")
            page.wait_for_timeout(350)

            check("ui.h1", "h1 = 안심돌봄노트", page.inner_text("h1").strip() == "안심돌봄노트", page.inner_text("h1"))
            check("ui.brand_tag", "브랜드 태그 = 부모님 돌봄·병원 기록 정리기", "부모님 돌봄·병원 기록 정리기" in page.inner_text(".brand-tag"))
            check("ui.today_label", "오늘 날짜 라벨 표시", re.match(r"^\d{1,2}월 \d{1,2}일 \(.\) · 오늘 기록$", page.inner_text("#todayLabel").strip()) is not None, page.inner_text("#todayLabel"))

            ribbon = page.inner_text(".safety-ribbon")
            check("safety.ribbon", "상단 안전 리본: 진단·처방 대체 아님 + 119", page.is_visible(".safety-ribbon") and "의학적 진단·처방을 대신하지 않아요" in ribbon and "119" in ribbon, ribbon)
            ds = page.inner_text("#dataState")
            check("safety.data_state", "저장 안내: 이 브라우저에만 · 외부 전송 0건 · 예시 데이터 체험 중",
                  "이 브라우저에만" in ds and "외부 전송 0건" in ds and "예시 데이터로 체험 중" in ds and page.get_attribute("#dataState", "data-state") == "example", ds)
            foot = page.inner_text(".site-foot")
            check("safety.footer", "하단 안내: localStorage 전용·외부 전송 0건 + 진단 대체 아님 + 119",
                  "localStorage" in foot and "외부 전송 0건" in foot and "의학적 진단·처방을 대신하지 않아요" in foot and "119" in foot)

            # 기본 통계 · 복약
            check("ui.stat_defaults", "기본 통계: 복약 0/3 · 수분 4컵 · 실손 54,000원",
                  page.inner_text("#statMed") == "0/3" and page.inner_text("#statWater") == "4컵" and page.inner_text("#statUnclaimed") == "54,000원",
                  f"{page.inner_text('#statMed')} / {page.inner_text('#statWater')} / {page.inner_text('#statUnclaimed')}")
            med_count = page.locator("#medList .med-row").count()
            check("ui.med_rows", "복약 체크 3개 기본 항목", med_count == 3, med_count)
            page.click('#medList .med-row[data-med-id="am"]')
            page.wait_for_timeout(120)
            check("med.toggle_on", "복약 탭 → 완료 표시 · aria-pressed · 1/3",
                  page.locator("#medList .med-row.done").count() == 1 and page.get_attribute('#medList .med-row[data-med-id="am"]', "aria-pressed") == "true" and page.inner_text("#statMed") == "1/3")
            check("med.saved_local", "복약 체크 localStorage 저장(오늘 날짜 키)", page.evaluate("""() => {
                const m = JSON.parse(localStorage.getItem('parentcare.v1.med_done') || '{}');
                const d = new Date(); const p = n => String(n).padStart(2, '0');
                const t = d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
                return !!(m[t] && m[t].am === 1);
            }"""))
            check("data.state_saved", "값을 바꾸면 저장 상태 문구로 전환", page.get_attribute("#dataState", "data-state") == "saved" and "자동 저장되고 있어요" in page.inner_text("#dataState"))
            page.click('#medList .med-row[data-med-id="noon"]')
            page.wait_for_timeout(120)
            txt = page.inner_text("#handoffPreview")
            check("summary.med", "요약에 복약 반영: 2/3 완료 (아침, 점심)", "• 복약: 2/3 완료 (아침, 점심)" in txt, txt)
            page.click('#medList .med-row[data-med-id="am"]')
            page.wait_for_timeout(120)
            check("med.toggle_off", "다시 탭하면 체크 해제 (1/3)", page.inner_text("#statMed") == "1/3" and page.locator("#medList .med-row.done").count() == 1)
            page.click('#medList .med-row[data-med-id="am"]')
            page.wait_for_timeout(120)

            # 식사 · 수분
            check("meal.default", "식사 기본 선택 = 한 그릇", page.locator("#mealChips .chip.selected").inner_text().strip() == "한 그릇")
            page.click('#mealChips .chip[data-meal="반 그릇"]')
            page.wait_for_timeout(120)
            check("meal.select", "식사량 변경(반 그릇) → 선택 상태 · aria-pressed · 요약 반영",
                  page.locator('#mealChips .chip[data-meal="반 그릇"]').get_attribute("aria-pressed") == "true"
                  and "selected" in (page.get_attribute('#mealChips .chip[data-meal="반 그릇"]', "class") or "")
                  and "• 식사·수분: 반 그릇 / 물 4컵" in page.inner_text("#handoffPreview"))
            page.click("#waterPlus")
            page.wait_for_timeout(100)
            check("water.plus", "물 + → 5컵 (카운터·통계)", page.inner_text("#waterVal") == "5컵" and page.inner_text("#statWater") == "5컵")
            page.click("#waterMinus")
            page.click("#waterMinus")
            page.wait_for_timeout(120)
            check("water.minus", "물 − → 3컵 · 목표까지 3컵 남음 · 요약 반영",
                  page.inner_text("#waterVal") == "3컵" and "3컵 남았어요" in page.inner_text("#waterGoal")
                  and "물 3컵" in page.inner_text("#handoffPreview"), page.inner_text("#waterGoal"))
            page.click("#waterPlus")
            page.wait_for_timeout(100)
            check("water.back", "물 + → 4컵 복귀", page.inner_text("#waterVal") == "4컵")
            page.click("#waterPlus")
            page.click("#waterPlus")
            page.click("#waterPlus")
            page.wait_for_timeout(100)
            check("water.goal", "목표 6컵 달성 문구 · 진행 막대 100%",
                  "달성" in page.inner_text("#waterGoal") and page.evaluate("() => document.getElementById('waterBar').style.width") == "100%")
            page.click("#waterMinus")
            page.click("#waterMinus")
            page.click("#waterMinus")
            page.wait_for_timeout(100)
            check("water.restore", "물 7컵 → 3번 빼서 4컵 복귀", page.inner_text("#waterVal") == "4컵", page.inner_text("#waterVal"))

            # 특이사항 메모
            page.fill("#moodInput", "아침 어지러움 호소, 오후 산책 후 안정")
            page.wait_for_timeout(120)
            check("mood.summary", "특이사항 메모 → 요약 컨디션 줄 반영", "• 컨디션: 아침 어지러움 호소, 오후 산책 후 안정" in page.inner_text("#handoffPreview"))
            check("mood.saved", "메모 localStorage 저장", page.evaluate("() => localStorage.getItem('parentcare.v1.mood')") == "아침 어지러움 호소, 오후 산책 후 안정")

            # 5줄 요약 · 복사
            summary = page.inner_text("#handoffPreview")
            lines = summary.split("\n")
            check("summary.five_lines", "인수인계 요약 정확히 5줄", len(lines) == 5, len(lines))
            check("summary.line1", "1줄: [M/D(요일) 부모님 돌봄 인수인계] 헤더", re.match(r"^\[\d{1,2}/\d{1,2}\(.\) 부모님 돌봄 인수인계\]$", lines[0]) is not None, lines[0] if lines else "")
            check("summary.bullets", "2~5줄: 복약 · 식사·수분 · 컨디션 · 다음 진료",
                  len(lines) == 5 and lines[1].startswith("• 복약:") and lines[2].startswith("• 식사·수분:") and lines[3].startswith("• 컨디션:") and lines[4].startswith("• 다음 진료:"))
            check("summary.next_line", "다음 진료 줄에 예약일·병원·D-day·실손 대기 포함",
                  "2026-12-30 (내과 정기진료)" in lines[4] and "실손 대기 54,000원 (2건)" in lines[4], lines[4] if len(lines) > 4 else "")

            page.click("#copyHandoff")
            page.wait_for_timeout(350)
            toast = page.inner_text("#copyToast")
            clip = page.evaluate("() => navigator.clipboard.readText()")
            check("copy.toast", "복사 버튼 → 성공 안내 문구", "복사했어요" in toast, toast)
            check("copy.clipboard", "클립보드에 5줄 요약과 동일한 텍스트", clip.strip() == summary.strip(), clip[:80])

            # 탭 전환
            page.click("#tab-hospital")
            page.wait_for_timeout(200)
            check("tabs.hospital", "병원·의료비 탭 전환 (aria-selected · 패널 표시)",
                  page.is_visible("#panel-hospital") and not page.is_visible("#panel-today")
                  and page.get_attribute("#tab-hospital", "aria-selected") == "true" and page.get_attribute("#tab-today", "aria-selected") == "false")
            check("tabs.session", "활성 탭 sessionStorage 저장", page.evaluate("() => sessionStorage.getItem('parentcare.v1.tab')") == "hospital")

            # D-day (예약일 2026-12-30 기준 기대값은 실행일 날짜에 맞춰 계산)
            today_iso = page.evaluate("() => { const d = new Date(); const p = n => String(n).padStart(2,'0'); return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate()); }")
            today_dt = datetime.strptime(today_iso, "%Y-%m-%d")
            delta_default = (datetime(2026, 12, 30) - today_dt).days
            if delta_default > 0:
                expected_default, expected_state = "D-%d" % delta_default, "upcoming"
            elif delta_default == 0:
                expected_default, expected_state = "D-day (오늘)", "today"
            else:
                expected_default, expected_state = "D+%d (지난 진료)" % -delta_default, "past"
            check("dday.default", f"기본 예약일 D-day 배지 (2026-12-30 → {expected_default})", page.inner_text("#ddayText") == expected_default and page.get_attribute("#ddayText", "data-dday") == expected_state, page.inner_text("#ddayText"))
            page.fill("#nextDate", today_iso)
            page.wait_for_timeout(120)
            check("dday.today", "예약일 = 오늘 → D-day (오늘)", page.inner_text("#ddayText") == "D-day (오늘)" and page.get_attribute("#ddayText", "data-dday") == "today", page.inner_text("#ddayText"))
            page.fill("#nextDate", (today_dt + timedelta(days=1)).strftime("%Y-%m-%d"))
            page.wait_for_timeout(120)
            check("dday.tomorrow", "예약일 = 내일 → D-1", page.inner_text("#ddayText") == "D-1")
            page.fill("#nextDate", (today_dt - timedelta(days=1)).strftime("%Y-%m-%d"))
            page.wait_for_timeout(120)
            check("dday.past", "예약일 = 어제 → D+1 (지난 진료)", page.inner_text("#ddayText") == "D+1 (지난 진료)" and page.get_attribute("#ddayText", "data-dday") == "past", page.inner_text("#ddayText"))
            page.fill("#nextDate", "2026-12-30")
            page.wait_for_timeout(150)
            expected_dday = "D-%d" % (datetime(2026, 12, 30) - today_dt).days
            check("dday.restore", f"예약일 2026-12-30 복원 → {expected_dday}", page.inner_text("#ddayText") == expected_dday, page.inner_text("#ddayText"))

            page.fill("#nextClinic", "정형외과 재진")
            page.wait_for_timeout(120)
            check("clinic.summary", "병원·진료과 변경 → 요약 반영", "2026-12-30 (정형외과 재진)" in page.inner_text("#handoffPreview"))
            page.fill("#visitQuestions", "1. 무릎 주사 일정\n2. 혈압약 부작용")
            page.wait_for_timeout(120)
            check("questions.saved", "의사 질문 메모 localStorage 저장", page.evaluate("() => localStorage.getItem('parentcare.v1.visit_questions')") == "1. 무릎 주사 일정\n2. 혈압약 부작용")

            # 병원비 · 실손
            exp_count = page.locator("#expenseList .expense-item").count()
            check("exp.default_list", "병원비 기본 3건 + 합계 문구", exp_count == 3 and page.inner_text("#expenseSummary") == "총 118,000원 · 미청구 54,000원", page.inner_text("#expenseSummary"))
            check("exp.pills", "상태 배지: 실손 대기 2건 · 청구 완료 1건",
                  page.locator("#expenseList .status-pill.pending").count() == 2 and page.locator("#expenseList .status-pill.done").count() == 1)
            page.click("#expenseList .expense-item:first-child .status-pill")
            page.wait_for_timeout(150)
            check("exp.toggle_done", "배지 탭 → 청구 완료 · 미청구 35,500원 · 통계 반영",
                  page.inner_text("#expenseSummary") == "총 118,000원 · 미청구 35,500원"
                  and page.inner_text("#statUnclaimed") == "35,500원"
                  and page.locator("#expenseList .status-pill.done").count() == 2, page.inner_text("#expenseSummary"))
            page.click("#expenseList .expense-item:first-child .status-pill")
            page.wait_for_timeout(150)
            check("exp.toggle_back", "다시 탭 → 실손 대기 복귀 · 미청구 54,000원", page.inner_text("#expenseSummary") == "총 118,000원 · 미청구 54,000원")

            page.fill("#expTitle", "약국 감기약")
            page.fill("#expAmount", "12000")
            page.click("#addExpBtn")
            page.wait_for_timeout(180)
            first_item = page.locator("#expenseList .expense-item").first.inner_text()
            check("exp.add", "내역 추가 → 4건 · 맨 위 표시 · 합계 130,000원 · 미청구 66,000원",
                  page.locator("#expenseList .expense-item").count() == 4 and "약국 감기약" in first_item and "12,000원" in first_item
                  and page.inner_text("#expenseSummary") == "총 130,000원 · 미청구 66,000원"
                  and page.inner_text("#statUnclaimed") == "66,000원", first_item.replace("\n", " | "))
            check("exp.add_saved", "추가 내역 localStorage 저장(4건)", page.evaluate("() => JSON.parse(localStorage.getItem('parentcare.v1.expenses') || '[]').length") == 4)
            page.click("#addExpBtn")
            page.wait_for_timeout(120)
            check("exp.invalid", "빈 항목 추가 시 안내 문구 · 건수 유지",
                  "입력해 주세요" in page.inner_text("#expFormMsg") and page.locator("#expenseList .expense-item").count() == 4)
            page.click("#expenseList .expense-item:first-child .expense-del")
            page.wait_for_timeout(150)
            check("exp.delete", "내역 삭제 → 3건 · 합계 복귀", page.locator("#expenseList .expense-item").count() == 3 and page.inner_text("#expenseSummary") == "총 118,000원 · 미청구 54,000원")

            # 응급 카드
            page.click("#tab-emergency")
            page.wait_for_timeout(200)
            check("emerg.tab", "응급 카드 탭 표시", page.is_visible("#panel-emergency") and page.get_attribute("#tab-emergency", "aria-selected") == "true")
            check("emerg.defaults", "응급 카드 기본값(성함·혈액형·알레르기 등)", page.input_value("#emName") == "어머니 (78세)" and page.input_value("#emBlood") == "O형 (Rh+)" and "페니실린" in page.input_value("#emAllergy"))
            check("emerg.alert", "응급 카드 상단 안내 + 하단 진단 대체 아님·119 문구",
                  "응급실 도착 시 30초" in page.inner_text(".emerg-alert")
                  and "의학적 진단·처방을 대신하지 않아요" in page.inner_text("#panel-emergency")
                  and "119" in page.inner_text("#panel-emergency"))
            check("emerg.call119", "119 전화 버튼 (tel:119 · 표시)", page.is_visible(".call119") and page.get_attribute(".call119", "href") == "tel:119")
            page.fill("#emAllergy", "페니실린 계열 주의, 아스피린 금기")
            page.wait_for_timeout(120)
            check("emerg.saved", "응급 카드 입력 localStorage 저장", page.evaluate("() => localStorage.getItem('parentcare.v1.em_allergy')") == "페니실린 계열 주의, 아스피린 금기")

            # 가이드 자리 (활성) · 쿠팡 자리 (비활성)
            check("guide.active_state", "가이드 자리: data-slot-state=active · 링크 카드 1개 표시",
                  page.get_attribute("#guideSlot", "data-slot-state") == "active"
                  and page.locator("#guideSlot a.guide-card").count() == 1 and page.is_visible("#guideSlot a.guide-card"))
            ga = page.locator("#guideSlot a.guide-card")
            check("guide.link", "가이드 카드: href=크티 135766 · target=_blank · rel=noopener(스폰서 아님)",
                  ga.get_attribute("href") == GUIDE_URL and ga.get_attribute("target") == "_blank" and ga.get_attribute("rel") == "noopener")
            guide_text = page.inner_text("#guideSlot")
            check("guide.content", "가이드 카드 문구: 상품명 · 9,900원 · A4 PDF 18쪽 + 엑셀 5시트 · CTA",
                  "부모님 돌봄·병원 기록 노트" in guide_text and "9,900원" in guide_text
                  and "A4 PDF 18쪽 + 자동계산 엑셀 5시트" in guide_text and "실전 가이드 살펴보기" in guide_text, guide_text)
            check("guide.one_line_plain", "가이드 카드: 담백한 1줄 안내(불릿 없음) · 쿠팡 파트너스 문구 없음",
                  page.locator("#guideSlot .guide-bullets").count() == 0 and "쿠팡 파트너스" not in guide_text
                  and "sponsored" not in (ga.get_attribute("rel") or ""), guide_text)
            check("guide.meta_note", "가이드 카드 하단: 구매 즉시 다운로드 · 일부 AI로 제작 · KJI 출판",
                  "구매 즉시 다운로드" in guide_text and "일부 AI로 제작" in guide_text and "KJI 출판" in guide_text, guide_text)
            check("guide.placeholder_removed", "가이드 자리: '준비 중' 안내 없음(활성 상태)",
                  "실전 풀키트 준비 중" not in guide_text and page.locator("#guideSlot .guide-soon").count() == 0)
            check("coupang.hidden", "쿠팡 배너 자리: 기본 숨김(비활성) · 빈 내용",
                  page.get_attribute("#coupangSlot", "data-slot-state") == "hidden" and page.locator("#coupangSlot").is_hidden() and page.inner_text("#coupangSlot").strip() == "")
            check("page.no_ad_link", "페이지 전체에 AI 진단기·쿠팡 링크 없음",
                  page.locator('a[href*="ai-income-finder"], a[href*="coupang"]').count() == 0)

            # FAQ
            faq_count = page.locator(".faq-list details").count()
            check("faq.count", "화면 FAQ 8문항", faq_count == 8, faq_count)
            page.click(".faq-list details:first-child summary")
            page.wait_for_timeout(150)
            check("faq.open", "FAQ 항목 펼치면 답변 표시", page.locator(".faq-list details").first.get_attribute("open") is not None
                  and "localStorage" in page.inner_text(".faq-list details:first-child p"))

            # 저장 전용 확인
            check("privacy.cookies", "쿠키 0건 (저장은 localStorage만)", len(ctx.cookies()) == 0 and page.evaluate("() => document.cookie") == "")
            check("privacy.localstorage_only", "저장된 키가 모두 parentcare.v1. 접두사", page.evaluate("""() => {
                const ks = []; for (let i = 0; i < localStorage.length; i++) ks.push(localStorage.key(i));
                return ks.length >= 5 && ks.every(k => k.startsWith('parentcare.v1.'));
            }"""))

            # ---- 새로고침 후 유지 ----
            page.reload(wait_until="load")
            page.wait_for_timeout(350)
            check("reload.tab_restore", "새로고침 후 마지막 탭(응급 카드) 유지", page.is_visible("#panel-emergency"))
            check("reload.emerg", "새로고침 후 응급 카드 입력 유지", page.input_value("#emAllergy") == "페니실린 계열 주의, 아스피린 금기")
            page.click("#tab-today")
            page.wait_for_timeout(200)
            check("reload.med", "새로고침 후 복약 체크 유지 (2/3)", page.inner_text("#statMed") == "2/3" and page.locator("#medList .med-row.done").count() == 2)
            check("reload.meal_water", "새로고침 후 식사·수분 유지 (반 그릇 · 4컵)",
                  page.locator("#mealChips .chip.selected").inner_text().strip() == "반 그릇" and page.inner_text("#waterVal") == "4컵")
            check("reload.mood", "새로고침 후 특이사항 메모 유지", page.input_value("#moodInput") == "아침 어지러움 호소, 오후 산책 후 안정")
            check("reload.expenses", "새로고침 후 병원비 내역·합계 유지 (3건 · 54,000원)",
                  page.locator("#expenseList .expense-item").count() == 3 and page.inner_text("#statUnclaimed") == "54,000원")
            page.click("#tab-hospital")
            page.wait_for_timeout(200)
            check("reload.hospital", "새로고침 후 예약일·진료과·질문 메모 유지",
                  page.input_value("#nextDate") == "2026-12-30" and page.input_value("#nextClinic") == "정형외과 재진"
                  and "무릎 주사 일정" in page.input_value("#visitQuestions"))
            check("reload.summary", "새로고침 후 5줄 요약 동일하게 재생성", len(page.inner_text("#handoffPreview").split("\n")) == 5 and "정형외과 재진" in page.inner_text("#handoffPreview"))

            # ---- 스크린샷 (데스크톱) ----
            page.click("#tab-today")
            page.wait_for_timeout(250)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(150)
            page.screenshot(path=os.path.join(PREVIEWS, "landing.png"))
            page.screenshot(path=os.path.join(DOWNLOADS, "parent_care_log_desktop.png"))
            page.screenshot(path=os.path.join(PREVIEWS, "full_desktop.png"), full_page=True)
            page.click("#tab-hospital")
            page.wait_for_timeout(250)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(100)
            page.screenshot(path=os.path.join(PREVIEWS, "hospital.png"))
            page.click("#tab-emergency")
            page.wait_for_timeout(250)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(100)
            page.screenshot(path=os.path.join(PREVIEWS, "emergency.png"))
            page.click("#tab-today")
            page.wait_for_timeout(200)

            # 날짜가 바뀌면 복약 체크는 새로 시작 (어제 완료는 오늘로 세지 않음)
            page.evaluate("() => localStorage.setItem('parentcare.v1.med_done', JSON.stringify({'2000-01-01': {am: 1, noon: 1, pm: 1}}))")
            page.reload(wait_until="load")
            page.wait_for_timeout(300)
            check("med.daily_reset", "어제 완료한 복약은 오늘 체크로 세지 않음 (0/3)", page.inner_text("#statMed") == "0/3" and page.locator("#medList .med-row.done").count() == 0)

            check("desktop.console", "데스크톱 콘솔 에러 0", not tracker.console_errors, tracker.console_errors[:4])
            check("desktop.pageerror", "데스크톱 페이지 예외 0", not tracker.page_errors, tracker.page_errors[:4])
            check("desktop.external_requests", "데스크톱 외부 네트워크 요청 0", not tracker.external_requests, tracker.external_requests[:4])
            check("desktop.failed_requests", "데스크톱 리소스 실패 0", not tracker.failed_requests, tracker.failed_requests[:4])
            ctx.close()

            # ================= config.js 슬롯 모의 활성 =================
            mock_cfg = f"""
window.PARENT_CARE_CONFIG = {{
  siteName: '안심돌봄노트', siteTagline: '부모님 돌봄·병원 기록 정리기', siteUrl: '{DEPLOY_URL}',
  guide: {{ enabled: true, showPlaceholder: true, badge: '실전 가이드', title: '함께 보면 좋은 실전 가이드', description: '테스트 설명', placeholderNote: '실전 풀키트 준비 중', bullets: ['병원비 정산 체크리스트', '인수인계 엑셀'], priceLabel: '9,900원', priceNote: 'PDF + 엑셀', ctaLabel: '실전 가이드 살펴보기', url: '{MOCK_GUIDE_URL}', rel: 'noopener' }},
  coupangBanner: {{ enabled: true, badge: '쿠팡 파트너스', title: '부모님 돌봄 준비물', description: '테스트 상품 설명', imageUrl: '', ctaLabel: '쿠팡에서 보기', url: '{MOCK_COUPANG_URL}', disclosure: '{DISCLOSURE}' }}
}};"""
            sctx = browser.new_context(viewport={"width": 1280, "height": 900})
            sp = sctx.new_page()
            sp.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript", body=mock_cfg))
            stracker = ConsoleTracker(origin)
            stracker.attach(sp, "slots")
            sp.goto(base + "/", wait_until="load")
            sp.wait_for_timeout(350)
            check("slots.mock_guide_active", "모의 활성: 가이드 링크 카드 노출 (data-slot-state=active)",
                  sp.get_attribute("#guideSlot", "data-slot-state") == "active" and sp.locator("#guideSlot a.guide-card").count() == 1 and sp.is_visible("#guideSlot a.guide-card"))
            a = sp.locator("#guideSlot a.guide-card")
            check("slots.mock_guide_link", "가이드 카드: href · target=_blank · rel=noopener",
                  a.get_attribute("href") == MOCK_GUIDE_URL and a.get_attribute("target") == "_blank" and a.get_attribute("rel") == "noopener")
            gtxt = sp.inner_text("#guideSlot")
            check("slots.mock_guide_content", "가이드 카드: 제목 · 가격 · bullets · CTA 표시",
                  "함께 보면 좋은 실전 가이드" in gtxt and "9,900원" in gtxt and "병원비 정산 체크리스트" in gtxt and "실전 가이드 살펴보기" in gtxt)
            check("slots.mock_coupang_active", "모의 활성: 쿠팡 배너 노출", sp.get_attribute("#coupangSlot", "data-slot-state") == "active" and sp.locator("#coupangSlot a.coupang-card").is_visible())
            c = sp.locator("#coupangSlot a.coupang-card")
            check("slots.mock_coupang_link", "쿠팡 카드: href · rel(noopener sponsored) · 대가성 문구",
                  c.get_attribute("href") == MOCK_COUPANG_URL and "noopener" in (c.get_attribute("rel") or "") and "sponsored" in (c.get_attribute("rel") or "")
                  and sp.inner_text("#coupangSlot .disclosure") == DISCLOSURE)
            check("slots.mock_disclosure_size", "쿠팡 대가성 문구 11px 회색 캡션",
                  sp.evaluate("() => getComputedStyle(document.querySelector('#coupangSlot .disclosure')).fontSize") == "11px")
            sp.screenshot(path=os.path.join(PREVIEWS, "slots_active.png"), full_page=True)
            check("slots.console", "슬롯 활성 콘솔 에러 0", not stracker.console_errors, stracker.console_errors[:4])
            sctx.close()

            # ================= 빈 노트 / 예시 데이터 되돌리기 =================
            rctx = browser.new_context(viewport={"width": 1280, "height": 900})
            rp = rctx.new_page()
            rp.on("dialog", lambda d: d.accept())
            rp.goto(base + "/", wait_until="load")
            rp.wait_for_timeout(300)
            rp.click("#clearAll")
            wait_reload(rp)
            check("reset.blank_stats", "빈 노트로 시작: 복약 0/0 · 수분 0컵 · 실손 0원",
                  rp.inner_text("#statMed") == "0/0" and rp.inner_text("#statWater") == "0컵" and rp.inner_text("#statUnclaimed") == "0원",
                  f"{rp.inner_text('#statMed')} / {rp.inner_text('#statWater')} / {rp.inner_text('#statUnclaimed')}")
            check("reset.blank_fields", "빈 노트로 시작: 메모·예약일·응급 카드 비움 + 안내 문구",
                  rp.input_value("#moodInput") == "" and rp.input_value("#nextDate") == "" and rp.input_value("#emName") == ""
                  and rp.inner_text("#ddayText") == "날짜 미정" and "미정" in rp.inner_text("#handoffPreview")
                  and "아직 기록한 병원비가 없어요" in rp.inner_text("#expenseList") and "등록된 약이 아직 없어요" in rp.inner_text("#medList"))
            rp.click("#resetExamples")
            wait_reload(rp)
            check("reset.examples", "예시 데이터로 되돌리기: 3/3 항목 · 54,000원 · 예시 체험 상태 복귀",
                  rp.inner_text("#statMed") == "0/3" and rp.inner_text("#statUnclaimed") == "54,000원"
                  and rp.get_attribute("#dataState", "data-state") == "example")
            rctx.close()

            # ================= mobile 390 =================
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            mp = mctx.new_page()
            mtracker = ConsoleTracker(origin)
            mtracker.attach(mp, "mobile")
            mp.goto(base + "/", wait_until="load")
            mp.wait_for_timeout(350)
            no_overflow(mp, "today")
            check("mobile.guide_active", "모바일 390 가이드 카드 표시 · 크티 135766 링크 · 가로 넘침 없음",
                  mp.get_attribute("#guideSlot", "data-slot-state") == "active"
                  and mp.locator("#guideSlot a.guide-card").is_visible()
                  and mp.locator("#guideSlot a.guide-card").get_attribute("href") == GUIDE_URL
                  and "9,900원" in mp.inner_text("#guideSlot"))
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_today.png"))
            mp.screenshot(path=os.path.join(DOWNLOADS, "parent_care_log_mobile.png"))
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_full.png"), full_page=True)

            heights = []
            heights += mp.evaluate("""() => Array.from(document.querySelectorAll('.tab, .btn, .chip, .round-btn, .med-row, .text-btn')).filter(e => e.offsetParent !== null).map(e => Math.round(e.getBoundingClientRect().height))""")
            check("mobile.touch_today", "모바일 터치 영역 44px 이상 (오늘 돌봄 탭)", all(h >= 44 for h in heights), sorted(heights)[:5])

            mp.click("#medList .med-row:first-child")
            mp.click('#mealChips .chip[data-meal="거의 못 드심"]')
            mp.wait_for_timeout(150)
            no_overflow(mp, "today_changed")
            check("mobile.interaction", "모바일에서 복약·식사 조작 → 요약 반영",
                  "1/3 완료" in mp.inner_text("#handoffPreview") and "거의 못 드심" in mp.inner_text("#handoffPreview"))
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_handoff.png"), full_page=True)

            mp.click("#tab-hospital")
            mp.wait_for_timeout(250)
            no_overflow(mp, "hospital")
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_hospital.png"), full_page=True)
            heights2 = mp.evaluate("""() => Array.from(document.querySelectorAll('.status-pill, .expense-del, .btn, .text-btn')).filter(e => e.offsetParent !== null).map(e => Math.round(e.getBoundingClientRect().height))""")
            check("mobile.touch_hospital", "모바일 터치 영역 40px 이상 (병원·의료비 탭)", all(h >= 40 for h in heights2), sorted(heights2)[:5])

            mp.click("#tab-emergency")
            mp.wait_for_timeout(250)
            no_overflow(mp, "emergency")
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_emergency.png"), full_page=True)
            heights3 = mp.evaluate("""() => Array.from(document.querySelectorAll('.call119, .btn, input, textarea')).filter(e => e.offsetParent !== null).map(e => Math.round(e.getBoundingClientRect().height))""")
            check("mobile.touch_emergency", "모바일 터치 영역 50px 이상 (응급 카드 탭)", all(h >= 50 for h in heights3), sorted(heights3)[:5])

            mp.eval_on_selector_all("details", "els => els.forEach(d => d.open = true)")
            mp.wait_for_timeout(200)
            no_overflow(mp, "faq_open")
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_faq.png"), full_page=True)

            fonts = mp.evaluate("""() => ({ body: getComputedStyle(document.body).fontSize, med: getComputedStyle(document.querySelector('.med-name')).fontSize, tab: getComputedStyle(document.querySelector('.tab')).fontSize, title: getComputedStyle(document.querySelector('.card-title')).fontSize })""")
            check("mobile.readable_fonts", "모바일 큰 글씨 (body 17px · 카드 제목 20px)", fonts["body"] == "17px" and fonts["title"] == "20px", fonts)
            check("mobile.console", "모바일 콘솔 에러 0", not mtracker.console_errors, mtracker.console_errors[:4])
            check("mobile.pageerror", "모바일 페이지 예외 0", not mtracker.page_errors, mtracker.page_errors[:4])
            check("mobile.external_requests", "모바일 외부 네트워크 요청 0", not mtracker.external_requests, mtracker.external_requests[:4])
            check("mobile.failed_requests", "모바일 리소스 실패 0", not mtracker.failed_requests, mtracker.failed_requests[:4])
            mctx.close()

            # ================= OG image & preview files =================
            og_path = os.path.join(PREVIEWS, "og.png")
            make_og_image(browser, og_path)
            from PIL import Image
            im = Image.open(og_path)
            check("preview.og", "OG 이미지 previews/og.png (1200×630)", im.size == (1200, 630) and os.path.getsize(og_path) > 8000, f"{im.size} {os.path.getsize(og_path)}b")
            for f in ["landing.png", "full_desktop.png", "hospital.png", "emergency.png", "mobile_today.png", "mobile_hospital.png", "mobile_emergency.png", "mobile_full.png", "slots_active.png"]:
                check("preview." + f.replace(".", "_"), f"스크린샷 previews/{f}", os.path.exists(os.path.join(PREVIEWS, f)) and os.path.getsize(os.path.join(PREVIEWS, f)) > 3000)
            for f in ["parent_care_log_desktop.png", "parent_care_log_mobile.png"]:
                p = os.path.join(DOWNLOADS, f)
                check("downloads." + f.replace(".", "_"), f"스크린샷 downloads/{f}", os.path.exists(p) and os.path.getsize(p) > 3000)

            browser.close()
    finally:
        proc.terminate()

    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    metrics["passed"] = passed
    metrics["total"] = total
    report = {"tool": "parent-care-log", "date": TODAY, "passed": passed, "total": total,
              "failed": [r for r in results if not r["ok"]], "results": results, "metrics": metrics}
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(f"\n== {passed}/{total} passed ==")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
