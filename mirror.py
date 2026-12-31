"""Adds BitChord's looks to Aeri's source (run in its folder) and points its updater here:
the cover carried on by its own blurred mirror image and a player under the cover.

Stops with an error if Aeri's code has changed too much, so a broken build is never released.
"""
import pathlib
import re
import sys

REPO = sys.argv[1]


def edit(path, *changes):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    for old, new in changes:
        text, n = re.subn(re.escape(old), lambda _: new.replace("<OLD>", old), text)
        if n != 1:
            sys.exit(f"{path}: expected one match, found {n}: {old}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


# Theme keys. "background": { "reflect": true, "reflect_size": 0.7 (the cover, of the view's
# height) }, "now_playing": { "player_under_cover": true }
edit("src/preset.rs",
     ("    pub fullscreen_fullbleed: Option<f32>,", "<OLD>\n    pub reflect: bool,\n    pub reflect_size: f32,"),
     ("            fullscreen_fullbleed: None,", "<OLD>\n            reflect: false,\n            reflect_size: 1.0,"),
     ("pub info_card_text_only: bool,", "<OLD>\n    pub player_under_cover: bool,"),
     ("info_card_text_only: false,", "<OLD> player_under_cover: false,"),
     # "chrome": { "bitchord_bar": true (laid out as BitChord's), "bar_in_fullscreen": true }
     ("    pub transport_shift_frac: f32,", "<OLD>\n    pub bitchord_bar: bool,\n    pub bar_in_fullscreen: bool,"),
     ("            transport_shift_frac: 0.0,", "<OLD>\n            bitchord_bar: false,\n            bar_in_fullscreen: false,"))

# `rotate` from 100: the art is a cover at the top left, `time` of the view's height, mirrored on
# from there; (rotate - 100) is the view's shape. From 200, only its foot, fading in down to
# `scale` of the way and a little darker.
edit("src/shader.rs",
     ("float vignette = 1.0 - dot(c, c) * 0.3;", "float vignette = u_rotate > 99.0 ? 1.0 : 1.0 - dot(c, c) * 0.3;"),
     ("vec2 w = clamp(uv + v_warp", "if (u_rotate > 99.0) uv = 1.0 - abs(mod(vec2(v_uv.x * mod(u_rotate, 100.0), v_uv.y) / u_time, 2.0) - 1.0);\n  <OLD>"),
     ("FRAG = vec4(color * u_alpha, u_alpha);",
      "float foot = u_rotate > 199.0 ? smoothstep(u_scale - 0.26, u_scale, v_uv.y) : 1.0;\n"
      "  if (u_rotate > 199.0) color *= 1.0 - 0.28 * foot;\n"
      "  FRAG = vec4(color * u_alpha * foot, u_alpha * foot);"),
     ("let vignette = 1.0 - dot(c, c) * 0.3;", "let vignette = select(1.0 - dot(c, c) * 0.3, 1.0, u.rotate > 99.0);"),
     ("let w = clamp(uv + in.warp", "if (u.rotate > 99.0) { uv = 1.0 - abs((vec2<f32>(in.uv.x * (u.rotate % 100.0), in.uv.y) / u.time) % vec2<f32>(2.0) - 1.0); }\n  <OLD>"),
     ("return vec4<f32>(color * u.alpha, u.alpha);",
      "let foot = select(1.0, smoothstep(u.scale - 0.26, u.scale, in.uv.y), u.rotate > 199.0);\n"
      "  color = color * select(1.0, 1.0 - 0.28 * foot, u.rotate > 199.0);\n"
      "  return vec4<f32>(color * u.alpha * foot, u.alpha * foot);"))

SHAPE = "rect.width() / rect.height().max(1.0)"
edit("src/ui/nowplaying.rs",
     ("let art = matches!(b.mode, BgMode::Kawarp | BgMode::CoverStatic);",
      "let reflect = b.reflect && b.mode == BgMode::CoverFullbleed && app.bg.is_some() && behind.is_some_and(|p| p.beside);\n"
      "    let cover_h = if reflect { deck_cover(b) } else { 1.0 };\n"
      "    let art = reflect || matches!(b.mode, BgMode::Kawarp | BgMode::CoverStatic);"),
     ("if themed && b.mode == BgMode::CoverFullbleed {", "if themed && b.mode == BgMode::CoverFullbleed && !reflect {"),
     ("time: app.bg_time as f32,", "time: if reflect { cover_h } else { app.bg_time as f32 },"),
     ("intensity: if b.mode == BgMode::CoverStatic", "intensity: if reflect || b.mode == BgMode::CoverStatic"),
     ("rotate: 0.0,", f"rotate: if reflect {{ 100.0 + {SHAPE} }} else {{ 0.0 }},"),
     ("Vec2::splat(rect.height())", "Vec2::splat(rect.height() * cover_h)"),
     ("side_by_side && b.mode != BgMode::CoverFullbleed", "side_by_side && (reflect || b.mode != BgMode::CoverFullbleed)"),
     ("    let k = b.scrim / 0.3;\n    if themed", f"""    // The cover's foot melts into its own blur, or is shaded, under the player on it.
    if themed && shows > 0.001 && behind.is_some_and(|p| p.beside) && b.fullbleed(app.fullscreen) && (deck_on(app, look) || cover_h < 1.0) {{
        let top = deck_rect(app, rect, rect.height() * cover_h).top() - rect.top();
        let foot = (top / rect.height().max(1.0) + 0.04).min(cover_h - 0.004);
        if reflect && let Some(bg) = app.bg.as_ref() {{
            let dim = |auto_dim: f32, readable: f32| (b.np_dim * auto_dim).min(1.0) * readable;
            bg.paint(&painter, rect, Params {{ time: cover_h, blend, intensity: 0.0, saturation: b.saturation, dim: dim(auto_dim, readable), dim_prev: dim_prev(&dim), scale: foot, contrast: b.np_contrast, dither: b.dither, rotate: 200.0 + {SHAPE}, alpha: shows }});
        }} else {{
            super::shell::vgradient(&painter, rect.with_min_y(rect.top() + (foot - 0.2) * rect.height()), Color32::TRANSPARENT, theme::shade(0.7 * shows));
        }}
    }}
<OLD>"""),
     # A cover on its own, or in a column, leaves room for the player under it.
     ("        None => col_art,", "        None if deck_on(app, look) => col_art.with_max_y(col_art.bottom() - 112.0),\n<OLD>"),
     ("        let col = Rect::from_min_max(col_art.min.lerp(col_panel.min, glide), col_art.max.lerp(col_panel.max, glide));",
      "<OLD>\n        let col = if deck_on(app, look) { col.with_max_y(col.bottom() - 112.0) } else { col };"),
     ("        card_at = col;", "<OLD>\n        deck_col = Some(col);"),
     ("    let mut card_at = content;", "<OLD>\n    let mut deck_col = None;"),
     ("    if np.shows_info_card(app.fullscreen) && card_vis", """    if deck_on(app, look) && !portrait {
        if beside_cover && panel_vis > 0.001 {
            let screen = ui.ctx().content_rect().size();
            let bottom = content.bottom() + np_padding(app)[1] + app.np_bar_height();
            let sheet = Rect::from_min_size(pos2(content.left() - np_padding(app)[0], bottom - screen.y), screen);
            let side = screen.y * deck_cover(&look.background);
            let r = deck_rect(app, sheet, side);
            deck(app, ui, r.with_max_x(r.right().min(right.left() - 12.0)), deck_scale(side), track, true, panel_vis);
        }
        let alone = if lyrics_only { (art_vis > 0.001).then_some((col_alone, art_vis)) } else { deck_col.map(|c| (c, 1.0)) };
        if let Some((col, shown)) = alone {
            let side = art_side(cs, col, app.fullscreen, window_w);
            let w = side.clamp(220.0, 960.0).min(col.width());
            let top = (col.top() + cover_drop(col.height(), side, 0.0, 0.0) + side + 43.0 + np.title_px * 1.4 + np.artist_px * 1.3).min(col.bottom() + 24.0);
            deck(app, ui, Rect::from_center_size(pos2(col.center().x, top + 45.0), vec2(w, 90.0)), 0.85, track, false, shown);
        }
    }
    if !(deck_on(app, look) && beside_cover) && np.shows_info_card(app.fullscreen) && card_vis"""),
     # The player bar in full screen, where the theme has it there.
     ("            body(app, &mut child, now);", """<OLD>
            if app.fullscreen && app.np_bar_height() > 0.0 {
                let bar = Rect::from_min_max(pos2(sheet.left(), sheet.bottom() - app.np_bar_height()), sheet.max);
                let [x, y] = app.look().chrome.bar_margin;
                let mut child = ui.new_child(egui::UiBuilder::new().max_rect(bar));
                super::shell::floating_bar(app, &mut child, Rect::from_min_max(bar.min + vec2(x, 0.0), bar.max - vec2(x, y)), now);
            }"""),
     ("let on = app.lyrics_hide_bar &&", "let on = app.lyrics_hide_bar && !app.look().chrome.bar_in_fullscreen &&"),
     ("let morphing = shown < 0.99 &&", "let morphing = !deck_on(app, app.look()) && shown < 0.99 &&"),
     ("let thick = 3.0 + 2.0 * lit;", 'let thick = if id == egui::Id::unique("deck-seek") { 4.0 } else { 3.0 } + 2.0 * lit;'))
with open("src/ui/nowplaying.rs", "a", encoding="utf-8", newline="") as f:
    f.write((pathlib.Path(__file__).parent / "player.rs").read_text(encoding="utf-8"))

# The setting that puts the player under the cover in any theme.
edit("src/ui/mod.rs",
     ("if self.fullscreen { 0.0 } else { self.bar_height() * (1.0 - self.bar_away) }", "if self.fullscreen && !(self.look().chrome.bar_in_fullscreen && self.look().chrome.player_bar == crate::preset::PlayerBar::Floating && self.shown_video().is_none()) { 0.0 } else { self.bar_height() * (1.0 - self.bar_away) }"),
     ("    lyrics_hide_bar: bool,", "<OLD>\n    player_under_cover: bool,"),
     ('lyrics_hide_bar: get("lyrics_hide_bar").is_some_and(|v| v == "1"),', '<OLD>\n            player_under_cover: get("player_under_cover").is_some_and(|v| v == "1"),'),
     ('storage.set_string("lyrics_hide_bar", b(self.lyrics_hide_bar));', '<OLD>\n        storage.set_string("player_under_cover", b(self.player_under_cover));'))
edit("src/ui/pages.rs",
     ('        setting_row(ui, tr!("settings-lyrics-hide-bar"),',
      '        setting_row(ui, "Player under the cover", Some("In Now playing, the song, its seek bar and controls sit under the cover in every theme. The BitChord themes always have it."), |ui| {\n'
      '            toggle(ui, &mut app.player_under_cover, "Player under the cover");\n        });\n        divider(ui);\n<OLD>'))

# BitChord's bar: the song a block in the middle with the seek line under it and its menu at the
# end, then the icons in BitChord's order with the volume last.
edit("src/ui/shell.rs",
     # The search box's end icon as far in as the one at its start.
     ("pos2(rect.right() - 25.0, rect.center().y)", "pos2(rect.right() - 22.0, rect.center().y)"),
     ("pos2(rect.right() - 57.0, rect.center().y)", "pos2(rect.right() - 54.0, rect.center().y)"),
     # In a narrow window buttons fold away before the song's name is cut to a letter.
     ("(0..6).find(|&fold| fits(place(plain_text, fold).3, fold).2 >= 36.0)", "(0..6).find(|&fold| fits(place(plain_text, fold).3, fold).2 >= 36.0 && (!look.chrome.bitchord_bar || place(plain_text, fold).2 >= plain_text.min(130.0)))"),
     ("    let track_rect = full.shrink2(vec2(inset, 0.0));",
      "    let ours = look.chrome.bitchord_bar && full.width() >= 840.0;\n"
      "    let block_x = full.width() * 0.315;\n"
      "    let track_rect = if ours { full.shrink2(vec2(block_x, 0.0)).with_max_y(full.bottom() - 7.0) } else { full.shrink2(vec2(if look.chrome.bitchord_bar { 36.0 } else { inset }, 0.0)) };"),
     ("(row.center().x - block / 2.0 + art_side / 2.0).max(", "(if ours { full.left() + block_x + art_side / 2.0 } else { row.center().x - block / 2.0 + art_side / 2.0 }).max("),
     ("let show_time = time_fits &&", "let show_time = !ours && time_fits &&"),
     ("    // Left: now playing\n    if let Some(t) = &track {", "<OLD>\n        let cy = if ours { cy - 4.0 } else { cy };"),
     ("let kr = Rect::from_center_size(pos2(menu_x + 34.0, cy), Vec2::splat(30.0));", "let kr = Rect::from_center_size(pos2(if ours { full.right() - block_x - 14.0 } else { menu_x + 34.0 }, cy), Vec2::splat(30.0));"),
     ("if !chrome.like_on_hover || on_song || ui.data(", "if ours || !chrome.like_on_hover || on_song || ui.data("),
     ("    let mut rx = row.right();", "    let mut rx = row.right() - if ours { 40.0 } else { 0.0 };\n    let first_x = rx;"),
     ("        let r = button_rect(rx);\n", "        let nth = ((first_x - rx) / right_button_step).round() as usize;\n"
      "        let r = button_rect(if ours && fold == 0 { first_x - [3.0, 4.0, 0.0, 1.0, 2.0][nth.min(4)] * right_button_step } else { rx });\n"),
     # What's open (lyrics, queue) is lit by a soft disc behind its button.
     ("        let mut child = ui.new_child(egui::UiBuilder::new().max_rect(r));\n        child.multiply_opacity(bar_rest);\n        let resp = icon_button(&mut child, glyph, size, name, active);\n        if active {", "        if active && nth > 0 && look.chrome.bitchord_bar {\n            ui.painter().circle_filled(r.center(), (size + 16.0) / 2.0, theme::glass(0.2));\n        }\n        let mut child = ui.new_child(egui::UiBuilder::new().max_rect(r));\n        child.multiply_opacity(bar_rest);\n        let resp = icon_button(&mut child, glyph, size, name, active);\n        if active && !look.chrome.bitchord_bar {"),
     ("Rect::from_center_size(pos2(rx - 16.0, cy), Vec2::splat(32.0))", "Rect::from_center_size(pos2(if ours { row.right() - 18.0 } else { rx - 16.0 }, cy), Vec2::splat(32.0))"))

# Updates come from this repository's releases: each official one, with all this added.
edit("src/update.rs",
     ('ALL_RELEASES: &str = "https://api.github.com/repos/grapedjuice/aeri', f'ALL_RELEASES: &str = "https://api.github.com/repos/{REPO}'),
     ('BY_TAG: &str = "https://api.github.com/repos/grapedjuice/aeri', f'BY_TAG: &str = "https://api.github.com/repos/{REPO}'),
     ('pub const RELEASES: &str = "https://github.com/grapedjuice/aeri', f'pub const RELEASES: &str = "https://github.com/{REPO}'))
print("BitChord added.")
# The big cover: a small one until it's here, and the next song's fetched ahead.
edit("src/ui/nowplaying.rs",
     ("egui::Image::new(url).load_for_size(ui.ctx(), area.size())", "cover_soon(ui.ctx(), song, url, area.size())"),
     ('    let t = theme::anim_bool_timed(ctx, "np-open",', "    covers_ahead(app, ctx);\n<OLD>"))

# Up next beside the lyrics (Settings > Appearance) over a mirrored cover too, with the room.
edit("src/ui/nowplaying.rs",
     ("    columns && content_wide(app, ctx, content)", "    if look.background.reflect {\n        return !corner && content_wide(app, ctx, content) && app.shown_video().is_none() && content.width() >= 1200.0;\n    }\n<OLD>"))
