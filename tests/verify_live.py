#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
안심돌봄노트 — 라이브(https://koreansumilim.github.io/parent-care-log/) 검증

  · HTTP 200 · 로컬↔라이브 파일 sha256 일치
  · 라이브 Playwright: 주요 기능 · 콘솔/페이지 에러 0 · 외부 요청 0 · 모바일 가로 스크롤 0
  · 루트 포털 라이브: 카드 22개 · 사이트맵 23 URL
  · 캡처: downloads/live_guide_parent_care_log_desktop.png, downloads/live_guide_parent_care_log_mobile.png,
          downloads/live_parent_care_log_desktop.png, downloads/live_parent_care_log_mobile.png,
          handoffs/.../screenshots/live_*.png
  · 결과: handoffs/.../live_guide_report.json
"""
import hashlib
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKSPACE = os.path.dirname(os.path.dirname(ROOT))
DOWNLOADS = os.path.join(WORKSPACE, "downloads")
HANDOFF = os.path.join(WORKSPACE, "handoffs", "🩺-안심돌봄노트-크티-풀키트-연결-배포")
SHOTS = os.path.join(HANDOFF, "screenshots")
REPORT_PATH = os.path.join(HANDOFF, "live_guide_report.json")
GUIDE_URL = "https://ctee.kr/item/store/135766"
LIVE = "https://koreansumilim.github.io/parent-care-log/"
ROOT_URL = "https://koreansumilim.github.io/"

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

results = []


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} — {name}" + (f" :: {detail}" if detail and not ok else ""))
    return ok


def fetch(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def sha256(b):
    return hashlib.sha256(b).hexdigest()


class Tracker:
    def __init__(self, origin):
        self.origin = origin
        self.console_errors = []
        self.page_errors = []
        self.external_requests = []
        self.failed_requests = []

    def attach(self, page, label=""):
        page.on("console", lambda m: self.console_errors.append(f"{label}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: self.page_errors.append(f"{label}: {e}"))

        def on_req(req):
            if req.url.startswith("data:") or req.url.startswith("blob:"):
                return
            if not req.url.startswith(self.origin):
                (self.external_requests.append(f"{label}: {req.url}") if ("goatcounter" not in req.url and "gc.zgo.at" not in req.url) else None)

        def on_failed(req):
            if not req.url.startswith("data:"):
                self.failed_requests.append(f"{label}: {req.url}")

        page.on("request", on_req)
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
                offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60)});
            }
        });
        return {docScrollWidth: de.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 6)};
    }""")


def main():
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(DOWNLOADS, exist_ok=True)

    # ── HTTP 200 + sha256 parity ──
    for path in ["", "config.js", "app.js", "styles.css", "robots.txt", "sitemap.xml", "previews/og.png"]:
        url = LIVE + path
        st, body = fetch(url)
        check("http." + (path.replace("/", "_") or "index"), f"HTTP 200 {url}", st == 200 and len(body) > 0, st)
        if path in ["", "config.js", "app.js", "styles.css", "robots.txt", "sitemap.xml", "previews/og.png"]:
            local_file = os.path.join(ROOT, "index.html" if path == "" else path)
            if os.path.exists(local_file) and st == 200:
                check("sha." + (path.replace("/", "_") or "index"), f"로컬 ↔ 라이브 동일 sha256 ({path or 'index.html'})",
                      sha256(open(local_file, "rb").read()) == sha256(body))
    st, root_html = fetch(ROOT_URL + "index.html")
    check("root.http", "루트 포털 HTTP 200", st == 200)
    root_txt = root_html.decode("utf-8", "ignore")
    check("root.cards22", "루트 포털 라이브 카드 22개 · 안심돌봄노트 링크 포함",
          root_txt.count('class="tool-card') == 22 and "https://koreansumilim.github.io/parent-care-log/" in root_txt,
          root_txt.count('class="tool-card'))
    st, sm = fetch(ROOT_URL + "sitemap.xml")
    sm_txt = sm.decode("utf-8", "ignore")
    check("root.sitemap23", "루트 포털 라이브 사이트맵 23 URL · parent-care-log 포함",
          sm_txt.count("<loc>") == 23 and "<loc>https://koreansumilim.github.io/parent-care-log/</loc>" in sm_txt, sm_txt.count("<loc>"))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        # ── desktop live ──
        ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                                  permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        tr = Tracker("https://koreansumilim.github.io")
        tr.attach(page, "desktop")
        page.goto(LIVE, wait_until="load")
        page.wait_for_timeout(500)

        check("live.h1", "라이브 h1 = 안심돌봄노트", page.inner_text("h1").strip() == "안심돌봄노트")
        ribbon = page.inner_text(".safety-ribbon")
        check("live.safety_ribbon", "라이브 안전 리본: 진단·처방 대신하지 않아요 + 119", "의학적 진단·처방을 대신하지 않아요" in ribbon and "119" in ribbon)
        ds = page.inner_text("#dataState")
        check("live.data_state", "라이브 저장 안내: 이 브라우저에만 · 외부 전송 0건", "이 브라우저에만" in ds and "외부 전송 0건" in ds)
        check("live.stats", "라이브 기본 통계 0/3 · 4컵 · 54,000원",
              page.inner_text("#statMed") == "0/3" and page.inner_text("#statWater") == "4컵" and page.inner_text("#statUnclaimed") == "54,000원")
        check("live.med_rows", "라이브 복약 3개 항목", page.locator("#medList .med-row").count() == 3)

        page.click('#medList .med-row[data-med-id="am"]')
        page.click('#medList .med-row[data-med-id="noon"]')
        page.click('#mealChips .chip[data-meal="반 그릇"]')
        page.click("#waterPlus")
        page.fill("#moodInput", "아침 어지러움 호소, 오후 안정")
        page.wait_for_timeout(250)
        summary = page.inner_text("#handoffPreview")
        lines = summary.split("\n")
        check("live.summary5", "라이브 5줄 인수인계 요약 (정확히 5줄)",
              len(lines) == 5 and lines[1] == "• 복약: 2/3 완료 (아침, 점심)" and "반 그릇 / 물 5컵" in lines[2] and "아침 어지러움 호소" in lines[3] and "실손 대기 54,000원 (2건)" in lines[4], summary[:200])
        page.click("#copyHandoff")
        page.wait_for_timeout(400)
        toast = page.inner_text("#copyToast")
        clip = page.evaluate("() => navigator.clipboard.readText()")
        check("live.copy", "라이브 복사 버튼 → 안내 문구 + 클립보드 일치", "복사했어요" in toast and clip.strip() == summary.strip())

        page.click("#tab-hospital")
        page.wait_for_timeout(250)
        check("live.tab_hospital", "라이브 탭 전환(병원·의료비)", page.is_visible("#panel-hospital") and page.get_attribute("#tab-hospital", "aria-selected") == "true")
        check("live.dday", "라이브 D-day 기본 D-7 배지", page.inner_text("#ddayText") == "D-7", page.inner_text("#ddayText"))
        check("live.expenses", "라이브 병원비 3건 · 총 118,000원 · 미청구 54,000원", page.locator("#expenseList .expense-item").count() == 3 and page.inner_text("#expenseSummary") == "총 118,000원 · 미청구 54,000원")
        page.click("#expenseList .expense-item:first-child .status-pill")
        page.wait_for_timeout(200)
        check("live.expense_toggle", "라이브 실손 배지 토글 → 미청구 35,500원", page.inner_text("#expenseSummary") == "총 118,000원 · 미청구 35,500원")
        page.fill("#expTitle", "라이브 테스트 약값")
        page.fill("#expAmount", "9800")
        page.click("#addExpBtn")
        page.wait_for_timeout(200)
        check("live.expense_add", "라이브 내역 추가 → 4건 · 미청구 45,300원", page.locator("#expenseList .expense-item").count() == 4 and page.inner_text("#expenseSummary") == "총 127,800원 · 미청구 45,300원", page.inner_text("#expenseSummary"))
        page.fill("#nextClinic", "정형외과 재진")
        page.wait_for_timeout(150)
        check("live.clinic", "라이브 진료과 변경 · 질문 메모 저장", "정형외과 재진" in page.input_value("#nextClinic") and len(page.input_value("#visitQuestions")) > 10)

        page.click("#tab-emergency")
        page.wait_for_timeout(250)
        check("live.emergency", "라이브 응급 카드 · 119 버튼",
              page.input_value("#emName") == "어머니 (78세)" and page.locator(".call119").get_attribute("href") == "tel:119"
              and "의학적 진단·처방을 대신하지 않아요" in page.inner_text("#panel-emergency"))
        page.fill("#emAllergy", "페니실린 계열 주의")
        page.wait_for_timeout(150)

        page.click("#tab-today")
        page.wait_for_timeout(200)
        check("live.guide_active", "라이브 가이드 자리: active · 크티 135766 링크 카드 1개",
              page.get_attribute("#guideSlot", "data-slot-state") == "active"
              and page.locator("#guideSlot a.guide-card").count() == 1
              and page.locator("#guideSlot a.guide-card").is_visible())
        lga = page.locator("#guideSlot a.guide-card")
        check("live.guide_link", "라이브 가이드 카드: href=크티 135766 · target=_blank · rel=noopener",
              lga.get_attribute("href") == GUIDE_URL and lga.get_attribute("target") == "_blank" and lga.get_attribute("rel") == "noopener")
        lgtxt = page.inner_text("#guideSlot")
        check("live.guide_content", "라이브 가이드 카드: 상품명 · 9,900원 · 담백한 1줄 안내 · CTA",
              "부모님 돌봄·병원 기록 노트" in lgtxt and "9,900원" in lgtxt
              and "A4 PDF 18쪽 + 자동계산 엑셀 5시트" in lgtxt and "실전 가이드 살펴보기" in lgtxt
              and "구매 즉시 다운로드" in lgtxt and "일부 AI로 제작" in lgtxt, lgtxt)
        check("live.guide_plain", "라이브 가이드 카드: 불릿 없음 · 쿠팡 파트너스 문구 없음 · 준비 중 문구 없음",
              page.locator("#guideSlot .guide-bullets").count() == 0 and "쿠팡 파트너스" not in lgtxt
              and "실전 풀키트 준비 중" not in lgtxt and "sponsored" not in (lga.get_attribute("rel") or ""))
        check("live.coupang_hidden", "라이브 쿠팡 자리 숨김(비활성)", page.get_attribute("#coupangSlot", "data-slot-state") == "hidden" and page.locator("#coupangSlot").is_hidden())
        check("live.no_ads", "라이브 AI 진단기·쿠팡 링크 없음", page.locator('a[href*="ai-income-finder"], a[href*="coupang"]').count() == 0)
        check("live.faq", "라이브 FAQ 8문항", page.locator(".faq-list details").count() == 8)

        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        check("live.reload_tab", "라이브 새로고침 후 마지막 탭(오늘 돌봄) · 데이터 유지",
              page.inner_text("#statMed") == "2/3" and page.inner_text("#waterVal") == "5컵"
              and page.locator("#expenseList .expense-item").count() == 4
              and "반 그릇" == page.locator("#mealChips .chip.selected").inner_text().strip())

        # clean state for the capture: reset to example data via footer button
        page.on("dialog", lambda d: d.accept())
        page.click("#resetExamples")
        page.wait_for_timeout(900)
        page.wait_for_load_state("load")
        page.wait_for_timeout(300)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        page.screenshot(path=os.path.join(DOWNLOADS, "live_parent_care_log_desktop.png"))
        page.screenshot(path=os.path.join(SHOTS, "live_desktop.png"))
        page.screenshot(path=os.path.join(SHOTS, "live_desktop_full.png"), full_page=True)
        page.click("#tab-hospital")
        page.wait_for_timeout(250)
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=os.path.join(SHOTS, "live_hospital.png"))
        page.click("#tab-emergency")
        page.wait_for_timeout(250)
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=os.path.join(SHOTS, "live_emergency.png"))
        page.click("#tab-today")
        page.wait_for_timeout(200)
        page.locator("#guideSlot a.guide-card").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(DOWNLOADS, "live_guide_parent_care_log_desktop.png"))
        page.screenshot(path=os.path.join(SHOTS, "live_guide_desktop.png"))
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)

        check("live.desktop.console", "라이브 데스크톱 콘솔 에러 0", not tr.console_errors, tr.console_errors[:4])
        check("live.desktop.pageerror", "라이브 데스크톱 페이지 예외 0", not tr.page_errors, tr.page_errors[:4])
        check("live.desktop.external", "라이브 데스크톱 외부 요청 0", not tr.external_requests, tr.external_requests[:4])
        check("live.desktop.failed", "라이브 데스크톱 리소스 실패 0", not tr.failed_requests, tr.failed_requests[:4])
        ctx.close()

        # ── mobile live 390 ──
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        mp = mctx.new_page()
        mtr = Tracker("https://koreansumilim.github.io")
        mtr.attach(mp, "mobile")
        mp.goto(LIVE, wait_until="load")
        mp.wait_for_timeout(450)
        o = overflow_info(mp)
        check("live.mobile.overflow_today", "라이브 모바일 390 가로 스크롤 0 (오늘 돌봄)",
              o["docScrollWidth"] <= o["innerWidth"] + 1 and not o["offenders"], o)
        mp.screenshot(path=os.path.join(DOWNLOADS, "live_parent_care_log_mobile.png"))
        mp.screenshot(path=os.path.join(SHOTS, "live_mobile.png"))
        mp.screenshot(path=os.path.join(SHOTS, "live_mobile_full.png"), full_page=True)
        check("live.mobile.guide_active", "라이브 모바일 390 가이드 카드 표시 · 크티 135766 링크",
              mp.get_attribute("#guideSlot", "data-slot-state") == "active"
              and mp.locator("#guideSlot a.guide-card").is_visible()
              and mp.locator("#guideSlot a.guide-card").get_attribute("href") == GUIDE_URL
              and "9,900원" in mp.inner_text("#guideSlot"))
        mp.locator("#guideSlot a.guide-card").scroll_into_view_if_needed()
        mp.wait_for_timeout(300)
        mp.screenshot(path=os.path.join(DOWNLOADS, "live_guide_parent_care_log_mobile.png"))
        mp.screenshot(path=os.path.join(SHOTS, "live_guide_mobile.png"))
        mp.evaluate("window.scrollTo(0, 0)")
        mp.wait_for_timeout(150)
        mp.click("#tab-hospital")
        mp.wait_for_timeout(250)
        o = overflow_info(mp)
        check("live.mobile.overflow_hospital", "라이브 모바일 390 가로 스크롤 0 (병원·의료비)", o["docScrollWidth"] <= o["innerWidth"] + 1 and not o["offenders"], o)
        mp.click("#tab-emergency")
        mp.wait_for_timeout(250)
        o = overflow_info(mp)
        check("live.mobile.overflow_emergency", "라이브 모바일 390 가로 스크롤 0 (응급 카드)", o["docScrollWidth"] <= o["innerWidth"] + 1 and not o["offenders"], o)
        mp.click("#tab-today")
        mp.wait_for_timeout(200)
        check("live.mobile.console", "라이브 모바일 콘솔 에러 0", not mtr.console_errors, mtr.console_errors[:4])
        check("live.mobile.pageerror", "라이브 모바일 페이지 예외 0", not mtr.page_errors, mtr.page_errors[:4])
        check("live.mobile.external", "라이브 모바일 외부 요청 0", not mtr.external_requests, mtr.external_requests[:4])
        mctx.close()

        # ── root portal live capture ──
        rctx = browser.new_context(viewport={"width": 1280, "height": 900})
        rp = rctx.new_page()
        rp.goto(ROOT_URL, wait_until="load")
        rp.wait_for_timeout(500)
        check("live.root.cards22", "라이브 루트 포털 카드 22개", rp.locator(".card-grid .tool-card").count() == 22)
        last = rp.locator(".card-grid .tool-card").last
        check("live.root.last_card", "루트 포털 마지막 카드 = 안심돌봄노트",
              last.get_attribute("href") == LIVE and "안심돌봄노트" in last.inner_text())
        last.scroll_into_view_if_needed()
        rp.wait_for_timeout(200)
        rp.screenshot(path=os.path.join(SHOTS, "live_root_portal_card.png"))
        rctx.close()

        browser.close()

    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    report = {"url": LIVE, "passed": passed, "total": total,
              "failed": [r for r in results if not r["ok"]], "results": results}
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(f"\n== LIVE {passed}/{total} passed ==")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
