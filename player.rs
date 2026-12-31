
// ------------------------------------------------------------------ player under the cover
// Added by mirror.py. On with the theme key "now_playing": { "player_under_cover": true },
// or in every theme with Settings › Appearance › Player under the cover.

/// Whether it is on.
fn deck_on(app: &App, look: &crate::preset::Preset) -> bool {
    look.now_playing.player_under_cover || app.player_under_cover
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
    let soft = theme::with_alpha(Color32::WHITE, 0.7);
    let mut y = r.top();
    if song {
        text_at(ui, r.min, &track.title, theme::weighted(crate::preset::Weight::Bold, 23.0 * s), Color32::WHITE, r.width());
        let font = theme::weighted(crate::preset::Weight::Regular, 18.0 * s);
        widgets::linked_text(ui, r.min + vec2(0.0, 30.0 * s), &track.artist_line(), &track.artists, font, soft, r.width(), &mut app.actions);
        y += 70.0 * s;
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
    y += 56.0 * s;
    let playing = app.playing() || app.buffering;
    let gap = (r.width() * 0.2).min(88.0 * s);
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
