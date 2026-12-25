# Automation scripts (reference copy) — GB-100 worm gearbox

These scripts are the Python / Autodesk Inventor COM automation used to build, check and document the GB-100 right-angle worm gearbox (Rev C2). They are included for provenance and review.

## What is here

| Group | Files |
|---|---|
| Parameters & common | `gb_dims.py` / `gb_dims.json` (controlled dimension manifest), `gb_common.py`, `calc_gearbox.py`, `gb_preflight.py` |
| Model builders | `build_housing.py`, `build_cover_gasket.py`, `build_retainers.py`, `build_shafts_bearings.py`, `build_hardware.py`, `build_assembly.py`, `build_exploded.py` |
| Conjugate worm wheel (Rev C) | `conj_wheel_gen.py`, `conj_export_wheel_step.py`, `ext_build_conj_wheel.py`, `ext_gear_lib.py`, `ext_build_newparts.py`, `ext_custom_materials.py`, `ext_add_drive.py`, `ext_fix_shcs.py`, `ext_animate.py`, `ext_verify_revB.py`, `ext_set_designer.py` |
| Drawings | `draw_assembly.py`, `draw_housing.py`, `draw_cover.py`, `draw_retainer.py`, `draw_gasket.py`, `draw_input_shaft.py`, `draw_output_shaft.py`, `draw_worm_wheel.py`, `draw_oilseals.py`, `draw_key.py` |
| Packages, renders & docs | `make_package.py`, `make_manifest.py`, `make_bom_csv.py`, `make_renders.py`, `set_cameras.py`, `exploded_preview.py`, `make_report.py`, `fa_md_render.py`, `make_progress.py` |
| Checks | `qa_check.py`, `final_check.py`, `placements.py` / `placements.json` |
| Private helpers | `private_exec.py`, `private_export_list.py`, `private_inventor_finalize.py`, `sb_util.py` — small session/utility helpers used by the builder scripts |

The analysis calculations (TCA, FE stress, durability rating, lubrication and virtual tests) live next to their reports under `reports/analysis/` (for example `reports/analysis/TCA/`, `reports/analysis/Stress/`, `calc_rating_fatigue.py`, `calc_virtual_tests.py`) and are not duplicated here.

## Notes before running anything

- They target **Autodesk Inventor Professional 2027** through `win32com` and were written for the author's original project paths (`01_Models/`, `04_Drawings/`, `06_Analysis/`, `08_Reports/`, …).
- Local machine paths in these copies have been redacted (`<WORKSPACE>`, `<REPO_ROOT>`, `<USERPROFILE>`). Output paths follow the original layout rather than this repository's normalized `cad/`, `drawings/`, `reports/` structure, so the scripts need path adaptation before they can regenerate files.
- `make_progress.py` writes a `progress.html/json` dashboard that is not part of this repository.
- Build scripts overwrite model and output files. Do not run them against the only copy of your CAD.
