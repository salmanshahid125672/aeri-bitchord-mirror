"""Writes the two themes into the folder given: BitChord Mirror, and BitChord (as BitChord
Desktop looks), which is the same but for what's set here."""
import copy
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1])
mirror = json.loads((pathlib.Path(__file__).parent / "bitchord-mirror.json").read_text(encoding="utf-8"))
base = copy.deepcopy(mirror)
mirror["now_playing"].update(info_card=False, fullscreen_progress_px=0)
mirror["app"]["bar_alpha"] = 0.4
# Every corner the same shape, and highlights as far from their icons as from the edges.
mirror["app"]["squircle"] = False
mirror["app"]["nav_item"]["side_margin"] = 0
mirror["chrome"].update(bitchord_bar=True, bar_in_fullscreen=True, like_on_hover=True, bar_np_alpha=0.26, bar_border_alpha=0.12,
                        progress_px=2.5, bar_title_px=14.5, thumb_px=46, thumb_radius=6,
                        bar_max_px=900, transport_gap=0.84, play_scale=1.25)
mirror["app"]["row_look"]["menu_dots_across"] = True
mirror["app"]["icons"]["lyrics"] = {
    "view": [24, 24], "stroke": 1.9,
    "d": "M5 3.5 H19 Q21.5 3.5 21.5 6 V15 Q21.5 17.5 19 17.5 H11.5 L7 21.5 V17.5 H5 Q2.5 17.5 2.5 15 V6 Q2.5 3.5 5 3.5 M8.5 8.5 H10.5 V10.5 Q10.5 12 9 12.8 M13.5 8.5 H15.5 V10.5 Q15.5 12 14 12.8"}

main = copy.deepcopy(mirror)
main.update(id="bitchord", name="BitChord",
            blurb="BitChord Desktop: the whole player under the cover, no bar, over its own dark blur, with big lyrics beside it.")
for key in ("reflect", "fullscreen_fullbleed", "fullbleed_fade", "fade", "intensity"):
    main["background"].pop(key, None)
main["chrome"]["bar_in_fullscreen"] = False
main["now_playing"]["player_under_cover"] = True
main["background"].update(mode="kawarp", speed=0.14, scale=1.15, saturation=1.35, np_dim=0.72, auto_dim=0.55, auto_dim_from=0.3,
                          scrim_gradient=[0.0, 0.22], scrim_across=False)
main["cover"].update(layout="split", radius=10, size=0.9, size_vh=0.74, shadow=0.42, shadow_blur=40, shadow_offset=14)
main["cover"]["fullscreen"].update(layout="split", shadow=0.42)
main["now_playing"].update(title_px=17, artist_px=14, panel_frac=[0.435, 0.435])
for key in ("fullscreen_panel_frac", "title_shadow"):
    main["now_playing"].pop(key, None)

classic = copy.deepcopy(main)
classic.update(id="bitchord-classic", name="BitChord Classic",
               blurb="The cover and big lyrics over a dark blur, with everything else in the bar along the bottom.")
classic["now_playing"]["player_under_cover"] = False
classic["now_playing"]["panel_frac"] = [0.47, 0.47]
classic["chrome"] = dict(base["chrome"], bar_max_px=1100)
classic["app"]["icons"].pop("lyrics")
classic["app"]["row_look"]["menu_dots_across"] = False
classic["background"]["np_dim"] = 0.6
classic["cover"].update(size_vh=0.63, radius=6)
main["lyrics"].update(font_vw=[2.6, 2.8, 11.8])
main["now_playing"].update(panel_frac=[0.48, 0.48], title_px=19, artist_px=15)
main["cover"].update(size_vh=0.65, radius=14)

aura = copy.deepcopy(mirror)
aura.update(id="bitchord-aura", name="BitChord Aura",
            blurb="Every page in the song's own colours, the library in the sidebar, and the song in a card in the player bar.")
aura["accent"] = "#FA5A78"
aura["background"].update(solid="#14110F", saturation=1.35, page_dim=0.42)
aura["app"].update(text_color="#F7F3EE", text_dim="#B9B2AB", sidebar_alpha=0.22, sidebar_border=0.09, bar_alpha=0.34, heading_px=26,
                   header_title_px=36, menu_color="#1F1B19", card_radius=11, thumb_radius=6)
aura["app"].pop("page_wash", None)
aura["app"].pop("page_wash_color", None)
aura["app"]["glass"]["bar"] = [36, 1.45, 1]
aura["app"]["nav_item"].update(library_rows=True, height=31, width=250, radius=9, selected=0.2, playlists_label="Playlists")
aura["app"]["card_look"].update(title_px=14.5, shadow=None)
aura["app"]["search_look"]["max_px"] = 420
aura["chrome"].update(bitchord_bar=False, song_card=True, bar_height=86, bar_radius=22, bar_margin=[24, 18], bar_max_px=1120,
                      bar_color="#2A231C", bar_border_alpha=0.17, bar_shadow=[6, 26, 0.3], bar_np_alpha=0.2, bar_pad=[16, 0],
                      track_block=[0.13, 13], thumb_radius=9, bar_title_px=15, bar_byline_px=13, bar_byline_alpha=0.85,
                      progress_px=4, progress_track=0.2, transport_gap=0.72, play_scale=1.1, transport_shift=-6, icon_scale=0.95,
                      volume_on_hover=False, like_on_hover=False, time_alpha=0.85)
aura["chrome"].pop("progress_inset", None)

for theme in (main, classic, mirror, aura):
    (out / f"{theme['id']}.json").write_text(json.dumps(theme, indent=2) + "\n", encoding="utf-8")
