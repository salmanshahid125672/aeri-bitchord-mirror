"""Writes the two themes into the folder given: BitChord Mirror, and BitChord (as BitChord
Desktop looks), which is the same but for what's set here."""
import copy
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1])
mirror = json.loads((pathlib.Path(__file__).parent / "bitchord-mirror.json").read_text(encoding="utf-8"))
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
            blurb="BitChord Desktop: the cover with its seek bar and controls under it, over its own dark blur, with big lyrics beside it.")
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

for theme in (mirror, main):
    (out / f"{theme['id']}.json").write_text(json.dumps(theme, indent=2) + "\n", encoding="utf-8")
