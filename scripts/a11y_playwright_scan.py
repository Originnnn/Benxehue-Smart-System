#!/usr/bin/env python3
"""Phase 5 accessibility measurement harness (FR-P5-06 / FR-P5-08).

Suites (all run by default):

  axe      6 primary flows x 3 viewports (375x667, 768x1024, 1280x900)
           using axe-core 4.x injected in Chromium (Playwright).
           Also scans the two primary modal states (booking modal on home,
           image lightbox on kiosk detail) unless --no-modals is passed.
  scroll   mobile scroll assertions for /verify-contract + /verify-receipt
           at 375x667 (overflow, wheel, reach bottom, last block visible)
           plus a no-regression probe of the other public flows at 375.
  keyboard focus-trap + keyboard-only path for the two primary modals:
           Tab to opener -> Enter opens -> role=dialog / aria-modal /
           accessible name -> focus inside -> Tab/Shift+Tab trapped ->
           Esc closes -> focus restored -> scroll locked & restored.

Everything is written below --out-dir (default logs/checkpoint/p5):
  a11y_<tag>.json                 merged evidence (axe, axe_modals, scroll, keyboard)
  screens/<tag>/<flow>_<vw>.png   viewport screenshots (plus *_top/_bottom)

Exit code: 0 when every check in the suites that ran passed, 1 otherwise.

Usage:
  python scripts/a11y_playwright_scan.py --tag after
  python scripts/a11y_playwright_scan.py --suite axe --tag after --no-modals
  python scripts/a11y_playwright_scan.py --suite scroll --tag after
  python scripts/a11y_playwright_scan.py --suite keyboard --tag after
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import subprocess
import sys
import time
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = "http://127.0.0.1:8010"
DEFAULT_OUT = ROOT / "logs" / "checkpoint" / "p5"

FLOWS = [
    ("home", "/"),
    ("kiosk_detail", "/kiosks/1"),
    ("payment_lookup", "/tra-cuu-thanh-toan"),
    ("verify_contract", "/verify-contract/HD-2026-0001"),
    ("verify_receipt", "/verify-receipt/14f6b7e2-5eb5-4e4d-b39c-755ef5f9f975"),
    ("violation_lookup", "/portal/my-violations"),
]
DEFAULT_VIEWPORTS = "375x667,768x1024,1280x900"

# Anchor text that marks the last readable block of the two verify documents.
VERIFY_ANCHORS = {
    "verify_contract": "không có giá trị pháp lý",
    "verify_receipt": "Xác thực lúc",
}

AXE_RUN_JS = r"""
async () => {
  const r = await axe.run(document, { resultTypes: ['violations'] });
  return {
    version: (typeof axe.version === 'string' ? axe.version : null),
    violations: r.violations.map(v => ({
      id: v.id, impact: v.impact, help: v.help, description: v.description,
      helpUrl: v.helpUrl, tags: v.tags,
      nodes: v.nodes.map(n => ({target: n.target, html: n.html, impact: n.impact, failureSummary: n.failureSummary}))
    }))
  };
}
"""

# Snapshot of a modal root: visibility, dialog semantics, accessible name,
# focus containment and focusable inventory.
MODAL_STATE_JS = r"""
(sel) => {
  const root = document.querySelector(sel);
  if (!root) return {exists: false, visible: false};
  const cs = getComputedStyle(root);
  const rect = root.getBoundingClientRect();
  const visible = cs.display !== 'none' && cs.visibility !== 'hidden'
    && parseFloat(cs.opacity || '1') > 0 && rect.width > 0 && rect.height > 0;
  const dlg = root.matches('[role="dialog"]') ? root : (root.querySelector('[role="dialog"]') || root);
  const labelledby = (dlg.getAttribute('aria-labelledby') || '').trim();
  const lbTargets = labelledby ? labelledby.split(/\s+/).map(id => {
    const el = document.getElementById(id);
    return {id: id, exists: !!el, text: el ? (el.innerText || '').trim() : ''};
  }) : [];
  const labelText = lbTargets.map(t => t.text).join(' ').replace(/\s+/g, ' ').trim();
  const fsel = 'a[href], button:not([disabled]), input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
  const focusables = [...root.querySelectorAll(fsel)].filter(e => {
    const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  });
  const ae = document.activeElement;
  const info = el => el ? {tag: el.tagName, id: el.id || '',
    text: (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 60)} : null;
  const activeIndex = focusables.indexOf(ae);
  return {
    exists: true, visible: visible, display: cs.display, opacity: cs.opacity,
    role: dlg.getAttribute('role'), ariaModal: dlg.getAttribute('aria-modal'),
    ariaLabelledby: labelledby, labelledbyTargets: lbTargets,
    ariaLabel: dlg.getAttribute('aria-label') || '', labelText: labelText,
    focusableCount: focusables.length, active: info(ae), activeInside: !!(ae && root.contains(ae)),
    activeIndex: activeIndex
  };
}
"""

ACTIVE_STATE_JS = r"""
(sel) => {
  const root = document.querySelector(sel);
  if (!root) return {inside: false};
  const ae = document.activeElement;
  const fsel = 'a[href], button:not([disabled]), input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
  const focusables = [...root.querySelectorAll(fsel)].filter(e => {
    const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  });
  return {
    inside: !!(ae && root.contains(ae)),
    tag: ae ? ae.tagName : null, id: ae ? (ae.id || '') : '',
    index: focusables.indexOf(ae), count: focusables.length,
    text: ae ? (ae.innerText || ae.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 50) : ''
  };
}
"""

SCROLL_METRICS_JS = r"""
() => {
  const m = document.querySelector('main');
  const se = document.scrollingElement || document.documentElement;
  return {
    docSH: se.scrollHeight, docCH: se.clientHeight,
    bodySH: document.body.scrollHeight, bodyCH: document.body.clientHeight,
    mainSH: m ? m.scrollHeight : 0, mainCH: m ? m.clientHeight : 0,
    mainOY: m ? getComputedStyle(m).overflowY : null,
    mainTop: m ? Math.round(m.scrollTop) : 0,
    winY: Math.round(window.scrollY),
    innerH: window.innerHeight
  };
}
"""

SCROLL_TO_BOTTOM_AND_MEASURE_JS = r"""
(anchorText) => {
  const m = document.querySelector('main');
  if (m) m.scrollTop = m.scrollHeight;
  window.scrollTo(0, document.documentElement.scrollHeight);
  const se = document.scrollingElement || document.documentElement;
  const atBottomMain = m ? (m.scrollTop + m.clientHeight >= m.scrollHeight - 2) : false;
  const atBottomWin = (Math.round(window.scrollY) + window.innerHeight >= se.scrollHeight - 2);
  let anchor = null;
  if (anchorText) {
    const all = [...document.querySelectorAll('main *')].filter(e => (e.innerText || '').includes(anchorText));
    const deep = all.filter(e => ![...e.children].some(c => (c.innerText || '').includes(anchorText)));
    const el = deep.length ? deep[deep.length - 1] : (all.length ? all[all.length - 1] : null);
    if (el) {
      const r = el.getBoundingClientRect();
      anchor = {text: anchorText, selectorTag: el.tagName, cls: (el.className || '').toString().slice(0, 80),
                top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height)};
    }
  }
  return {mainTop: m ? Math.round(m.scrollTop) : 0, winY: Math.round(window.scrollY),
          docSH: se.scrollHeight, innerH: window.innerHeight,
          atBottomMain: atBottomMain, atBottomWin: atBottomWin, anchor: anchor};
}
"""

# Click a visible opener for the image lightbox (the img itself has inline onclick).
OPEN_IMAGE_JS = r"""
() => {
  const el = document.getElementById('main-image');
  if (!el) return false;
  el.click();
  return true;
}
"""

# Booking modal: open via the real global helper using an available kiosk from
# the page data. Used only for the axe modal-state scan (focus is tested separately).
OPEN_BOOKING_DIRECT_JS = r"""
() => {
  if (typeof window.openBookingModal !== 'function') return false;
  const list = (window.kiosksData || []).filter(k => k.status === 'available');
  const k = list.find(x => x.classification !== 'FACILITY') || list[0] || {id: 1, code: 'K-01', area: 10};
  window.openBookingModal(k.id, k.code, k.area || 0);
  return true;
}
"""

# Set up the booking modal opener the way a user would reach an available kiosk:
# at <lg switch the mobile view to the list, then click that kiosk card.
PREPARE_BOOKING_OPENER_JS = r"""
(isMobile) => {
  if (isMobile) {
    const btns = [...document.querySelectorAll('button')].filter(b => (b.innerText || '').includes('Danh sách quầy'));
    if (btns.length) btns[0].click();
  }
  const list = (window.kiosksData || []).filter(k => k.status === 'available');
  const k = list.find(x => x.classification !== 'FACILITY') || list[0];
  if (!k) return {ok: false, reason: 'no available kiosk in window.kiosksData'};
  const card = document.querySelector('.kiosk-list-item[data-id="' + k.id + '"]');
  if (!card) return {ok: false, reason: 'kiosk card not found for id ' + k.id};
  card.click();
  return {ok: true, kiosk: {id: k.id, code: k.code, status: k.status}};
}
"""


def _now():
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _git(*args):
    try:
        r = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True,
                           timeout=25, encoding="utf-8", errors="replace")
        return r.stdout.strip()
    except Exception:
        return ""


def git_meta():
    """HEAD + dirty counts for root and kiosk_rental submodule (evidence provenance)."""
    try:
        root_head = _git("rev-parse", "--short", "HEAD")
        sub_head = _git("-C", "kiosk_rental", "rev-parse", "--short", "HEAD")
        sub_status = _git("-C", "kiosk_rental", "status", "--porcelain")
        root_status = _git("status", "--porcelain")
        return {
            "root_head": root_head, "submodule_head": sub_head,
            "root_dirty_files": len([x for x in root_status.splitlines() if x.strip()]),
            "submodule_dirty_files": len([x for x in sub_status.splitlines() if x.strip()]),
        }
    except Exception:
        return {}


def parse_viewports(s: str):
    out = []
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        w, h = part.lower().split("x")
        out.append((int(w), int(h)))
    return out


def _new_context(browser, vw, vh):
    mobile = vw < 700
    return browser.new_context(viewport={"width": vw, "height": vh},
                               is_mobile=mobile, has_touch=mobile)


def _settle(page, timeout_ms=4000):
    """Wait for Alpine to initialise and finite CSS transitions to finish.

    Without this, axe can sample a mid-transition opacity (the chatbot badge
    fades in for 300ms), producing a one-off contrast failure that is not a
    stable property of the UI.
    """
    try:
        page.wait_for_function(r"""() => {
            if (!window.Alpine) return false;
            if (document.querySelectorAll('[x-cloak]').length) return false;
            const anims = (document.getAnimations ? document.getAnimations() : []).filter(a => {
                if (a.playState !== 'running') return false;
                try { const t = a.effect.getComputedTiming(); if (t.iterations === Infinity) return false; } catch (e) {}
                return true;
            });
            return anims.length === 0;
        }""", timeout=timeout_ms)
    except Exception:
        pass
    page.wait_for_timeout(250)


def _goto(page, url, timeout_ms=30000, _retry=0):
    resp = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
    status = resp.status if resp is not None else None
    # Public lookup routes are throttled (15/min).  If a previous run of the
    # same harness just consumed the window, wait for it to reset once.
    if status == 429 and _retry < 2:
        page.wait_for_timeout(20000)
        return _goto(page, url, timeout_ms, _retry=_retry + 1)
    try:
        page.wait_for_load_state("load", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(400)
    _settle(page)
    return status


def _counts(violations):
    out = {"critical": 0, "serious": 0, "moderate": 0, "minor": 0}
    for v in violations:
        imp = v.get("impact") or "unknown"
        out[imp] = out.get(imp, 0) + len(v.get("nodes", []))
    return out


def _run_axe(page, axe_source):
    page.add_script_tag(content=axe_source)
    return page.evaluate(AXE_RUN_JS)


def _write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


# --------------------------------------------------------------------------- #
# Suite: axe
# --------------------------------------------------------------------------- #

def suite_axe(browser, args, flows, viewports, axe_source, out_dir, tag):
    shots = out_dir / "screens" / tag
    shots.mkdir(parents=True, exist_ok=True)
    results = {}
    modal_results = {}
    failures = []

    for vw, vh in viewports:
        for name, path in flows:
            key = "%s_%d" % (name, vw)
            url = args.base_url.rstrip("/") + path
            ctx = _new_context(browser, vw, vh)
            page = ctx.new_page()
            entry = {"flow": name, "path": path, "viewport": [vw, vh], "url": url}
            try:
                status = _goto(page, url, args.timeout_ms)
                entry["status"] = status
                shot = shots / ("%s_%d.png" % (name, vw))
                page.screenshot(path=str(shot))
                entry["screenshot"] = shot.relative_to(ROOT).as_posix() if shot.is_relative_to(ROOT) else str(shot)
                res = _run_axe(page, axe_source)
                v = res["violations"]
                counts = _counts(v)
                entry["axe_version"] = res.get("version")
                entry["violations"] = v
                entry["counts"] = counts
                crit_ser = counts.get("critical", 0) + counts.get("serious", 0)
                entry["critical_serious"] = crit_ser
                entry["pass"] = (status == 200 and crit_ser == 0)
                if status != 200:
                    failures.append({"type": "http-status", "key": key, "status": status})
                if crit_ser:
                    bad = [(x["id"], x["impact"], len(x["nodes"])) for x in v if x["impact"] in ("critical", "serious")]
                    failures.append({"type": "axe-critical-serious", "key": key, "violations": bad})
                print("  axe %-18s %4d  HTTP %s  crit=%d serious=%d moderate=%d minor=%d" % (
                    name, vw, status, counts.get("critical", 0), counts.get("serious", 0),
                    counts.get("moderate", 0), counts.get("minor", 0)))
            except Exception as exc:
                entry["error"] = "%s: %s" % (type(exc).__name__, exc)
                entry["pass"] = False
                failures.append({"type": "exception", "key": key, "error": entry["error"]})
                print("  axe %-18s %4d  ERROR %s" % (name, vw, entry["error"][:140]))
            results[key] = entry
            ctx.close()
            if args.delay_ms > 0:
                time.sleep(args.delay_ms / 1000.0)

    # ---- modal states: booking modal (home) + image lightbox (kiosk detail) ----
    if not args.no_modals:
        modal_defs = [
            ("home", "/", "#booking-modal", "booking_modal", OPEN_BOOKING_DIRECT_JS),
            ("kiosk_detail", "/kiosks/1", "#imageModal", "image_modal", OPEN_IMAGE_JS),
        ]
        if args.flows.strip():
            picked = set(x.strip() for x in args.flows.split(",") if x.strip())
            modal_defs = [d for d in modal_defs if d[0] in picked]
        for vw, vh in viewports:
            for name, path, sel, suffix, opener_js in modal_defs:
                key = "%s_%s_%d" % (name, suffix, vw)
                url = args.base_url.rstrip("/") + path
                ctx = _new_context(browser, vw, vh)
                page = ctx.new_page()
                entry = {"flow": name, "modal": sel, "viewport": [vw, vh], "url": url}
                try:
                    status = _goto(page, url, args.timeout_ms)
                    entry["status"] = status
                    opened = page.evaluate(opener_js)
                    page.wait_for_timeout(600)
                    state = page.evaluate(MODAL_STATE_JS, sel)
                    entry["opened"] = bool(opened)
                    entry["modal_state"] = {
                        "visible": state.get("visible"), "role": state.get("role"),
                        "aria_modal": state.get("ariaModal"), "label_text": state.get("labelText"),
                        "focusable_count": state.get("focusableCount"),
                        "active_inside": state.get("activeInside"),
                    }
                    if not state.get("visible"):
                        entry["pass"] = False
                        failures.append({"type": "modal-not-open", "key": key})
                        print("  modal %-16s %4d  NOT OPEN" % (key, vw))
                    else:
                        shot = shots / ("modal_%s_%d.png" % (suffix, vw))
                        page.screenshot(path=str(shot))
                        entry["screenshot"] = shot.relative_to(ROOT).as_posix() if shot.is_relative_to(ROOT) else str(shot)
                        res = _run_axe(page, axe_source)
                        v = res["violations"]
                        counts = _counts(v)
                        entry["violations"] = v
                        entry["counts"] = counts
                        entry["critical_serious"] = counts.get("critical", 0) + counts.get("serious", 0)
                        entry["pass"] = entry["critical_serious"] == 0
                        if entry["critical_serious"]:
                            bad = [(x["id"], x["impact"], len(x["nodes"])) for x in v if x["impact"] in ("critical", "serious")]
                            failures.append({"type": "axe-modal-critical-serious", "key": key, "violations": bad})
                        print("  axe modal %-12s %4d  crit=%d serious=%d moderate=%d" % (
                            suffix, vw, counts.get("critical", 0), counts.get("serious", 0), counts.get("moderate", 0)))
                except Exception as exc:
                    entry["error"] = "%s: %s" % (type(exc).__name__, exc)
                    entry["pass"] = False
                    failures.append({"type": "exception", "key": key, "error": entry["error"]})
                    print("  axe modal %-12s %4d  ERROR %s" % (suffix, vw, entry["error"][:140]))
                modal_results[key] = entry
                ctx.close()
                if args.delay_ms > 0:
                    time.sleep(args.delay_ms / 1000.0)

    summary = {
        "scans": len(results),
        "critical": sum(r.get("counts", {}).get("critical", 0) for r in results.values()),
        "serious": sum(r.get("counts", {}).get("serious", 0) for r in results.values()),
        "moderate": sum(r.get("counts", {}).get("moderate", 0) for r in results.values()),
        "minor": sum(r.get("counts", {}).get("minor", 0) for r in results.values()),
        "failed_scans": [k for k, r in results.items() if not r.get("pass")],
    }
    modal_summary = {
        "scans": len(modal_results),
        "critical": sum(r.get("counts", {}).get("critical", 0) for r in modal_results.values()),
        "serious": sum(r.get("counts", {}).get("serious", 0) for r in modal_results.values()),
        "moderate": sum(r.get("counts", {}).get("moderate", 0) for r in modal_results.values()),
        "failed_scans": [k for k, r in modal_results.items() if not r.get("pass")],
    }
    return {
        "axe": {"summary": summary, "results": results, "failures": failures},
        "axe_modals": {"summary": modal_summary, "results": modal_results,
                       "failures": [f for f in failures if "modal" in f.get("type", "")]},
        "passed": len(failures) == 0 and summary["failed_scans"] == [] and
                  (args.no_modals or modal_summary["failed_scans"] == []),
    }


# --------------------------------------------------------------------------- #
# Suite: scroll
# --------------------------------------------------------------------------- #

def suite_scroll(browser, args, out_dir, tag):
    shots = out_dir / "screens" / tag
    shots.mkdir(parents=True, exist_ok=True)
    results = {}
    regression = {}
    failures = []
    verify_flows = [("verify_contract", dict(FLOWS)["verify_contract"]),
                    ("verify_receipt", dict(FLOWS)["verify_receipt"])]

    for name, path in verify_flows:
        url = args.base_url.rstrip("/") + path
        ctx = _new_context(browser, 375, 667)
        page = ctx.new_page()
        entry = {"flow": name, "path": path, "viewport": [375, 667], "url": url}
        try:
            status = _goto(page, url, args.timeout_ms)
            entry["status"] = status
            top_shot = shots / ("%s_375_top.png" % name)
            page.screenshot(path=str(top_shot))
            entry["screenshot_top"] = top_shot.relative_to(ROOT).as_posix()
            before = page.evaluate(SCROLL_METRICS_JS)
            entry["before"] = before
            entry["main_scrollable"] = before["mainSH"] > before["mainCH"] + 1
            entry["doc_scrollable"] = before["docSH"] > before["docCH"] + 1

            # real wheel gesture (no JS help) over the middle of the viewport
            page.mouse.move(187, 360)
            page.mouse.wheel(0, 900)
            page.wait_for_timeout(350)
            after_wheel = page.evaluate(SCROLL_METRICS_JS)
            entry["after_wheel"] = after_wheel
            entry["wheel_scrolled"] = (after_wheel["mainTop"] > before["mainTop"] or
                                       after_wheel["winY"] > before["winY"])
            # second wheel burst to make sure the container keeps moving
            page.mouse.wheel(0, 900)
            page.wait_for_timeout(350)
            after_wheel2 = page.evaluate(SCROLL_METRICS_JS)
            entry["after_wheel_2"] = after_wheel2

            # jump to the end (works for the designed scroll container)
            end = page.evaluate(SCROLL_TO_BOTTOM_AND_MEASURE_JS, VERIFY_ANCHORS.get(name, ""))
            page.wait_for_timeout(300)
            entry["after_bottom"] = end
            bottom_shot = shots / ("%s_375_bottom.png" % name)
            page.screenshot(path=str(bottom_shot))
            entry["screenshot_bottom"] = bottom_shot.relative_to(ROOT).as_posix()

            scrolled = after_wheel["mainTop"] > before["mainTop"] or after_wheel["winY"] > before["winY"]
            at_bottom = bool(end.get("atBottomMain") or end.get("atBottomWin"))
            anchor = end.get("anchor") or {}
            anchor_visible = bool(anchor) and anchor.get("top", -1) >= 0 and anchor.get("bottom", 9999) <= 667
            entry["checks"] = {
                "http_200": status == 200,
                "document_taller_than_viewport": entry["main_scrollable"] or entry["doc_scrollable"],
                "wheel_scrolls": scrolled,
                "reaches_bottom": at_bottom,
                "last_block_visible_in_viewport": anchor_visible,
            }
            entry["pass"] = all(entry["checks"].values())
            if not entry["pass"]:
                failures.append({"type": "scroll", "flow": name, "checks": entry["checks"]})
            print("  scroll %-15s mainSH=%d mainCH=%d OY=%s scrollable=%s wheel=%s bottom=%s anchor=%s -> %s" % (
                name, before["mainSH"], before["mainCH"], before["mainOY"],
                entry["main_scrollable"], scrolled, at_bottom,
                (anchor.get("top"), anchor.get("bottom")) if anchor else None,
                "PASS" if entry["pass"] else "FAIL"))
        except Exception as exc:
            entry["error"] = "%s: %s" % (type(exc).__name__, exc)
            entry["pass"] = False
            failures.append({"type": "exception", "flow": name, "error": entry["error"]})
            print("  scroll %-15s ERROR %s" % (name, entry["error"][:160]))
        results[name] = entry
        ctx.close()
        if args.delay_ms > 0:
            time.sleep(args.delay_ms / 1000.0)

    # ---- regression probe: other public flows at 375 keep header & no window scroll ----
    other_flows = [(n, p) for n, p in FLOWS if n not in ("verify_contract", "verify_receipt")]
    for name, path in other_flows:
        url = args.base_url.rstrip("/") + path
        ctx = _new_context(browser, 375, 667)
        page = ctx.new_page()
        entry = {"flow": name, "path": path, "viewport": [375, 667]}
        try:
            status = _goto(page, url, args.timeout_ms)
            m = page.evaluate(r"""
              () => {
                const h = document.querySelector('header');
                const hr = h ? h.getBoundingClientRect() : null;
                const main = document.querySelector('main');
                const se = document.scrollingElement || document.documentElement;
                return {header_present: !!h, header_height: hr ? Math.round(hr.height) : 0,
                        header_top: hr ? Math.round(hr.top) : null,
                        header_visible: !!(h && hr.width > 0 && hr.height > 0 && hr.top >= -1),
                        window_scroll_height: se.scrollHeight, window_client_height: se.clientHeight,
                        mainSH: main ? main.scrollHeight : 0, mainCH: main ? main.clientHeight : 0,
                        mainOY: main ? getComputedStyle(main).overflowY : null,
                        winY: Math.round(window.scrollY)};
              }
            """)
            entry.update(m)
            entry["http_200"] = status == 200
            entry["no_window_double_scroll"] = m["window_scroll_height"] <= m["window_client_height"] + 1
            entry["checks"] = {
                "http_200": entry["http_200"],
                "header_visible": m["header_visible"],
                "no_window_double_scroll": entry["no_window_double_scroll"],
            }
            entry["pass"] = all(entry["checks"].values())
            if not entry["pass"]:
                failures.append({"type": "scroll-regression", "flow": name, "checks": entry["checks"]})
            print("  scroll regression %-15s header=%s h=%d window=%d/%d mainOY=%s -> %s" % (
                name, m["header_visible"], m["header_height"], m["window_scroll_height"],
                m["window_client_height"], m["mainOY"], "PASS" if entry["pass"] else "FAIL"))
        except Exception as exc:
            entry["error"] = "%s: %s" % (type(exc).__name__, exc)
            entry["pass"] = False
            failures.append({"type": "exception", "flow": name, "error": entry["error"]})
            print("  scroll regression %-15s ERROR %s" % (name, entry["error"][:160]))
        regression[name] = entry
        ctx.close()
        if args.delay_ms > 0:
            time.sleep(args.delay_ms / 1000.0)

    return {"scroll": {"verify": results, "regression": regression, "failures": failures},
            "passed": len(failures) == 0}


# --------------------------------------------------------------------------- #
# Suite: keyboard / focus trap
# --------------------------------------------------------------------------- #

def _tab_to(page, predicate_js, max_tabs):
    """Press Tab until predicate_js() is truthy. Returns tabs pressed or None."""
    for i in range(1, max_tabs + 1):
        page.keyboard.press("Tab")
        try:
            if page.evaluate(predicate_js):
                return i
        except Exception:
            pass
    return None


def _run_dialog_experiment(page, sel, opener_js, args):
    """Open a dialog (keyboard when reachable), trap-test it, Esc-close it.

    Returns a checks dict and diagnostic record. The caller has already loaded
    the page; opener_js selects/focuses the opener if Tab did not reach it.
    """
    rec = {}
    tabs = _tab_to(page, opener_js["predicate"], args.max_tabs)
    rec["tabs_to_opener"] = tabs
    rec["opener_reached_by_tab"] = tabs is not None
    if tabs is None:
        # diagnostics only: focus the opener directly, still press Enter
        rec["fallback_focus"] = page.evaluate(opener_js["focus_js"])
        page.keyboard.press("Enter")
        rec["opened_by_enter"] = False
    else:
        rec["opener_meta"] = page.evaluate("""() => {
          const ae = document.activeElement;
          if (!ae) return null;
          window.__p5Opener = ae;
          return {tag: ae.tagName, id: ae.id || '', text: (ae.innerText || ae.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 50)};
        }""")
        # scroll-lock baseline before opening
        rec["pre_open_scroll"] = page.evaluate("""() => ({
          bodyOv: getComputedStyle(document.body).overflowY,
          htmlOv: getComputedStyle(document.documentElement).overflowY,
          bodyInline: document.body.style.overflow || '',
          htmlInline: document.documentElement.style.overflow || '',
          mainTop: (document.querySelector('main') || {}).scrollTop || 0,
          winY: Math.round(window.scrollY)
        })""")
        page.keyboard.press("Enter")
        rec["opened_by_enter"] = True

    page.wait_for_timeout(700)
    state = page.evaluate(MODAL_STATE_JS, sel)
    rec["state_open"] = state
    if not state.get("visible"):
        return {"checks": {"opened": False}, "pass": False, "record": rec}

    if tabs is None:
        # no baseline captured (no window.__p5Opener); record computed overflow now
        rec["pre_open_scroll"] = {k: "" for k in ("bodyOv", "htmlOv", "bodyInline", "htmlInline")}

    # ---- scroll lock: overflow + wheel gesture ----
    rec["scroll_open"] = page.evaluate("""() => ({
      bodyOv: getComputedStyle(document.body).overflowY,
      htmlOv: getComputedStyle(document.documentElement).overflowY,
      bodyInline: document.body.style.overflow || '',
      htmlInline: document.documentElement.style.overflow || '',
      mainTop: (document.querySelector('main') || {}).scrollTop || 0,
      winY: Math.round(window.scrollY)
    })""")
    page.mouse.move(187, 333)
    page.mouse.wheel(0, 800)
    page.wait_for_timeout(300)
    rec["scroll_after_wheel_open"] = page.evaluate("""() => ({
      mainTop: (document.querySelector('main') || {}).scrollTop || 0,
      winY: Math.round(window.scrollY)
    })""")
    scroll_locked_wheel = (rec["scroll_after_wheel_open"]["mainTop"] == rec["scroll_open"]["mainTop"] and
                           rec["scroll_after_wheel_open"]["winY"] == rec["scroll_open"]["winY"])
    overflow_hidden = rec["scroll_open"]["bodyOv"] == "hidden" or rec["scroll_open"]["htmlOv"] == "hidden"

    # ---- Tab trap: every Tab after opening stays inside the dialog ----
    seq = []
    all_inside = True
    for _ in range(45):
        page.keyboard.press("Tab")
        st = page.evaluate(ACTIVE_STATE_JS, sel)
        seq.append({"inside": st.get("inside"), "index": st.get("index"), "id": st.get("id"),
                    "text": st.get("text", "")})
        if not st.get("inside"):
            all_inside = False
            break
    indexes = [s["index"] for s in seq if s["index"] is not None and s["index"] >= 0]
    wrapped = any(indexes[i] < indexes[i - 1] for i in range(1, len(indexes)))
    rec["tab_sequence"] = seq[:20]
    rec["tab_sequence_len"] = len(seq)
    rec["tab_wrapped"] = wrapped
    rec["tab_unique_indexes"] = sorted(set(indexes))

    # ---- Shift+Tab from the current spot stays inside ----
    page.keyboard.press("Shift+Tab")
    st_back = page.evaluate(ACTIVE_STATE_JS, sel)
    rec["shift_tab_inside"] = st_back.get("inside")
    rec["shift_tab_state"] = st_back

    # ---- Escape closes, focus returns to opener ----
    page.keyboard.press("Escape")
    page.wait_for_timeout(700)
    closed = page.evaluate(MODAL_STATE_JS, sel)
    rec["state_closed"] = {"visible": closed.get("visible"), "display": closed.get("display"),
                           "opacity": closed.get("opacity")}
    rec["closed_by_escape"] = not closed.get("visible")
    rec["focus_restored"] = bool(page.evaluate("""() => {
      const ae = document.activeElement;
      const op = window.__p5Opener;
      return !!(ae && op && (ae === op || (op.contains && op.contains(ae))));
    }"""))
    rec["after_close_scroll"] = page.evaluate("""() => ({
      bodyOv: getComputedStyle(document.body).overflowY,
      htmlOv: getComputedStyle(document.documentElement).overflowY,
      bodyInline: document.body.style.overflow || '',
      htmlInline: document.documentElement.style.overflow || ''
    })""")
    pre = rec.get("pre_open_scroll") or {}
    rec["scroll_lock_restored"] = (rec["after_close_scroll"]["bodyInline"] == pre.get("bodyInline", "") and
                                    rec["after_close_scroll"]["htmlInline"] == pre.get("htmlInline", ""))

    role_ok = str(state.get("role") or "").lower() == "dialog"
    aria_modal_ok = str(state.get("ariaModal") or "").lower() == "true"
    name_ok = bool(state.get("labelText")) and all(t.get("exists") for t in state.get("labelledbyTargets", []))
    can_name = name_ok or bool(state.get("ariaLabel"))
    initial_focus_inside = bool(state.get("activeInside"))
    # a dialog with a single focusable control is trapped when focus never leaves
    wrapped_or_single = wrapped or (len(set(indexes)) == 1 and len(indexes) >= 5)
    tab_ok = all_inside and wrapped_or_single and len(seq) >= 5

    checks = {
        "opener_reached_by_tab": tabs is not None,
        "opened_with_enter": bool(state.get("visible")),
        "role_dialog": role_ok,
        "aria_modal_true": aria_modal_ok,
        "accessible_name_from_labelledby": name_ok,
        "has_accessible_name": can_name,
        "initial_focus_inside": initial_focus_inside,
        "tab_trapped_in_dialog": tab_ok,
        "shift_tab_trapped_in_dialog": bool(st_back.get("inside")),
        "escape_closes": rec["closed_by_escape"],
        "focus_restored_to_opener": rec["focus_restored"],
        "scroll_locked_overflow_hidden": overflow_hidden,
        "scroll_locked_wheel_ignored": scroll_locked_wheel,
        "scroll_lock_style_restored": rec["scroll_lock_restored"],
    }
    return {"checks": checks, "pass": all(checks.values()), "record": rec}


def suite_keyboard(browser, args, out_dir, tag):
    results = {}
    failures = []
    shots = out_dir / "screens" / tag
    shots.mkdir(parents=True, exist_ok=True)

    booking_pred = r"""() => {
      const ae = document.activeElement;
      if (!ae) return false;
      return ((ae.getAttribute('onclick') || '').includes('openBookingModal')) ||
             !!ae.closest('[onclick*="openBookingModal"]');
    }"""
    booking_focus = r"""() => {
      const els = [...document.querySelectorAll('[onclick*="openBookingModal"]')].filter(e => {
        const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0;
      });
      if (!els.length) return false;
      els[0].focus();
      return true;
    }"""
    image_pred = r"""() => {
      const ae = document.activeElement;
      if (!ae) return false;
      if (ae.id === 'main-image') return true;
      return (ae.getAttribute('onclick') || '').includes('openImageModal') ||
             (ae.tagName === 'BUTTON' && ae.querySelector('#main-image'));
    }"""
    image_focus = r"""() => {
      const el = document.getElementById('main-image');
      if (!el) return false;
      if (el.tabIndex >= 0 || el.getAttribute('role') === 'button') { el.focus(); return true; }
      const b = el.closest('button'); if (b) { b.focus(); return true; }
      return false;
    }"""

    for vw, vh in ((1280, 900), (375, 667)):
        # ---------------- booking modal (home) ----------------
        key = "booking_%d" % vw
        ctx = _new_context(browser, vw, vh)
        page = ctx.new_page()
        try:
            status = _goto(page, args.base_url.rstrip("/") + "/", args.timeout_ms)
            prep = page.evaluate(PREPARE_BOOKING_OPENER_JS, vw < 1024)
            page.wait_for_timeout(600)
            res = _run_dialog_experiment(page, "#booking-modal",
                                         {"predicate": booking_pred, "focus_js": booking_focus}, args)
            res["record"]["prep"] = prep
            res["record"]["http_status"] = status
            res["checks"]["prepared_opener"] = bool(prep.get("ok"))
            if not prep.get("ok"):
                res["pass"] = False
            results[key] = res
            if not res["pass"]:
                failures.append({"case": key, "checks": {k: v for k, v in res["checks"].items() if not v}})
            print("  keyboard %-13s %s  tabs=%s pass=%s" % (
                key, "PASS" if res["pass"] else "FAIL", res["record"].get("tabs_to_opener"),
                res["pass"]))
            if not res["pass"]:
                print("     failed checks:", [k for k, v in res["checks"].items() if not v])
        except Exception as exc:
            results[key] = {"error": "%s: %s" % (type(exc).__name__, exc), "pass": False}
            failures.append({"case": key, "error": results[key]["error"]})
            print("  keyboard %-13s ERROR %s" % (key, results[key]["error"][:160]))
        ctx.close()

        # ---------------- image lightbox (kiosk detail) ----------------
        key = "image_%d" % vw
        ctx = _new_context(browser, vw, vh)
        page = ctx.new_page()
        try:
            status = _goto(page, args.base_url.rstrip("/") + "/kiosks/1", args.timeout_ms)
            res = _run_dialog_experiment(page, "#imageModal",
                                         {"predicate": image_pred, "focus_js": image_focus}, args)
            res["record"]["http_status"] = status
            if vw == 375:
                shot = shots / "keyboard_image_modal_open_375.png"
                # best-effort screenshot of the opened modal state
                try:
                    if res["record"].get("state_open", {}).get("visible"):
                        page.screenshot(path=str(shot))
                except Exception:
                    pass
            results[key] = res
            if not res["pass"]:
                failures.append({"case": key, "checks": {k: v for k, v in res["checks"].items() if not v}})
            print("  keyboard %-13s %s  tabs=%s pass=%s" % (
                key, "PASS" if res["pass"] else "FAIL", res["record"].get("tabs_to_opener"),
                res["pass"]))
            if not res["pass"]:
                print("     failed checks:", [k for k, v in res["checks"].items() if not v])
        except Exception as exc:
            results[key] = {"error": "%s: %s" % (type(exc).__name__, exc), "pass": False}
            failures.append({"case": key, "error": results[key]["error"]})
            print("  keyboard %-13s ERROR %s" % (key, results[key]["error"][:160]))
        ctx.close()

    return {"keyboard": {"cases": results, "failures": failures}, "passed": len(failures) == 0}


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main(argv=None):
    ap = argparse.ArgumentParser(description="Phase 5 accessibility measurement (axe + scroll + keyboard)")
    ap.add_argument("--base-url", default=DEFAULT_BASE)
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT))
    ap.add_argument("--tag", default="after", help="evidence tag, e.g. after / prescan")
    ap.add_argument("--suite", choices=["all", "axe", "scroll", "keyboard"], default="all")
    ap.add_argument("--viewports", default=DEFAULT_VIEWPORTS)
    ap.add_argument("--flows", default="", help="comma list of flow names (default: all six)")
    ap.add_argument("--axe", default="", help="path to axe.min.js (default <out-dir>/axe.min.js)")
    ap.add_argument("--no-modals", action="store_true", help="skip modal-state axe scans")
    ap.add_argument("--timeout-ms", type=int, default=30000)
    ap.add_argument("--max-tabs", type=int, default=700)
    ap.add_argument("--delay-ms", type=int, default=0,
                    help="sleep between page visits (pacing for 15/min throttled lookup routes)")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.tag
    axe_path = Path(args.axe) if args.axe else (out_dir / "axe.min.js")
    if not axe_path.is_absolute():
        axe_path = ROOT / axe_path
    if not axe_path.exists():
        print("ERROR: axe-core not found at %s (pass --axe PATH)" % axe_path, file=sys.stderr)
        return 2
    axe_source = axe_path.read_text(encoding="utf-8", errors="ignore")
    viewports = parse_viewports(args.viewports)
    flow_names = [x.strip() for x in args.flows.split(",") if x.strip()]
    flows = [(n, p) for n, p in FLOWS if (not flow_names or n in flow_names)]

    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        print("ERROR: playwright python not available: %s" % exc, file=sys.stderr)
        return 2

    started = _now()
    meta = {
        "tag": tag, "started_at": started, "script": "scripts/a11y_playwright_scan.py",
        "base_url": args.base_url, "suite": args.suite,
        "viewports": [[w, h] for w, h in viewports],
        "flows": {n: p for n, p in flows},
        "axe_path": str(axe_path.relative_to(ROOT)).replace("\\", "/") if axe_path.is_relative_to(ROOT) else str(axe_path),
        "modals": not args.no_modals,
        "git": git_meta(),
    }
    print("== Phase 5 a11y scan tag=%s suite=%s base=%s ==" % (tag, args.suite, args.base_url))

    update = {}
    passed = True
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            from importlib.metadata import version as _pkg_version
            meta["playwright"] = _pkg_version("playwright")
        except Exception:
            meta["playwright"] = None
        try:
            if args.suite in ("all", "axe"):
                r = suite_axe(browser, args, flows, viewports, axe_source, out_dir, tag)
                update.update(r)
                passed = passed and r["passed"]
                print("-- axe summary: %s | modal summary: %s" % (
                    json.dumps(r["axe"]["summary"], ensure_ascii=False),
                    json.dumps(r["axe_modals"]["summary"], ensure_ascii=False)))
            if args.suite in ("all", "scroll"):
                r = suite_scroll(browser, args, out_dir, tag)
                update.update(r)
                passed = passed and r["passed"]
            if args.suite in ("all", "keyboard"):
                r = suite_keyboard(browser, args, out_dir, tag)
                update.update(r)
                passed = passed and r["passed"]
        finally:
            browser.close()

    meta["finished_at"] = _now()
    meta["passed"] = passed

    out_path = out_dir / ("a11y_%s.json" % tag)
    existing = {}
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    existing["meta"] = meta
    existing.update(update)
    _write_json(out_path, existing)

    print("== RESULT: %s ==  evidence: %s" % ("PASS" if passed else "FAIL", out_path))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())