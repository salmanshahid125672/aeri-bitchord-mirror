"""Adds BitChord's mirrored cover to Aeri's source (run in its folder), and points its updater here.

Stops with an error if Aeri's code has changed too much, so a broken build is never released.
"""
import re
import sys

REPO = sys.argv[1]


def edit(path, *changes):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    for old, new in changes:
        text, n = re.subn(old, new, text)
        if n != 1:
            sys.exit(f"{path}: expected one match, found {n}: {old}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


# The theme key: "background": { "reflect": true }
edit("src/preset.rs",
     (r"( +)pub fullscreen_fullbleed: Option<f32>,", r"\g<0>\n\1pub reflect: bool,"),
     (r"( +)fullscreen_fullbleed: None,", r"\g<0>\n\1reflect: false,"))

# A `rotate` of 100 or more means: mirror the art, (rotate - 100) covers wide.
edit("src/shader.rs",
     (r"float vignette = ([^;]+);", r"float vignette = u_rotate > 99.0 ? 1.0 : \1;"),
     (r"vec2 w = clamp\(uv \+ v_warp", r"if (u_rotate > 99.0) uv = vec2(1.0 - abs(mod(v_uv.x * (u_rotate - 100.0), 2.0) - 1.0), v_uv.y);\n  \g<0>"),
     (r"let vignette = ([^;]+);", r"let vignette = select(\1, 1.0, u.rotate > 99.0);"),
     (r"let w = clamp\(uv \+ in\.warp", r"if (u.rotate > 99.0) { uv = vec2<f32>(1.0 - abs((in.uv.x * (u.rotate - 100.0)) % 2.0 - 1.0), in.uv.y); }\n  \g<0>"))

edit("src/ui/nowplaying.rs",
     (r"let art = (matches!\(b\.mode, BgMode::Kawarp \| BgMode::CoverStatic\));",
      r"let reflect = b.reflect && b.mode == BgMode::CoverFullbleed && app.bg.is_some() && behind.is_some_and(|p| p.beside);\n    let art = reflect || \1;"),
     (r"if themed && b\.mode == BgMode::CoverFullbleed \{", r"if themed && b.mode == BgMode::CoverFullbleed && !reflect {"),
     (r"intensity: if b\.mode == BgMode::CoverStatic", r"intensity: if reflect || b.mode == BgMode::CoverStatic"),
     (r"rotate: 0\.0,", r"rotate: if reflect { 100.0 + rect.width() / rect.height().max(1.0) } else { 0.0 },"),
     (r"side_by_side && b\.mode != BgMode::CoverFullbleed", r"side_by_side && (reflect || b.mode != BgMode::CoverFullbleed)"))

# Updates come from this repository's releases: each official one, with the mirror added.
edit("src/update.rs",
     (r'(ALL_RELEASES: &str = "https://api\.github\.com/repos/)grapedjuice/aeri', rf"\g<1>{REPO}"),
     (r'(BY_TAG: &str = "https://api\.github\.com/repos/)grapedjuice/aeri', rf"\g<1>{REPO}"),
     (r'(RELEASES: &str = "https://github\.com/)grapedjuice/aeri', rf"\g<1>{REPO}"))
print("Mirror added.")
