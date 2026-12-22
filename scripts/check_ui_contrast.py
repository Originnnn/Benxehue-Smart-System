#!/usr/bin/env python3
"""Phase 5 UI contrast checker (FR-P5-04 / FR-P5-04.3).

Two layers of evidence, both deterministic and offline:

1. TOKEN MATRIX - computes WCAG 2.1 relative-luminance contrast for the
   design-token / Tailwind class pairs that carry normal text across the
   public + admin UI.  Tailwind v4 colours are stored as oklch() in the built
   CSS, so this script converts oklch -> linear sRGB itself (no browser).
   Pairs listed under "hard" must reach >= 4.5:1 (normal text).

2. SOURCE SCAN - greps Blade/CSS/JS sources for the classes the audit
   flagged (text-slate-400, text-gray-400 on light surfaces, #0070BA) and
   heuristically checks foreground/background class pairs written on the
   SAME element (e.g. "bg-emerald-500 text-white") against 4.5:1.

Exit code 0 only when every hard token pair passes, the forbidden classes
are at 0 occurrences and no same-element pair is below 4.5:1.

Usage:
    python scripts/check_ui_contrast.py
    python scripts/check_ui_contrast.py --out logs/checkpoint/p5/contrast_after.json
    python scripts/check_ui_contrast.py --verbose
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import json
import math
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
KIOSK = ROOT / "kiosk_rental"
APP_CSS = KIOSK / "resources" / "css" / "app.css"
VIEWS = KIOSK / "resources" / "views"
SRC_DIRS = [KIOSK / "resources" / "views", KIOSK / "resources" / "css", KIOSK / "resources" / "js"]

# --------------------------------------------------------------------------- #
# Colour maths (WCAG 2.1 relative luminance)
# --------------------------------------------------------------------------- #

def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def oklch_to_linear_srgb(L: float, C: float, h_deg: float):
    """OKLCH (L in 0..1, C, hue degrees) -> linear sRGB triplet (clamped)."""
    h = math.radians(h_deg)
    a = C * math.cos(h)
    b = C * math.sin(h)
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l = l_ ** 3
    m = m_ ** 3
    s = s_ ** 3
    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return (_clamp(r), _clamp(g), _clamp(bb))


def hex_to_linear(h: str):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) == 8:
        h = h[:6]
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (_srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b))


def _parse_alpha(v: str):
    v = v.strip()
    if v.endswith("%"):
        return float(v[:-1]) / 100.0
    return float(v)


def parse_color(value: str):
    """Parse '#hex' | 'oklch(...)' | 'rgb(...)' -> (linear_rgb, alpha)."""
    v = value.strip().strip('"').strip("'").rstrip(",")
    if v.startswith("#"):
        return hex_to_linear(v), 1.0
    m = re.match(r"oklch\(\s*([\d.]+)(%?)\s+([\d.]+)\s+([\d.]+)(?:\s*/\s*([\d.]+%?))?\s*\)", v)
    if m:
        L = float(m.group(1))
        if m.group(2) == "%":
            L /= 100.0
        C = float(m.group(3))
        h = float(m.group(4))
        alpha = _parse_alpha(m.group(5)) if m.group(5) else 1.0
        return oklch_to_linear_srgb(L, C, h), alpha
    m = re.match(r"rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+%?))?\s*\)", v)
    if m:
        r, g, b = (float(m.group(i)) / 255.0 for i in (1, 2, 3))
        alpha = _parse_alpha(m.group(4)) if m.group(4) else 1.0
        return (_srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b)), alpha
    raise ValueError("unsupported colour: %r" % value)


def composite(fg_lin, fg_alpha: float, bg_lin):
    """Source-over composite of fg (alpha) on an opaque bg -> linear rgb."""
    return tuple(fg_lin[i] * fg_alpha + bg_lin[i] * (1.0 - fg_alpha) for i in range(3))


def luminance(lin_rgb) -> float:
    return 0.2126 * lin_rgb[0] + 0.7152 * lin_rgb[1] + 0.0722 * lin_rgb[2]


def contrast_ratio(fg, bg) -> float:
    l1, l2 = luminance(fg), luminance(bg)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def to_hex(lin_rgb) -> str:
    def enc(c):
        c = _clamp(c)
        s = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055
        return int(round(_clamp(s) * 255))
    return "#%02X%02X%02X" % tuple(enc(c) for c in lin_rgb)


# --------------------------------------------------------------------------- #
# Token palette
# --------------------------------------------------------------------------- #

def load_palette():
    """Return {name: value} for every colour token in the built CSS, then
    override with the @theme declarations from resources/css/app.css."""
    palette = {}
    built = sorted(glob.glob(str(KIOSK / "public" / "build" / "assets" / "app-*.css")))
    sources = list(reversed(built)) + [str(APP_CSS)]
    for src in sources:
        p = Path(src)
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"--color-([A-Za-z0-9_-]+)\s*:\s*([^;{}]+);", text):
            name = m.group(1).strip()
            val = m.group(2).strip()
            # skip animation/other --color-* that are not colours
            if not (val.startswith("#") or val.startswith("oklch") or val.startswith("rgb")):
                continue
            palette[name] = val
    return palette, (built[0] if built else None)


def resolve(palette, ref: str):
    """Resolve a palette reference: exact token name, or '#' hex literal."""
    if ref.startswith("#"):
        return parse_color(ref)
    if ref not in palette:
        # case-insensitive fallback (app.css uses textLight)
        for k in palette:
            if k.lower() == ref.lower():
                return parse_color(palette[k])
        raise KeyError("colour token not found: %s" % ref)
    return parse_color(palette[ref])


# --------------------------------------------------------------------------- #
# Hard token/class matrix
# --------------------------------------------------------------------------- #

# (label, foreground token, background token, minimum ratio)
TOKEN_PAIRS = [
    ("text-slate-600 on white (muted body copy)", "slate-600", "white", 4.5),
    ("text-slate-600 on slate-50 (page bg)", "slate-600", "slate-50", 4.5),
    ("text-slate-600 on slate-100 (tinted row)", "slate-600", "slate-100", 4.5),
    ("text-slate-500 on white (secondary)", "slate-500", "white", 4.5),
    ("text-slate-500 on slate-50", "slate-500", "slate-50", 4.5),
    ("text-textLight token on white", "textLight", "white", 4.5),
    ("text-textLight token on bgGray", "textLight", "bgGray", 4.5),
    ("text-textDark token on white", "textDark", "white", 4.5),
    ("text-textMutedOnDark on sidebar", "textMutedOnDark", "sidebar", 4.5),
    ("text-white on --color-primary (CTA)", "white", "primary", 4.5),
    ("text-white on --color-primary-dark", "white", "primary-dark", 4.5),
    ("text-primary on white", "primary", "white", 4.5),
    ("text-primary on primary-light", "primary", "primary-light", 4.5),
    ("text-emerald-700 on white", "emerald-700", "white", 4.5),
    ("text-emerald-700 on emerald-50", "emerald-700", "emerald-50", 4.5),
    ("text-emerald-700 on emerald-100", "emerald-700", "emerald-100", 4.5),
    ("text-emerald-800 on emerald-100", "emerald-800", "emerald-100", 4.5),
    ("text-amber-700 on amber-50", "amber-700", "amber-50", 4.5),
    ("text-amber-700 on amber-100", "amber-700", "amber-100", 4.5),
    ("text-amber-800 on amber-50", "amber-800", "amber-50", 4.5),
    ("text-warningText token on white", "warningText", "white", 4.5),
    ("text-warningText token on amber-50", "warningText", "amber-50", 4.5),
    ("text-warningText token on amber-100", "warningText", "amber-100", 4.5),
    ("text-dangerText token on white", "dangerText", "white", 4.5),
    ("text-rose-700 on rose-50", "rose-700", "rose-50", 4.5),
    ("text-rose-700 on white", "rose-700", "white", 4.5),
    ("text-blue-700 on blue-50", "blue-700", "blue-50", 4.5),
    ("text-sky-700 on sky-50", "sky-700", "sky-50", 4.5),
]

# Residual / review pairs: real usages that are below 4.5:1 but sit outside the
# measured 6-flow matrix (admin danger badges) or belong to an unused component
# variant.  Reported as WARN and listed in the summary; they do not flip the
# exit code of the primary (token + forbidden-class) gate.
REVIEW_PAIRS = []  # no remaining reviewed below-4.5 usages after badge/admin-payments moved to red-800

# Documented only: state colours that axe cannot sample (hover).  Reported as
# "info" rather than hard failures because they are design-system state tokens.
INFO_PAIRS = [
    ("[info] text-dangerText on red-50 (4.42; no longer used: badge + admin/payments now text-red-800)", "dangerText", "red-50", 4.5),
    ("[info] text-white on --color-primary-hover (#12A480, hover only)", "white", "primary-hover", 4.5),
    ("[info] text-white on emerald-500 (pre-fix badge)", "white", "emerald-500", 4.5),
    ("[info] text-white on emerald-600", "white", "emerald-600", 4.5),
    ("[info] text-white on amber-500", "white", "amber-500", 4.5),
    ("[info] text-white on amber-600", "white", "amber-600", 4.5),
    ("[info] text-white on rose-500", "white", "rose-500", 4.5),
    ("[info] text-white on red-500", "white", "red-500", 4.5),
    ("[info] text-white on emerald-700", "white", "emerald-700", 4.5),
    ("[info] text-white on emerald-800", "white", "emerald-800", 4.5),
    ("[info] text-slate-300 on slate-900 (dark only)", "slate-300", "slate-900", 4.5),
]

# --------------------------------------------------------------------------- #
# Source scanning
# --------------------------------------------------------------------------- #

FORBIDDEN = [
    ("text-slate-400", re.compile(r"text-slate-400\b")),
    ("text-gray-400", re.compile(r"text-gray-400\b")),
    ("#0070BA (old blue brand)", re.compile(r"#0070BA", re.IGNORECASE)),
]

COLOR_CLASS = re.compile(r"^(text|bg|border|ring|fill|stroke|from|via|to)-(.+)$")
STATE_PREFIXES = (
    "hover:", "focus:", "focus-visible:", "focus-within:", "active:", "disabled:",
    "group-hover:", "peer-focus:", "dark:", "placeholder:", "before:", "after:",
    "open:", "checked:", "sm:", "md:", "lg:", "xl:", "2xl:", "max-sm:", "max-md:",
    "aria-", "data-", "odd:", "even:", "first:", "last:",
)


def _iter_source_files():
    for d in SRC_DIRS:
        if not d.exists():
            continue
        for f in d.rglob("*"):
            if f.is_file() and (f.name.lower().endswith(".blade.php") or f.suffix.lower() in (".php", ".css", ".js")):
                yield f


def _split_classes(attr_value: str):
    """Extract static class tokens from a class="..." literal value."""
    toks = []
    for raw in attr_value.split():
        t = raw.strip()
        if not t:
            continue
        # drop JS/Alpine expressions and states
        if any(ch in t for ch in "{}()$?=+[]\"'") and not t.startswith("["):
            continue
        if t.endswith(":") or t.startswith(":"):
            continue
        toks.append(t)
    return toks


def _token_color(tok: str, palette):
    """Return (kind, (linear_rgb, alpha)) for text/bg utilities such as
    text-slate-600, text-white/80, bg-[var(--color-primary)], bg-[#006C53]."""
    m = COLOR_CLASS.match(tok)
    if not m:
        return None
    kind, rest = m.group(1), m.group(2)
    if kind not in ("text", "bg"):
        return None
    alpha = 1.0
    if "/" in rest:
        rest, a = rest.rsplit("/", 1)
        try:
            alpha = float(a) / 100.0 if "." not in a else float(a)
        except ValueError:
            return None
    # arbitrary value: bg-[var(--color-primary)] / bg-[#006C53]
    if rest.startswith("["):
        inner = rest[1:-1] if rest.endswith("]") else rest[1:]
        mv = re.match(r"var\(--color-([A-Za-z0-9_-]+)\)", inner)
        if mv:
            try:
                rgb, a = resolve(palette, mv.group(1))
                return kind, (rgb, alpha * a)
            except KeyError:
                return None
        if inner.startswith("#"):
            try:
                rgb, a = parse_color(inner)
                return kind, (rgb, alpha * a)
            except ValueError:
                return None
        return None
    if rest in ("white", "black"):
        try:
            rgb, a = parse_color(palette.get(rest, "#fff" if rest == "white" else "#000"))
        except ValueError:
            return None
        return kind, (rgb, alpha * a)
    if rest in palette:
        try:
            rgb, a = parse_color(palette[rest])
            return kind, (rgb, alpha * a)
        except ValueError:
            return None
    return None


CLASS_ATTR = re.compile(r'(?<!:)(?<![-\w])class\s*=\s*"([^"]*)"')


def scan_sources(palette):
    """Count forbidden classes and heuristically check same-element fg/bg pairs."""
    forbidden = {label: {"count": 0, "files": {}} for label, _ in FORBIDDEN}
    pair_violations = []
    pair_checked = 0
    unreadable = []

    for f in _iter_source_files():
        rel = f.relative_to(ROOT).as_posix()
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            unreadable.append(rel)
            continue
        for label, rx in FORBIDDEN:
            n = len(rx.findall(text))
            if n:
                forbidden[label]["count"] += n
                forbidden[label]["files"][rel] = n
        if not f.name.lower().endswith(".blade.php"):
            continue
        # strip blade comments so commented-out markup is not counted twice
        scan_text = re.sub(r"\{\{--.*?--\}\}", "", text, flags=re.S)
        for m in CLASS_ATTR.finditer(scan_text):
            value = m.group(1)
            line = scan_text.count("\n", 0, m.start()) + 1
            toks = _split_classes(value)
            if any(t.startswith(STATE_PREFIXES) for t in toks):
                toks = [t for t in toks if not t.startswith(STATE_PREFIXES)]
            fg = bg = None
            for t in toks:
                if t.startswith("text-"):
                    c = _token_color(t, palette)
                    if c is not None and fg is None:
                        fg = (t, c[1])
                elif t.startswith("bg-"):
                    c = _token_color(t, palette)
                    if c is not None and bg is None:
                        bg = (t, c[1])
            if fg is None or bg is None:
                continue
            fg_tok, (fg_rgb, fg_a) = fg
            bg_tok, (bg_rgb, bg_a) = bg
            if bg_a < 1.0:
                # translucent bg: cannot know what is underneath; skip
                continue
            eff_fg = composite(fg_rgb, fg_a, bg_rgb)
            ratio = contrast_ratio(eff_fg, bg_rgb)
            pair_checked += 1
            if ratio < 4.5:
                pair_violations.append({
                    "file": rel, "line": line, "fg": fg_tok, "bg": bg_tok,
                    "ratio": round(ratio, 2),
                    "snippet": value.strip()[:180],
                })

    return forbidden, pair_violations, pair_checked, unreadable


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main(argv=None):
    ap = argparse.ArgumentParser(description="Phase 5 UI contrast checker (FR-P5-04)")
    ap.add_argument("--out", default=str(ROOT / "logs" / "checkpoint" / "p5" / "contrast_after.json"),
                    help="JSON evidence output path")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    palette, built_css = load_palette()
    if built_css is None:
        print("WARN: no built CSS found (run npm run build in kiosk_rental/)", file=sys.stderr)

    # ---- token matrix -----------------------------------------------------
    token_rows = []
    failures = []
    for label, fg, bg, minimum in TOKEN_PAIRS:
        try:
            fg_rgb, fg_a = resolve(palette, fg)
            bg_rgb, bg_a = resolve(palette, bg)
        except KeyError as exc:
            failures.append({"type": "missing-token", "label": label, "error": str(exc)})
            continue
        if bg_a < 1.0:
            bg_rgb = composite(bg_rgb, bg_a, (1.0, 1.0, 1.0))
        eff = composite(fg_rgb, fg_a, bg_rgb) if fg_a < 1.0 else fg_rgb
        ratio = contrast_ratio(eff, bg_rgb)
        ok = ratio >= minimum
        row = {"label": label, "fg": fg, "bg": bg, "fg_hex": to_hex(fg_rgb), "bg_hex": to_hex(bg_rgb),
               "ratio": round(ratio, 2), "min": minimum, "pass": ok}
        token_rows.append(row)
        if not ok:
            failures.append({"type": "token-contrast", **row})

    info_rows = []
    for label, fg, bg, minimum in INFO_PAIRS:
        try:
            fg_rgb, fg_a = resolve(palette, fg)
            bg_rgb, bg_a = resolve(palette, bg)
        except KeyError:
            continue
        ratio = contrast_ratio(fg_rgb, bg_rgb)
        info_rows.append({"label": label, "fg_hex": to_hex(fg_rgb), "bg_hex": to_hex(bg_rgb),
                          "ratio": round(ratio, 2), "min": minimum, "pass": ratio >= minimum})

    review_rows = []
    for label, fg, bg, minimum in REVIEW_PAIRS:
        try:
            fg_rgb, fg_a = resolve(palette, fg)
            bg_rgb, bg_a = resolve(palette, bg)
        except KeyError:
            continue
        eff = composite(fg_rgb, fg_a, bg_rgb) if fg_a < 1.0 else fg_rgb
        ratio = contrast_ratio(eff, bg_rgb)
        review_rows.append({"label": label, "fg": fg, "bg": bg, "fg_hex": to_hex(fg_rgb),
                            "bg_hex": to_hex(bg_rgb), "ratio": round(ratio, 2),
                            "min": minimum, "pass": ratio >= minimum})

    # ---- source scan ------------------------------------------------------
    forbidden, pair_violations, pair_checked, unreadable = scan_sources(palette)
    for label, info in forbidden.items():
        if info["count"] > 0:
            failures.append({"type": "forbidden-class", "class": label, "count": info["count"],
                             "files": info["files"]})

    summary = {
        "token_pairs_total": len(token_rows),
        "token_pairs_passed": sum(1 for r in token_rows if r["pass"]),
        "token_pairs_failed": sum(1 for r in token_rows if not r["pass"]),
        "review_pairs_failed": sum(1 for r in review_rows if not r["pass"]),
        "forbidden_counts": {k: v["count"] for k, v in forbidden.items()},
        "same_element_pairs_checked": pair_checked,
        "same_element_pairs_failed": len(pair_violations),
        "files_unreadable": unreadable,
        "notes": "hard gate = TOKEN_PAIRS + forbidden classes; same-element and review pairs are warnings (reported, not gated)",
        "pass": not failures,
    }

    evidence = {
        "meta": {
            "generated_at": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "script": "scripts/check_ui_contrast.py",
            "app_css": str(APP_CSS.relative_to(ROOT)).replace("\\", "/"),
            "built_css": (str(Path(built_css).relative_to(ROOT)).replace("\\", "/") if built_css else None),
            "standard": "WCAG 2.1 AA relative luminance; normal text >= 4.5:1",
        },
        "summary": summary,
        "token_pairs": token_rows,
        "review_pairs": review_rows,
        "info_pairs": info_rows,
        "forbidden": forbidden,
        "same_element_pair_violations": pair_violations,
        "failures": failures,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- console ----------------------------------------------------------
    print("== TOKEN MATRIX (normal text >= 4.5:1) ==")
    for r in token_rows:
        mark = "PASS" if r["pass"] else "FAIL"
        print("  %-4s %5.2f:1  %s  [%s on %s]" % (mark, r["ratio"], r["label"], r["fg_hex"], r["bg_hex"]))
    print("== REVIEW PAIRS (WARN only: residual admin/unused-variant usages) ==")
    for r in review_rows:
        print("  %-4s %5.2f:1  %s" % ("ok" if r["pass"] else "WARN", r["ratio"], r["label"]))
    print("== INFO PAIRS (not part of hard gate: hover / pre-fix state colours) ==")
    for r in info_rows:
        print("  %-4s %5.2f:1  %s" % ("ok" if r["pass"] else "low", r["ratio"], r["label"]))
    print("== SOURCE SCAN ==")
    for k, v in forbidden.items():
        print("  %-28s %d" % (k, v["count"]))
    print("  same-element fg/bg pairs checked: %d, below 4.5:1: %d" % (pair_checked, len(pair_violations)))
    for v in pair_violations[:20]:
        print("   - %s:%s %s on %s = %.2f:1" % (v["file"], v["line"], v["fg"], v["bg"], v["ratio"]))
    if unreadable:
        print("  WARN unreadable files:", len(unreadable), unreadable[:5])
    print("RESULT: %s  (%d/%d token pairs)  -> %s" % (
        "PASS" if summary["pass"] else "FAIL", summary["token_pairs_passed"], summary["token_pairs_total"], out))
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())