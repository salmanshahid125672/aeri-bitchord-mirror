
// ------------------------------------------------------------------ player under the cover
// Added by mirror.py. On with the theme key "now_playing": { "player_under_cover": true },
// or in every theme with Settings › Appearance › Player under the cover.

/// Whether it is on: it stands in for the player bar, so only where there's room for it (the
/// bar does it all otherwise).
fn deck_on(app: &App, _look: &crate::preset::Preset) -> bool {
    app.np_bare
}

/// How tall the cover on the left is, of the view's height.
fn deck_cover(b: &crate::preset::Background) -> f32 {
    if b.reflect && b.mode == crate::preset::BgMode::CoverFullbleed { b.reflect_size.clamp(0.3, 1.0) } else { 1.0 }
}

/// How big it is drawn, by the cover's size.
fn deck_scale(side: f32) -> f32 {
    (side / 960.0).clamp(0.85, 1.15)
}

/// Where it goes on `sheet`, whose left a cover `side` wide fills.
fn deck_rect(app: &App, sheet: Rect, side: f32) -> Rect {
    let s = deck_scale(side);
    let h = 150.0 * s;
    let bottom = sheet.bottom() - app.np_bar_height() - np_padding(app)[1] - if app.fullscreen { 14.0 } else { 20.0 };
    let inset = if side < sheet.height() - 1.0 { 0.08 } else { 0.14 };
    Rect::from_min_max(pos2(sheet.left() + side * 0.08, bottom - h), pos2(sheet.left() + side * (1.0 - inset), bottom))
}

/// The song, its seek bar with the times under it, and the controls.
/// `song`: with the title and artists, where nothing else shows them.
fn deck(app: &mut App, ui: &mut Ui, r: Rect, s: f32, track: &crate::model::Track, song: bool, shown: f32) {
    let mut child = ui.new_child(egui::UiBuilder::new().max_rect(r));
    child.multiply_opacity(shown);
    let ui = &mut child;
    let s = if song { s } else { 1.05 };
    let soft = theme::with_alpha(Color32::WHITE, 0.7);
    let mut y = r.top();
    if song {
        text_at(ui, r.min, &track.title, theme::weighted(crate::preset::Weight::Bold, 23.0 * s), Color32::WHITE, r.width());
        let font = theme::weighted(crate::preset::Weight::Regular, 18.0 * s);
        widgets::linked_text(ui, r.min + vec2(0.0, 30.0 * s), &track.artist_line(), &track.artists, font, soft, r.width(), &mut app.actions);
        y += 70.0 * s;
    }
    if !song {
        let np = &app.look().now_playing;
        let up = 22.0 + (np.title_px * 1.4 + np.artist_px * 1.3) / 2.0;
        deck_buttons(app, ui, r.right(), y - up);
    }
    let times = song_times(app, track);
    if times.1 > 0.0 {
        let hit = Rect::from_center_size(pos2(r.center().x, y), vec2(r.width(), 22.0));
        seek_line(app, ui, hit, egui::Id::unique("deck-seek"), times, Color32::WHITE);
        let font = theme::semibold(12.5 * s);
        let at = y + 18.0 * s;
        widgets::time_at(ui, pos2(r.left(), at), egui::Align2::LEFT_CENTER, &super::fmt_time(times.0 as u32), font.clone(), soft);
        let left = format!("-{}", super::fmt_time((times.1 - times.0).max(0.0) as u32));
        widgets::time_at(ui, pos2(r.right(), at), egui::Align2::RIGHT_CENTER, &left, font, soft);
    }
    y += if song { 56.0 } else { 70.0 } * s;
    let playing = app.playing() || app.buffering;
    let gap = if song { (r.width() * 0.2).min(88.0 * s) } else { r.width() * 0.245 };
    let at = |k: f32| pos2(r.center().x + gap * k, y);
    if cover_glyph(ui, at(-1.0), icon::SKIP_BACK, 30.0 * s, "deck-prev", crate::tr!("ui-previous"), true).clicked() {
        app.prev();
    }
    if cover_glyph(ui, at(0.0), ' ', 44.0 * s, "deck-play", if playing { crate::tr!("ui-pause") } else { crate::tr!("ui-play") }, true).clicked() {
        app.actions.push(Action::TogglePlay);
    }
    if playing {
        widgets::pause_bars(ui, at(0.0), 16.0 * s, Color32::WHITE);
    } else {
        widgets::play_triangle(ui, at(0.0), 16.0 * s, Color32::WHITE);
    }
    if cover_glyph(ui, at(1.0), icon::SKIP_FORWARD, 30.0 * s, "deck-next", crate::tr!("ui-next"), true).clicked() {
        app.next();
    }
    if cover_glyph(ui, at(-1.85), icon::SHUFFLE, 19.0 * s, "deck-shuffle", crate::tr!("ui-shuffle"), app.queue.shuffled()).clicked() {
        app.toggle_shuffle();
    }
    let (glyph, on) = match app.queue.repeat {
        super::Repeat::Off => (icon::REPEAT, false),
        super::Repeat::All => (icon::REPEAT, true),
        super::Repeat::One => (icon::REPEAT_1, true),
    };
    if cover_glyph(ui, at(1.85), glyph, 19.0 * s, "deck-repeat", crate::tr!("ui-repeat"), on).clicked() {
        app.queue.repeat = app.queue.repeat.next();
    }
}

// ------------------------------------------------------------------ the big cover, sooner

/// The size a cover `side` points tall is fetched at, as `paint_fullbleed` picks it.
fn big_cover_px(ctx: &egui::Context, side: f32) -> u32 {
    let want = (side * ctx.pixels_per_point()) as u32;
    [360u32, 544, 720, 960, 1200].into_iter().find(|&s| s >= want).unwrap_or(1200)
}

/// The cover at `url`, or a smaller one of it until that's here (or if it can't be had).
fn cover_soon(ctx: &egui::Context, song: &crate::model::Track, url: String, size: Vec2) -> egui::load::TextureLoadResult {
    let ready = |r: &egui::load::TextureLoadResult| matches!(r, Ok(egui::load::TexturePoll::Ready { .. }));
    let big = egui::Image::new(url.clone()).load_for_size(ctx, size);
    if ready(&big) {
        return big;
    }
    // Of the same picture, so it's cut the same: some hosts have the one size.
    let Some(thumb) = song.thumbs.iter().find(|t| crate::model::sized(&t.url, 360) != t.url && crate::model::sized(&t.url, 1200) == crate::model::sized(&url, 1200)) else { return big };
    for px in [360, 120] {
        let small = egui::Image::new(crate::model::sized(&thumb.url, px)).load_for_size(ctx, size);
        if ready(&small) {
            return small;
        }
    }
    big
}

/// Under a theme whose cover fills Now playing's side: have this song's ready before it's
/// opened, and then the next song's.
fn covers_ahead(app: &App, ctx: &egui::Context) {
    let b = &app.look().background;
    if !b.reflect || b.mode != crate::preset::BgMode::CoverFullbleed {
        return;
    }
    let side = ctx.content_rect().height() * deck_cover(b);
    let px = big_cover_px(ctx, side);
    for song in [app.current(), app.queue.upcoming()].into_iter().flatten() {
        let Some(thumb) = crate::model::pick_thumb(&song.thumbs, px) else { continue };
        let url = crate::model::sized(&thumb.url, px);
        let _ = cover_soon(ctx, song, url.clone(), Vec2::splat(side));
        // On a slow connection the next one waits for this one.
        if !matches!(egui::Image::new(url).load_for_size(ctx, Vec2::splat(side)), Ok(egui::load::TexturePoll::Ready { .. })) {
            return;
        }
    }
}

// ------------------------------------------------------------------ without the player bar

/// Whether now playing goes without the player bar this frame: the player's under the cover,
/// with the bar's other buttons in the corners. Not for a video or in a small or tall window.
pub(super) fn bare(app: &App, ctx: &egui::Context) -> bool {
    let size = ctx.content_rect().size();
    (app.look().now_playing.player_under_cover || app.player_under_cover)
        && app.current().is_some()
        && app.shown_video().is_none()
        && size.x >= 940.0
        && size.y >= 560.0
        && size.x >= size.y * 1.15
}

/// The room kept under the cover for it.
const DECK_ROOM: f32 = 138.0;

/// The bar's other buttons, in now playing's corners: close, mini player and full screen, then
/// where it plays and the volume, then lyrics and the queue.
fn corners(app: &mut App, ui: &mut Ui, area: Rect, no_lyrics: bool) {
    const H: f32 = 44.0;
    let [pad_x, pad_y] = np_padding(app);
    let sheet = Rect::from_min_size(area.min - vec2(pad_x, pad_y), ui.ctx().content_rect().size());
    let back = |ui: &Ui, app: &App, r: Rect| {
        if let Some(g) = app.look().app.glass.tabs {
            crate::shader::frost(ui.painter(), r, crate::shader::Frost { look: g, radius: H / 2.0, opacity: ui.opacity(), fade: 0.0 });
        }
        ui.painter().rect_filled(r, H / 2.0, theme::with_alpha(Color32::WHITE, 0.08));
        ui.painter().rect_stroke(r, H / 2.0, egui::Stroke::new(1.0, theme::with_alpha(Color32::WHITE, 0.13)), egui::StrokeKind::Inside);
    };
    let top = sheet.top() + 16.0;
    let close = Rect::from_min_size(pos2(sheet.left() + 18.0, top), Vec2::splat(H));
    back(ui, app, close);
    if cover_glyph(ui, close.center(), icon::CHEVRON_DOWN, 20.0, "corner-close", crate::tr!("ui-close-now-playing"), true).clicked() {
        app.np_open = false;
        if app.fullscreen {
            app.set_fullscreen(ui.ctx(), false);
        }
    }
    let views = Rect::from_min_size(pos2(close.right() + 12.0, top), vec2(92.0, H));
    back(ui, app, views);
    if cover_glyph(ui, pos2(views.left() + 25.0, views.center().y), icon::PICTURE_IN_PICTURE, 18.0, "corner-mini", crate::tr!("ui-mini-shortcut"), true).clicked() {
        app.actions.push(Action::Mini(true));
    }
    let (glyph, name) = if app.fullscreen { (icon::SHRINK, crate::tr!("player-exit-full-screen")) } else { (icon::EXPAND, crate::tr!("player-full-screen")) };
    if cover_glyph(ui, pos2(views.right() - 25.0, views.center().y), glyph, 18.0, "corner-full", name, true).clicked() {
        let on = !app.fullscreen;
        app.set_fullscreen(ui.ctx(), on);
    }
    // Clear of the window's own buttons.
    let right = sheet.right() - if app.fullscreen { 18.0 } else { 160.0 };
    let sound = Rect::from_min_max(pos2(right - 226.0, top), pos2(right, top + H));
    back(ui, app, sound);
    let y = sound.center().y;
    let out = cover_glyph(ui, pos2(sound.left() + 24.0, y), icon::AIRPLAY, 18.0, "corner-output", crate::tr!("settings-output-device"), true);
    let opened = out.clicked();
    let popup = widgets::menu_popup(&out).align(egui::RectAlign::BOTTOM_START);
    super::pages::play_on_menu(app, opened, popup, 320.0);
    ui.painter().vline(sound.left() + 47.0, y - 10.0..=y + 10.0, egui::Stroke::new(1.0, theme::with_alpha(Color32::WHITE, 0.2)));
    super::shell::volume_slider(app, ui, Rect::from_center_size(pos2(sound.left() + 117.0, y), vec2(116.0, 20.0)), "corner-volume");
    let vol = app.audio.volume();
    let glyph = if vol == 0.0 { icon::VOLUME_X } else if vol < 0.5 { icon::VOLUME_1 } else { icon::VOLUME_2 };
    if cover_glyph(ui, pos2(sound.right() - 24.0, y), glyph, 18.0, "corner-mute", crate::tr!("ui-mute"), true).clicked() {
        super::mini::toggle_mute(app, ui);
    }
    // Lyrics and the queue, lit while they're open.
    let panels = Rect::from_min_max(pos2(sheet.right() - 24.0 - 92.0, sheet.bottom() - 22.0 - H), pos2(sheet.right() - 24.0, sheet.bottom() - 22.0));
    back(ui, app, panels);
    let lyrics_on = app.np_tab == NpTab::Lyrics && !no_lyrics;
    let queue_on = app.queue_shown();
    let panel = |ui: &mut Ui, x: f32, glyph: char, key: &str, name: &str, on: bool| {
        let c = pos2(x, panels.center().y);
        let clicked = cover_glyph(ui, c, ' ', 18.0, key, name, on).clicked();
        if on {
            ui.painter().circle_filled(c, H / 2.0 - 3.0, theme::with_alpha(Color32::WHITE, 0.92));
        }
        widgets::icon_at(ui, c, glyph, 18.0, if on { Color32::from_gray(24) } else { theme::with_alpha(Color32::WHITE, 0.92) });
        clicked
    };
    if panel(ui, panels.left() + H / 2.0, icon::MIC_VOCAL, "corner-lyrics", crate::tr!("settings-lyrics"), lyrics_on) {
        app.toggle_lyrics();
    }
    if panel(ui, panels.right() - H / 2.0, icon::LIST_MUSIC, "corner-queue", crate::tr!("ui-queue"), queue_on) {
        app.toggle_queue();
    }
}

/// The heart and the song's menu at the end of the title under the cover, `y` their middle.
fn deck_buttons(app: &mut App, ui: &mut Ui, right: f32, y: f32) {
    let heard = app.playing_track().or_else(|| app.current()).cloned();
    let Some(heard) = heard else { return };
    let at = Rect::from_center_size(pos2(right - 17.0, y), Vec2::splat(34.0));
    let mut menu = ui.new_child(egui::UiBuilder::new().scope_id(egui::Id::unique("deck-menu")).max_rect(at));
    let lyrics = app.np_tab == NpTab::Lyrics && !app.no_lyrics();
    options_menu(app, &mut menu, &heard, lyrics, false);
    let c = at.center() - vec2(44.0, 0.0);
    ui.painter().circle_filled(c, 17.0, theme::glass(0.09));
    let liked = app.heard_liked();
    let name = if liked { crate::tr!("ui-unlike") } else { crate::tr!("ui-like") };
    let clicked = cover_glyph(ui, c, ' ', 12.0, "deck-like", name, liked).clicked();
    let pop = theme::anim_bool(ui.ctx(), ("deck-liked", &heard.id), liked, 0.3);
    super::ratings::unlike_heart(ui, c, 17.0, pop, theme::lerp_color(Color32::WHITE, theme::RED, pop), theme::RED, 0.0);
    if clicked && let Some(action) = app.heard_like_action(!liked) {
        app.actions.push(action);
    }
}
