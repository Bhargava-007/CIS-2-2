"""Verify WCAG AA (>= 4.5:1) contrast for all text/background token pairs."""

from __future__ import annotations

import re
import sys
from pathlib import Path

TOKENS_PATH = Path(__file__).resolve().parent.parent / "frontend" / "src" / "styles" / "tokens.css"


def hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def relative_luminance(hex_color: str) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def main() -> None:
    css = TOKENS_PATH.read_text(encoding="utf-8")
    tokens = dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})", css))

    pairs = [
        ("fg", "bg"),
        ("fg", "surface"),
        ("fg", "surface-sunken"),
        ("fg-secondary", "bg"),
        ("fg-secondary", "surface"),
        ("fg-secondary", "surface-sunken"),
        ("fg-tertiary", "bg"),
        ("fg-tertiary", "surface"),
        ("fg-tertiary", "surface-sunken"),
        ("on-accent", "accent"),
        ("on-accent", "accent-hover"),
        ("accent", "accent-subtle"),
        ("accent", "bg"),
        ("accent", "surface"),
        ("warning", "warning-subtle"),
        ("danger", "danger-subtle"),
        ("danger", "surface"),
    ]

    failed = False
    for fg_name, bg_name in pairs:
        ratio = contrast_ratio(tokens[fg_name], tokens[bg_name])
        status = "PASS" if ratio >= 4.5 else "FAIL"
        if ratio < 4.5:
            failed = True
        print(f"{status} {fg_name} ({tokens[fg_name]}) on {bg_name} ({tokens[bg_name]}): {ratio:.2f}:1")

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
