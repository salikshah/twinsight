from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import Browser, sync_playwright

from .templates import render_html

VIEWPORT = {"width": 1280, "height": 720}
DEVICE_SCALE_FACTOR = 1


def _assert_viewport(viewport: dict, dsf: int) -> None:
    """IoU ground truth is measured in CSS pixels. If the viewport or the scale
    factor drifts, boxes silently stop matching the screenshot and every metric is
    wrong without any test failing. Refuse to render instead."""
    if viewport != VIEWPORT:
        raise RuntimeError(f"viewport must be {VIEWPORT}, got {viewport}")
    if dsf != DEVICE_SCALE_FACTOR:
        raise RuntimeError(
            f"device_scale_factor must be {DEVICE_SCALE_FACTOR} so CSS pixels equal "
            f"image pixels, got {dsf}")

MEASURE_JS = r"""
() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const rect = (el) => { const r = el.getBoundingClientRect();
    return {x: r.x, y: r.y, w: r.width, h: r.height}; };
  const inView = (b) => b.y >= 0 && b.x >= 0 && b.y + b.h <= vh + 0.5 && b.x + b.w <= vw + 0.5;
  const visibleFrac = (b) => {
    const ix = Math.max(0, Math.min(b.x + b.w, vw) - Math.max(b.x, 0));
    const iy = Math.max(0, Math.min(b.y + b.h, vh) - Math.max(b.y, 0));
    return b.w * b.h === 0 ? 0 : (ix * iy) / (b.w * b.h);
  };
  const covered = (b) => {
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
    if (cx < 0 || cy < 0 || cx > vw || cy > vh) return null;
    const top = document.elementFromPoint(cx, cy);
    if (!top) return null;
    const target = document.querySelector('[data-probe]');
    return top;
  };
  const enabled = (el) => {
    const cs = getComputedStyle(el);
    const op = parseFloat(cs.opacity);
    return !(el.disabled || el.getAttribute('aria-disabled') === 'true'
             || cs.pointerEvents === 'none' || op < 0.5);
  };
  const out = {viewport: {w: vw, h: vh}, actions: [], fields: [], tabs: [], rows: [],
               modal: null, focused: null, text: document.body.innerText};
  document.querySelectorAll('[data-action]').forEach(el => {
    const b = rect(el); el.setAttribute('data-probe', el.dataset.action);
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
    const top = (cx < 0 || cy < 0 || cx > vw || cy > vh) ? null : document.elementFromPoint(cx, cy);
    el.removeAttribute('data-probe');
    out.actions.push({index: el.dataset.action, kind: el.dataset.kind || 'secondary',
      text: el.innerText.trim(), bbox: b, in_viewport: inView(b),
      visible_fraction: +visibleFrac(b).toFixed(3),
      covered: top ? !(top === el || el.contains(top)) : null,
      covered_by: top ? (top.className || top.tagName) : null,
      enabled: enabled(el)});
  });
  document.querySelectorAll('[data-field]').forEach(el => {
    const b = rect(el);
    out.fields.push({index: +el.dataset.field, label: el.parentElement.querySelector('label').innerText,
      bbox: b, in_viewport: inView(b), focused: document.activeElement === el,
      enabled: enabled(el)});
  });
  document.querySelectorAll('[data-tab]').forEach(el => {
    out.tabs.push({index: +el.dataset.tab, text: el.innerText.trim(),
      selected: el.dataset.selected === 'true', bbox: rect(el)});
  });
  document.querySelectorAll('[data-row]').forEach(el => {
    const b = rect(el);
    out.rows.push({index: +el.dataset.row, bbox: b, in_viewport: inView(b),
      visible_fraction: +visibleFrac(b).toFixed(3)});
  });
  const m = document.querySelector('.modal-wrap');
  if (m) out.modal = {open: m.dataset.open === 'true', bbox: rect(m)};
  const af = document.activeElement;
  out.focused = (af && af.dataset && af.dataset.field !== undefined) ? +af.dataset.field : null;
  return out;
}
"""


class Renderer:
    def __init__(self):
        self._pw = sync_playwright().start()
        self._browser: Browser = self._pw.chromium.launch(args=["--force-color-profile=srgb"])

    def close(self):
        self._browser.close()
        self._pw.stop()

    @staticmethod
    def _guard() -> None:
        _assert_viewport(VIEWPORT, DEVICE_SCALE_FACTOR)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def render(self, spec, out_dir: Path, name: str) -> dict:
        out_dir = Path(out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        html_path = out_dir / f"{name}.html"
        html_path.write_text(render_html(spec), encoding="utf-8")

        ctx = self._browser.new_context(
            viewport=VIEWPORT, device_scale_factor=DEVICE_SCALE_FACTOR,
            color_scheme=spec.theme, reduced_motion="reduce",
        )
        page = ctx.new_page()
        blocked = []

        def route(r):
            blocked.append(r.request.url)
            r.abort()

        page.route("http://**", route)
        page.route("https://**", route)
        page.goto(html_path.as_uri(), wait_until="load")
        self._guard()
        page.evaluate("document.fonts.ready.then(()=>true)")
        page.evaluate(
            "() => document.fonts.ready.then(() => true)"
        )
        page.wait_for_function("() => document.fonts.status === 'loaded'")
        page.wait_for_timeout(30)

        png = out_dir / f"{name}.png"
        page.screenshot(path=str(png), animations="disabled", caret="hide", scale="css",
                        clip={"x": 0, "y": 0, **VIEWPORT})
        dom = page.evaluate(MEASURE_JS)
        dom["blocked_requests"] = blocked
        dom["aria"] = page.aria_snapshot()
        dom["focus_name"] = page.evaluate(
            "() => { const a = document.activeElement;"
            " if (!a || a === document.body) return null;"
            " const l = a.closest('.field') ? a.closest('.field').querySelector('label') : null;"
            " return l ? l.innerText.trim() : (a.innerText || a.tagName).trim(); }")
        ctx.close()

        dom["image"] = str(png)
        (out_dir / f"{name}.dom.json").write_text(json.dumps(dom, indent=2), encoding="utf-8")
        return dom


def png_bytes(path) -> bytes:
    return Path(path).read_bytes()
