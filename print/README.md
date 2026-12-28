# Ready-to-print projects

PrusaSlicer project files (`.3mf`) for the narrow A24 controller. Each one holds
the parts, their orientation on the plate and the slicer settings, so you can
print without running the Python scripts in `cad/`. They were saved for a Prusa
Core One, 0.4 mm nozzle, 0.15 mm layers, PLA. Other slicers can usually open the
parts, but may ignore the settings.

| File | Contents |
|---|---|
| `narrow_tub/A24_tub.3mf` | Tub. Saved with 4 perimeters so the screw posts are solid; keep at least 4 |
| `narrow_tub/J10_assembly_platform.3mf` | Jig for pre-assembly |
| `narrow_tub/A24_shelf_and_A23_buzzer_clip.3mf` | Breadboard shelf and buzzer clip |
| `narrow_tub/L3_main_plate_and_screen_bezel_2-color.3mf` | Main plate and screen bezel, one filament change |
| `narrow_tub/L3_main_plate_and_screen_bezel_3-color.3mf` | The same parts, two filament changes |
| `narrow_tub/G2_grips_30deg_L_R.3mf` | Left and right grips |
| `narrow_tub/MK1_minikit_drill_template.3mf` | Only for a MiniKit without mounting holes |
| `trigger_pod/TPOD15_body.3mf` | Trigger pod body. The part inside is labelled TPOD14; it is the same shape |
| `trigger_pod/TPOD15_triggers_stands_keepers.3mf` | Triggers and switch stands, with spare keepers |
| `trigger_pod/TPOD15_keepers.3mf` | Keepers only. They are tiny and easy to lose |

- Print one plate file **or** the other, not both. The printer pauses at each
  filament change (M600). For a single color, delete the changes in the slicer.
- Sliced `.bgcode` files are not kept in git. They only suit the printer, nozzle
  and filament they were sliced for. Some are on the
  [narrow-A24 release](https://github.com/jlmyra/ESPNOW_Gamepad_Controller/releases/tag/narrow-A24),
  with a zip of all the STL files.
