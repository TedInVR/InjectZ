# Inject Z — User Guide

Inject Z turns a normal photograph into a pair of slightly different views, one for each eye. When viewed using the appropriate stereo viewing method, the pair gives an impression of depth.

This guide explains the current photo-conversion app. If you have not installed it yet, start with the [README installation instructions](README.md) and [guided setup preview](SETUP_PREVIEW.md). A download of the source alone is not a ready-to-run installation.

## Your first conversion

1. Open **InjectZ.app** in your **InjectZ** folder, or use your existing Dock icon.
2. Click **Choose Photo…** for a 2D photograph, or drag one image into the window to load it as a 2D photo. See **Open an existing stereo image** for stereo inputs.
3. Select an **engine**: **SHARP (Gaussian splats)**, **IW3**, or **Apple Reframe**. Choose an engine whose setup is complete and whose model terms permit your use.
4. Choose a **depth** setting. **3% (Average)** is the default starting point for SHARP, IW3, and Apple Reframe.
5. Check the output format you want. If you are unsure, use **Parallel** for a side-by-side stereo pair, or **Anaglyph Dubois** if you have red/cyan glasses.
6. Leave **Allow window violations** unchecked for your first test. Find it under **Additional Export Options**; the section may remain collapsed.
7. Click **Convert** and wait for completion. If using Reframe, let the app operate Photos without clicking its controls or switching applications during processing.
8. On success, the result is saved beside your original photograph and opened in an Inject Z preview window. Close the preview when finished.

The app creates a separate result; it does not replace your original photograph. If a final output filename already exists, the app adds a number rather than overwriting it. SHARP export filenames show the selected depth percentage: for example, 5% is named `Depth5` and 9% is `Depth9`. Older SHARP presets using a legacy baseline retain that baseline in their filenames.

## Choosing an engine

### SHARP (Gaussian splats)

SHARP builds a representation of the scene, then renders two viewpoints. It can separate foreground objects from the background and create body/face contours, although its interpretation can still be wrong.

Use the **Depth** menu to adjust separation. If a shifted outline looks unnaturally sharp, see **SHARP Edge Softening** below.

SHARP needs its separate runtime, renderer and model. Its model is research-restricted: free or personal use does not automatically satisfy its agreement. See [third-party information](Docs/THIRD_PARTY.md).

### IW3

IW3 estimates a depth map, then uses it to construct stereo views. A depth map is an image that represents distance rather than ordinary colors.

When you select IW3, the **IW3 Model** menu appears. Choose a model you have already downloaded and prepared during setup. Selecting another model does not automatically install it.

Different models can interpret a photograph differently. If a result has halos, stretched backgrounds or incorrect object depth, try lower strength or compare another prepared model before changing many advanced settings.

### Apple Reframe

This uses the Reframe feature in Photos. Inject Z prepares two working copies and changes one eye's view, preserving the intentional one-eye workflow.

Photos must have Reframe available and use the separate **InjectZ Working Library.photoslibrary**. Accessibility and Photos automation permissions must be approved. The library guard blocks imports if it cannot verify the correct library.

During conversion, Photos comes to the front and its editor is operated automatically. Leave the controls alone until the run finishes or reports an error. Processing failures and available pan limits can vary by photograph. A daily quota has not been independently confirmed.

After successful completion, the app attempts to remove the temporary album. This cleanup is best effort; do not assume it permanently purges all imported media from Photos storage.

## Batch conversion

Drag two or more ordinary photos onto Inject Z, or select multiple photos with **Choose Photo**. Choose your engine, depth, formats and other options, then click **Convert**. Inject Z converts one photo at a time with those settings and saves each photo’s exports beside that photo. SHARP animations that use a pivot ask for a pivot separately for each photo. Apple Reframe uses the same guided workflow for each image.

The photo field shows the current photo and its place in the batch. Settings are locked while it runs. To stop after the current photo finishes, choose **File → Stop Batch After Current Photo**. If a conversion fails, the batch stops and reports how many photos completed and how many were not started; completed exports remain available. Choosing separate stereo-eye files remains a File-menu operation.

## Choosing output formats

You can check more than one format before clicking Convert. The app makes separate output files from the same stereo conversion.

| Format | What it means |
|---|---|
| **Parallel** | Full side-by-side stereo: left-eye view on the left, right-eye view on the right. Use a compatible stereo viewer or parallel free-viewing method. |
| **Crossview** | Side-by-side stereo with the eye order reversed, intended for cross-eyed viewing. |
| **Anaglyph Full Color** | Combines the eye views into a red/cyan image, preserving more color but potentially producing color conflicts or ghosting. |
| **Anaglyph Half Color** | A different red/cyan color treatment that reduces some color conflicts. |
| **Anaglyph Dubois** | Uses a color transformation intended to balance color and ghosting for red/cyan viewing. |

Anaglyphs require **red over the left eye and cyan over the right eye**. Their appearance also depends on the glasses and display. Ordinary side-by-side pairs require an appropriate stereo viewing method; simply looking at both halves normally will not produce the intended effect.

For comfortable viewing, reduce depth if the pair is difficult to fuse or causes eye strain.

## Additional Export Options

The five common stereo-format checkboxes stay on the main screen. Click **Additional Export Options** for the extra stereo formats and framing. When SHARP is selected, **Edge Softening** and **Wigglegram / Lenticular** expand shaded sections below their buttons; Wigglegram / Lenticular shows separate animation and lenticular boxes. Collapsing a section does not clear its settings. **Presets** remain visible on the main screen and apply to the whole app. The green window button can expand the app.

- **L/R/L** saves three images across with an automatic 2% black border around each view, with black alignment dots on a white strip above and black captions on a white strip below: “L/R PARALLEL VIEW” under the first view and “R/L CROSSVIEW” under the third, with no caption under the center. Fuse the left and center views for parallel viewing or the center and right views for crossview. Each caption may shimmer because it is visible to only one eye. The shared black columns between views are the same width as the outer border. These guides are added after conversion; any selected border or stereo-card frame is included inside the automatic black margins.
- **L/R over R/L** saves the parallel pair above the crossview pair, with an automatic 2% black border and single-width shared columns. A white strip below each pair labels both eyes identically: “L/R PARALLEL VIEW” above and “R/L CROSSVIEW” below, so the captions merge when the pair is fused. The labels and border are added after conversion, outside any selected border or stereo-card frame; this layout has no alignment dots.
- **Color Border** enables a colored border around each finished eye. It starts unchecked, with a thickness of 2% and black selected. Check it to use it; click the color selector to choose a different color. Checking **Stereocard Frame** turns off Color Border, and checking Color Border turns off Stereocard Frame. Its percentage is based on the shorter side of the image. **Corners** offers Square, Small Rounded, Medium Rounded, Large Rounded and View-Master; rounded corners use the selected border color. These are finishing operations after conversion.
- **Save separate L/R** is available for SHARP and imported stereo images. It exports a separate file for each eye.
- **Allow window violations** turns off automatic window protection when checked. Leave it unchecked unless you deliberately want to compare or allow an object to cross the window.

## Open an existing stereo image

You can reformat an existing stereo pair without making a new 2D-to-3D conversion.

1. Choose **File → Open Stereo Image…** and select **Parallel (Left / Right)** or **Crossview (Right / Left)** in the arrangement dialog. A single image dropped onto the app is loaded as a 2D photo.
2. To use two separate eye files, choose **File → Open Left and Right Images…** and select exactly two images. Dragging two or more ordinary photos loads a conversion batch. The dialog shows their filenames; choose which is the left eye.
3. Select one or more output formats, optional framing, and, if desired, **Save separate L/R**. Click **Convert**. Inject Z uses the imported eyes for still-image outputs rather than generating a replacement pair.

Use full-width side-by-side images, with equal-sized left and right halves and an even total width. Separate eye images must have the same pixel dimensions. The app does not automatically identify the eye order or correct a squeezed half-width side-by-side image; expand it to full-width first. Existing stereo inputs are not automatically aligned or cropped. Originals are kept intact.

To make a SHARP wigglegram or view sequence from an existing pair, select **SHARP** and enable the desired option below. Inject Z extracts the **left eye** and builds a new SHARP reconstruction from that eye alone. The right eye is still used for ordinary stereo exports, but does not help construct the wigglegram, whose endpoints may differ from the original pair.

## IW3 photo models and installation

When **IW3** is selected, Inject Z checks the model files in the IW3 environment that Inject Z itself uses. Models whose checkpoint and principal supporting repository are found appear in the normal text color; models that need installation, are unavailable to the installed IW3 version, are video-only, or whose status cannot be determined appear dimmed. Dimmed names remain selectable. The check does not load each large model or verify every optional dependency, so a normal-colored model can still report a missing or damaged supporting file when used.

Select a dimmed photo model to see whether it can be installed. Choose **Install** or **Cancel**. Inject Z downloads and checks the model in temporary storage on the CPU, then adds missing files without replacing existing files. Downloads may be several gigabytes and can take considerable time and disk space. The status line shows when installation is in progress; wait until it finishes before starting an Inject Z conversion. Models marked for video only cannot be used to make a photo depth map. An unsupported model requires a compatible IW3 installation rather than a download.

Some models have noncommercial or other license restrictions. For models that IW3 identifies as CC BY-NC, the confirmation describes those terms; installing them signifies agreement. Distill Any Base and Large have additional upstream notes about the license of their source weights. Some models may not install automatically with a particular IW3 version, network or operating system; in that case Inject Z reports the failure rather than replacing existing files. To refresh the list after manually changing files, select a different engine and then select IW3 again.

## IW3 video conversion

Select **IW3** as the engine and click **2D → 3D Video…** on the main screen. It opens an independent IW3 video window using Inject Z’s installed IW3 runtime, with its own video settings and named presets. When the **Best Depth** preset does not already exist, Inject Z creates it without replacing your saved presets. The **Best Depth** preset uses Ted’s shared TVT recipe: Distill_Any_S, strength 1.7, constant convergence 0.7, Inpaint Max Width left blank, mlbw_l2_inpaint and the other matching encoding and processing settings; depth resolution starts at 384 and can be changed in the IW3 window. Use that window’s **Preset** field and **Save**, **Load**, and **Delete** buttons to manage video presets independently of Inject Z photo presets. IW3’s window exposes its full settings and output formats, including Full SBS, Half SBS, and anaglyph.

Choose the video and output path in the video window, then start the conversion there. It is a separate process, so a movie in another IW3 window is not replaced. If resources are needed, suspend the other IW3 job and leave it open, then resume it after the short conversion. The first use may need compatible IW3 models; if the installed runtime does not support a required Best Depth setting, the app reports an error rather than silently substituting one. Video conversion and pause/resume alongside another job require testing on your Mac. Photo input and still-image presets remain separate.

## Multi-frame wigglegrams and PNG views

A wigglegram moves through a series of viewpoints. Inject Z can export a normal 2D animation, a parallel side-by-side stereo video, or both. These options use **SHARP**.

1. Select a photo or open an existing stereo pair, select **SHARP**, and choose a depth setting. Open **Wigglegram / Lenticular**.
2. Check **Create Multi-Frame Wigglegram** for an MP4. Choose **Middle frames** and playback speed; defaults are 60 middle frames and 12 fps. A 6 fps option is also available. Lower frame rates may appear less smooth. More middle frames provide more viewpoints; at the same playback speed, they also make each back-and-forth cycle longer. The MP4 contains five cycles.
3. Optionally check **Export all views as PNGs**. The PNGs can be exported on their own or together with the MP4. Click **Convert**. Results are saved beside the source image; the PNGs go in their own numbered folder.

**Side to Side:** After SHARP builds the scene, a pivot preview appears. Click the person or object you want to keep approximately steady and choose **Use Selected Point**, or choose **Use Automatic**. Selected-pivot animation retains the original frame dimensions rather than cropping for overlap. This can expose incomplete or blurry edges, especially with high depth settings. The pivot does not change still stereo exports.

**Zoom In / Out:** Choose this under **Motion** to move the virtual camera forward into the reconstructed scene and back. Select **Gentle**, **Medium**, **Strong**, **2× Strong**, or **3× Strong** under **Zoom strength**. The last two move the camera twice or three times as far as Strong and may expose substantially more artifacts. The movement is centered; the side-to-side pivot selection does not appear for zoom. More movement may expose holes, blurred or distorted areas, and the framing changes as the camera moves. The selected motion and strength are saved in presets.

**Circular / Oval:** The camera follows a continuous loop that combines sideways and forward movement. Zoom strength controls forward travel; sideways travel is at least as large, and can also increase with the main Depth setting. You can select a pivot to keep a chosen point approximately steady.

**Square: Forward / Right** follows a repeating path: forward, right, backward, then left. **Rise / Forward Loop** rises, moves forward, descends, and returns backward. The camera stays level. Both paths loop in one direction, use Zoom strength for travel, and offer a pivot selection. For the rise path, a selected pivot is stabilized horizontally only: it moves vertically as the level camera rises. The other path stabilizes both axes. Adjusting framing can reveal incomplete edges. Choose Use Automatic for no pivot reframing. Large movements can expose incomplete edges.

**Stereo video:** Check **Stereo video** to export a parallel side-by-side 3D MP4. Choose Low, Medium, Strong, Extra Strong, or 2× Strong 3D to set eye separation independently of camera motion. Stronger stereo can be uncomfortable and may reveal more reconstruction artifacts. Use a 3D viewer or compatible display; ordinary video players show the two images side by side. When stereo video is selected, it opens automatically after export, even if other formats are also selected. Rendering two eyes requires more processing time and may reveal reconstruction artifacts.

The number in **Middle frames** excludes the two end views. For example, 8 middle frames produce 10 PNGs; 60 middle frames produce 62. For side-to-side and zoom, PNGs contain the one-way sequence without repeated return frames. For circular motion, they contain one loop without a duplicate final frame. The files are lossless RGB PNGs, named in numeric order, with matching dimensions. If stereo-card framing, a border or rounded corners are selected, those finishing choices are included in the views.

Move the pointer over a control or its label for a brief explanation. Help is available for the stereo formats, engine-specific Depth setting, wigglegram settings, and lenticular settings.

### Experimental lenticular export

Open **Wigglegram / Lenticular** with SHARP selected. The separate **Lenticular Export (PNG)** box opens below the animation controls. Select **Side to Side** motion, enable Lenticular Export, and enter the finished width and height in inches, sheet viewing angle in degrees, viewing distance in inches, and the **pitch-tested LPI** (decimals accepted). Choose **600, 720, 1200, or 1440 PPI** and a view count. These are image pixels per inch, not the printer’s ink-dot DPI. Common starting points are 600 or 1200 for Canon and 720 or 1440 for Epson; follow the requirements of your printer and workflow. Angle and distance are saved as PNG metadata; they do not automatically determine the number of views. Choose that number with your printer's guidance. Phase accepts values from 0 up to but not including 1; **Reverse views** reverses their order.

The output is a lossless interlaced PNG for vertical lenses, saved beside the source. **Also export JPEG views** saves the chosen views in a separate folder for use in software such as Lentigram. The existing **Export all views as PNGs** option remains independent and saves the full one-way source sequence. Up to 120 middle frames (122 views including endpoints) can be rendered; the interlacer samples evenly across the sequence. The chosen view count cannot exceed the rendered total or the whole number of image pixels per lens (PPI divided by tested LPI). More views do not automatically produce better prints.

This is experimental: perform a pitch test on your actual lens and printer, check phase and view order with a small physical print, and print at 100% with no image resampling or fit-to-page scaling. The app does not generate a pitch test or guarantee alignment, stereo comfort, print color, or compatibility with any printer. If print and photo aspect ratios differ, the entire photo is retained with black padding, not stretched. Resolution metadata in PNG can be rounded slightly by the format. Output is limited to 300 megapixels; rendering and high-resolution interlacing can require substantial disk space, RAM and time. SHARP may produce occlusion artifacts or cropped edges. Frame and border settings are applied to the views before interlacing.

SHARP estimates a scene from a single image. It may invent or blur hidden areas and may produce artifacts, especially with larger depth settings. Window protection can crop the sides of SHARP results, sometimes substantially; compare a lower depth setting if needed.

## Borders and stereo-card framing

Check **Color Border** to add the selected color and thickness; both framing checkboxes start off. **Color Border** and **Corners** finish the exported eyes after conversion; they do not change the photo used to estimate depth. To use the arched card design, check **Stereocard Frame**, choose its background with the color well, and optionally enter a **Title**. This selected card design is used in place of the ordinary color-border and corner choices.

The card frame is added after SHARP renders its views. Its arch masks the upper corners of the finished picture. If an old card's existing corners confuse SHARP, first provide a rectangular image without those corners; Inject Z does not automatically reconstruct them before processing.

The card applies to selected still formats, separate-eye exports, wigglegrams and exported PNG views. For a stereo pair, the same frame and caption appear in both eyes at matching positions, at the card/window plane. In a wigglegram there is one centered caption under the moving view. A blank title gives a narrow bottom border; a caption reserves a deeper bottom area and can wrap onto two lines. Extremely long captions may need shortening. You can save these choices in a preset.

## Save and recall presets

1. Set the engine, depth, output formats and other options as desired.
2. Click **Save as a Preset…** on the main screen, enter a name and click **Save**. Reusing a name asks before replacing the saved settings.
3. Choose a saved name from the **Presets** menu to restore its settings. **Delete…** removes the chosen preset after confirmation.

Presets include the selected engine and its settings, formats, separate eyes, window option, SHARP edge softening, advanced IW3 choices, framing, wigglegram, PNG views and their settings. They do not include the selected photo. Saved presets remain available between launches; selecting one does not start a conversion.

## Open other apps from Inject Z

Use the **Apps** menu to open Ted's Video Tool, StereoMask for Mac, VM ReSizer, or Stereo Slideshow. These apps are separate downloads, not bundled inside Inject Z.

If a listed app isn't found, its dialog offers **What is …?** for an offline description, **Download from GitHub** for the project and its installation instructions, or **Navigate to it** to find an already-installed copy. When you locate it, Inject Z remembers the path for that existing menu item. If an old added shortcut points to exactly that same app, Inject Z removes the duplicate shortcut.

To link another installed application, use **Apps → Add an App…** and choose its application file. **Apps → Remove an Added App…** removes a custom shortcut, not the application itself. If an app is moved or renamed, locate it again or replace the custom shortcut.

## Understanding depth strength

More depth means greater separation between the two eye views. It can make the 3D effect stronger, but can also expose reconstruction errors, missing-background artifacts or uncomfortable disparities.

SHARP offers **2% (Weak)**, **3% (Average)** (the default), **5% (Strong)**, **7% (Very Strong)**, **9% (Extreme)** and **Custom** (any nonnegative percentage). The app estimates the near-to-far horizontal disparity as a percentage of the finished eye image's width and chooses the camera separation for each photo. This is an estimate from the reconstructed scene, not an exact measurement of every pixel: depth-estimation errors and very small or unusual features can change the measured result. A higher value can cause artifacts, uncomfortable viewing or substantial cropping. If window protection cannot reach a requested percentage without cropping away the entire image, Inject Z reports an error. Try allowing window violations or choosing a lower percentage. Existing SHARP presets keep their original camera separation and are marked **Legacy baseline** until you choose and save a percentage.

The chosen SHARP depth also sets the camera separation used for wigglegrams and lenticular views. Stereo-window protection can change the final eye width, and its crop is taken into account when estimating the target.

IW3 and Apple Reframe offer the same percentage choices for photo conversion. IW3 estimates the necessary separation from the mapped depth. Depending on the model, method, and window treatment, actual disparity can differ. Reframe measures matching detail in its generated pair and may render up to three times to approach the target; it uses the closest measured result and reports the estimate. Photos may limit the movement, and scenes without enough reliable matching detail cannot be measured. The percentage is an estimate, not a guarantee. Existing IW3 and Reframe presets retain their original settings as **Legacy strength** or **Legacy pan**. The separate IW3 video window keeps its own video settings.

## Stereo-window protection

Think of the stereo window as the frame around the picture. A distracting conflict can occur when an object appears in front of that frame while being cut off by its border.

Leave **Allow window violations** unchecked to use the app’s protection. SHARP estimates the nearest foreground and shifts the views to place it behind the window; the common overlap may crop the sides, sometimes substantially. Protection depends on estimated geometry, so it cannot guarantee a perfect result for every photograph.

Check **Allow window violations** only when you intentionally want to disable that protection and compare the result. IW3 also has a border-preservation option in its advanced panel; leave its default enabled for ordinary protected conversions.

## SHARP Edge Softening

This optional feature softens a narrow band around sufficiently large depth discontinuities. It does not apply a general blur to the whole photograph and does not simply blur every visible color edge.

1. Select **SHARP (Gaussian splats)**.
2. Click **Edge Softening** to expand its controls.
3. Check **Soften depth edges**.
4. Start with **Radius: 2 pixels** and **Strength: 35%**.
5. Collapse the section if desired, then convert. Compare with a conversion made with softening off.

**Radius** controls how wide the affected edge area is. **Strength** controls how much softening is blended into that area. Excessive values can produce halos or soften details unnecessarily.

Softening is off by default and resets to off when you relaunch the app. It adds processing work. It is not semantic protection for faces, text or hair: incorrect depth boundaries can affect details you wanted to keep. Image-quality testing of this new feature is ongoing.

## Advanced IW3 Settings

Click **Advanced IW3 Settings…** when IW3 is selected. The panel contains photo-related settings. Each **What is this?** button explains its setting and options.

For a first conversion, leave the advanced defaults alone. Change one setting at a time so you can tell which change helped. The displayed default is resolved from the installed IW3 version, with certain Inject Z overrides.

Depth resolution affects the depth-estimation work, not merely the saved photo's dimensions. Increasing it may improve some boundaries but can increase processing time; it does not guarantee better depth or preserve individual hair strands.

The advanced IW3 panel does not add general video conversion to Inject Z. SHARP can export the wigglegram animation described above.

## Additional controls

- **Save separate left/right images:** In Additional Export Options, save separate eye images for SHARP or an imported stereo pair.
- **Generate Depth Map:** Currently available through IW3. The GUI exports a layered PSD named with **Depth Map** beside the source when the PSD helper succeeds. It contains a 16-bit depth-map layer above the original photograph. The filename includes the IW3 depth model used, for example `Photo_InjectZ_IW3_Any_V2_L_Depth Map.psd`. The native depth data also stays in its internal run folder; the stereo 3D strength is not part of the depth-map filename. This button does not itself generate the normal stereo output. SHARP and Reframe do not provide this export through the current GUI.
- **Show Result in Finder:** Reveals the last recorded result in Finder if you closed its preview or want to locate it again.
- **Resume Reframe…:** A recovery control for an interrupted run. Select the same original photo, then choose the existing run folder requested by the dialog. Use it only when you know which run you are recovering; do not guess among working folders.

## Where results go

Completed display images are saved in the same folder as your source photograph. Their names identify Inject Z, the engine, the output format and depth, for example:

`FamilyPhoto_InjectZ_SHARP_Parallel_Depth0.040.png`

Repeated conversions add a number when necessary. A run with several formats opens one result automatically; the other outputs are beside it in Finder. Internal working files and logs may remain under the InjectZ installation folder.

## Common problems

| Problem | What to do |
|---|---|
| Missing runtime, model or helper | Revisit the setup documentation. START_HERE.command assists with a new installation but does not repair an existing one automatically. |
| A newly selected IW3 model fails | Run DOWNLOAD_IW3_MODELS.command and prepare that model/method using the same cache paths. |
| Photos reports the wrong library or library verification fails | Stop. Open the dedicated working library; do not bypass the guard or use your personal library. |
| Reframe permission prompt repeats | Confirm that the correct installed app has Accessibility permission and that Photos automation is approved. Save the exact error; rebuilding or changing signing identity can invalidate approval. |
| Depth seems too weak or too strong | Try another strength on the same photo. Compare using the same viewing method and image size. |
| A shifted edge looks too sharp | Compare optional SHARP edge softening at modest settings. |
| SHARP reuses an incorrect scene after you edit/replace a same-named photo | Report it. The current reconstruction cache uses the photo's basename; stale cache reuse is a known limitation. Do not delete model weights or the whole installation as a remedy. |
| Conversion fails | Read the app's status and exact error. Some engine failures save an InjectZ Error Log on the Desktop; Reframe errors may identify preserved working files. Keep those for diagnosis. |

If asking for help, include the engine, selected model, depth, output formats and exact error. For quality problems, supply the original and the generated result if you are comfortable sharing them.

## Current limitations

The guided installer is a preview, model licenses differ, and conversions are AI estimates rather than exact reconstructions. Individual photos may contain incorrect depth, halos or invented background areas. Multiple concurrent SHARP conversions are not supported safely by the current extension-lock handling. Use one conversion at a time, and keep your original photographs.

## App updates

Choose **Help → Check for Updates…** to check for and install updates; the same command is also in the **Inject Z** menu. **Automatically Update While Closed** appears in both menus and controls the same setting. Finish a conversion and save or close the depth editor before installing an update. Models, runtimes, settings, saved sessions and the icon are retained. For troubleshooting, see `~/InjectZ/Updates/update.log` and `automatic.log`.


For new installations, download the current main-branch ZIP linked in the repository README rather than the older 0.3.0 GitHub release. Setup checks for FFmpeg, which is needed for SHARP output; if missing, install it from a trusted source before continuing. The installer remains a source-based preview and a clean-Mac install has not yet been verified.
