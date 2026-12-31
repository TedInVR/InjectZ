# 0.3.44 — Percentage depth for IW3 and Reframe

- Offer the same percentage depth choices for photo conversions in IW3 and Apple Reframe, preserving older saved settings.
- Estimate IW3 separation from the mapped depth and measure Reframe views to approach the chosen value.

# 0.3.43 — Clearer hover help

- Explain stereo formats, engine-specific depth, wigglegram controls and lenticular settings when hovering over their labels or controls.

# 0.3.42 — SHARP export filenames

- Name SHARP exports using the selected depth percentage instead of the calculated camera separation.

# 0.3.41 — Estimated SHARP depth percentages

- Estimate the SHARP camera separation for a chosen near-to-far disparity percentage; retain legacy saved-preset baselines.
- Account for stereo-window cropping and report when window protection cannot reach a target without cropping the entire image.

# 0.3.40 — Wigglegram and lenticular layout

- Separate the two shaded areas and clarify the wigglegram controls.

# 0.3.39 — Experimental lenticular export

- Interlace SHARP side-to-side views into a calibrated PNG, with optional JPEG views and print controls.
- Allow up to 120 middle frames.

# 0.3.38 — Installation reliability

- Correct IW3 Python import setup and repair invalid upstream GUI spans in the new checkout.
- Check for FFmpeg before installation and direct new users to current source.

# 0.3.37 — Best Depth video preset

- Use 1.7 strength and leave Inpaint Max Width blank in the new Best Depth preset. Existing presets are preserved.

# 0.3.36 — Identify depth models in exports

- Include the IW3 model used in layered depth-map filenames.

# 0.3.35 — Clear depth map filenames

- Name IW3 layered depth-map exports “Depth Map” without an unrelated stereo strength value.

# 0.3.34 — IW3 photo model installation

- Check IW3 photo-model availability, dim missing and unavailable models, and offer staged installation when selected.
- Identify video-only and unsupported models and protect existing checkpoints during installation.

# 0.3.33 — Framing controls and IW3 video

- Align the stereo export controls and make color border and stereocard frame mutually exclusive.
- Add a separate IW3 video window with a Max Depth preset and independent named video presets.

# 0.3.32 — Expandable controls and color borders

- Put export, edge-softening and wigglegram settings in separate shaded sections beneath their buttons.
- Add color selection for borders, including still images and wigglegram frames, and save it in presets.
- Default wigglegrams to 60 middle frames and 12 fps.

# 0.3.31 — Clearer engine options

- Group SHARP animation and edge softening separately, hide them for other engines, and keep application presets visible.
- Simplify the additional export labels.

# 0.3.30 — Even borders and stacked viewing guides

- Make shared Left / Right / Left borders match the outer borders.
- Add even black borders and matching labels for both eyes of Parallel above Crossview exports.

# 0.3.29 — Named viewing guides

- Replace L/R/L letters with parallel and crossview captions under the outer views, leaving the middle blank.

# 0.3.28 — Clearer Left / Right / Left guides

- Enlarge fusion dots, separate fused L/R labels, and add 2% black borders with black guides on white strips.

# 0.3.27 — Left / Right / Left viewing guides

- Add black margins, white fusion dots and offset L/R/L eye labels to Left / Right / Left exports.

# 0.3.26 — Batch photo conversion

- Queue multiple dropped or selected photos for sequential conversion with the same settings.
- Keep separate stereo-eye import in the File menu; stop the queue safely on errors or by user request.

# 0.3.25 — Level rise and stereo preview

- Keep rise camera framing level with a selected pivot and automatically open selected stereo video.

# 0.3.24 — Restore rise pivot and order playback speeds

- Restore pivot selection for Rise / Forward Loop and list 6 fps first while retaining existing preset speeds.

# 0.3.23 — Slower wigglegrams and level rise loop

- Add 6 fps playback, remove 3× stereo strength, and keep the camera level during the rise loop.

# 0.3.22 — Square and raised camera loops

- Add forward-right-back-left and rise-forward-down-back animation paths.

# 0.3.21 — Stronger circular motion

- Balance circular sideways travel with forward travel, and add three stronger stereo video settings.

# 0.3.20 — Stereo and circular wigglegrams

- Add a circular/oval path, parallel stereo video export with independent stereo strength, and stronger zoom settings.
- Preserve animation frame dimensions when using a selected pivot; large moves can reveal incomplete edges.

# 0.3.19 — Zoom wigglegrams

- Add forward-and-back camera motion with adjustable strength for SHARP wigglegrams and view sequences.
- Move program-wide preset controls to the bottom of Additional Export Options.

# 0.3.18 — Simpler photo drop

- Load a single dropped image directly as a 2D photo, without an arrangement dialog.

# 0.3.17 — Wigglegram pivot selection

- Choose a point to keep approximately steady in SHARP wigglegrams and exported views, or retain automatic alignment.

# 0.3.16 — Updated user guide

- Document stereo imports, export options, SHARP wigglegrams and view sequences, stereo-card frames, presets, and the Apps menu.

# 0.3.15 — Related app descriptions

- Add offline descriptions to the built-in Apps menu when an app is not installed.

# 0.3.14 — Export SHARP view sequences

- Export numbered, lossless, left-to-right PNG views with both endpoints; select up to 60 intermediate views.
- Save view sequences, wiggle videos, or both, and retain compatibility with existing presets.
- Locate installed built-in apps and remember the location without duplicate menu items.

# 0.3.13 — Stereo-card frames for still exports

- Apply the selected card color, arch and caption consistently to every stereo still format and separate eyes.
- Keep matched captions at the stereo window, and preserve card colors in anaglyphs.

# 0.3.12 — Stereo-card caption layout

- Match bottom border to side borders when there is no caption.
- Fit centered captions into up to two lines with generous side margins.

# 0.3.11 — Stereo-card wigglegram framing

- Add optional arched card framing, background color, and caption to SHARP wigglegram exports after rendering.

# 0.3.10 — Existing stereo images and Apps menu

- Import parallel, crossview, and separate stereo eyes for still exports; wigglegrams reconstruct the left eye with SHARP.
- Add built-in related-app links and user-configurable application shortcuts.

# 0.3.9 — Update options in Help

- Show update commands in both Help and Inject Z menus, keeping automatic-update checks synchronized.

# 0.3.8 — Multi-frame wigglegram and simplified controls

- Add optional SHARP MP4 animation with intermediate-view and frame-rate controls.
- Group additional export and preset controls in a collapsed section and allow resizing the main window.

# 0.3.7 — Named conversion presets

- Save, recall, replace, and delete named conversion settings on the main screen.

# 0.3.6 — More stereo layouts and finishing options

- Add left/right/left and stacked parallel/crossview formats.
- Add optional black borders and rounded corners after conversion.
- Avoid SHARP window-shift edge artifacts by cropping to the shared view.

# 0.3.5 — Correct SHARP portrait orientation

- Match SHARP prediction orientation and horizontal camera field of view for photos with EXIF rotation 6 or 8. This fixes rendering landscape frames around portrait reconstructions. Existing reconstructions remain usable.
- Native Mac rendering verification remains necessary.

# 0.3.4 — Conversion previews

- Open the converted image without automatically revealing it in Finder. The Show Result in Finder button still reveals the result.
- Native macOS verification remains necessary.

# 0.3.3 — Reframe cleanup

- After verified exports, select and verify the exact two generated photo IDs, recheck the working library, delete those temporary copies via Photos, verify removal, delete the empty album and quit Photos. Recently Deleted is not emptied. Failed conversions retain recovery copies.
- Cleanup failure is reported with its session log instead of silently claiming success.
- Native AppleScript compilation and Photos UI behavior still require Mac verification.

# 0.3.2 — Reframe working-library verification

- Resolve the ~/InjectZ symlink before comparing the working library path with Photos open files. Fixes false rejection after moving Inject Z to /Applications. The exact working-library check remains required before import.
- Published through the existing source-update channel. Native macOS compilation and Reframe operation require device verification.

# Change history

## 0.3.1 source-update candidate — 2026-10-24

- In-app Check for Updates now prepares and verifies the update instead of opening a release page.
- Added Automatically Update While Closed and a per-user 15-minute LaunchAgent.
- Commit-pinned downloads, payload checksums, local build/sign verification, backup and rollback.
- Preserve models, runtimes, custom IW3 settings, saved editor sessions, existing icon and signing identity.
- One-time activation command for existing installations. Native Mac compilation and scheduled operation still need device verification.

## Unreleased — 2026-10-12

- Added 18 supplied M4A completion tracks to the existing collection, bringing the bundled file count to 46. Lyrics-only text files are excluded.

## Unreleased — 2026-10-11

- Includes 28 completion melodies with automatic installation into new builds.

- Completion audio alerts with imported recordings, favorite selection, previews, and a persistent shuffled cycle.
- Deferred photo loading when launched by dropping a photo onto the app.
- Direct full-width Quick Look output preview.


## Source snapshot 2026.10.04

- Captured the currently installed Swift GUI, helpers, icon/header assets and dependency version inventories.
- SHARP: compute a scene-dependent far clipping distance rather than truncating distant geometry at the renderer's default of 100. The sky correction was confirmed by the owner in normal conversions.
- SHARP: optional narrow depth-boundary softening with independent radius and strength controls, disabled by default. Installed source verified; broad image-quality testing remains pending.
- IW3: restore strengths 1.0 through 6.0; retain the plain Inject Z window title.
- IW3: expose photo settings only, add per-setting explanations and display resolved defaults.
- IW3: use all four border strips when calculating protected convergence, while allowing interior objects to protrude when their depth permits.
- Retain multi-format output, Depth filename tokens, Reframe dimension normalization and window protection, successful-output Quick Look, error foregrounding, and completed-album cleanup.
- Remove the exported obsolete BeforeR15 backup from the repository package.
- Add setup/distribution documentation. No conversion behavior was changed during repository preparation.

## Source snapshot 2026.09.29

- Initial source upload for collaboration; includes multi-output GUI and Reframe size-normalization recovery.



## Unreleased — 2026-10-18

- Added Help → Support Inject Z with optional Ko-fi, PayPal and Patreon links. No unsolicited prompts or changes to conversion features.

