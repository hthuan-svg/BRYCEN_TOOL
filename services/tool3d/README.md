## BRYCEN BPO 3D v1.0.0 — Windows Offline

# START
1. Extract the entire folder to a writable location.
2. Run START_BRYCEN_BPO_3D.bat.
3. The application opens in a local browser. No Python installation or Internet
   access is required.
4. The application creates workspace beside the launcher. Keep workspace when
   upgrading if local settings and work state must be retained.

# CAMERA
Double-click a camera image to reset zoom/pan. Double-click again at the
default view to expand that camera; double-click again to return to both cameras.

# RUNTIME SELF-TEST
From this folder run:
  runtime\python.exe -X utf8 app\portable_start.py --self-test

# INPUT LAYOUT
See docs/INPUT_LAYOUT.md and examples/brycen-input.json for custom sensor paths.

# INPUT-SCENE DATA FILES
Generated per-scene Error XML, a matching comments CSV, and work-info JSON/TXT
files are stored under a `00.Data` subfolder to keep them together at the top
of the input folder. The CSV is updated automatically when Error data is saved
and is regenerated from existing XML when the scene is loaded. It has one row
per comment, ordered by time, with track name and start/end frame columns; it
does not include comment IDs.
Existing files from the previous `Data` folder or the scene root are moved
there on first access if their matching file is not already present. Existing
`.lock` files are left untouched; new lock files are created under `00.Data`.
Raw camera/LiDAR data, `result`, and `brycen-input.json` are not moved.

The existing `Backup` folder stores automatic snapshots of Review Error XML.
They are grouped under `Backup/YYYYMMDD`; the newest snapshot for each scene is
kept for that day, while snapshots from earlier days remain available.

# LICENSES
See THIRD_PARTY_LICENSES.txt and runtime/LICENSE.txt.

This release folder does not include workspace data or test/demo point-cloud data.
