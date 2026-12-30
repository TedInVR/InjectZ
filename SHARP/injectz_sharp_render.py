#!/usr/bin/env python3
"""
InjectZ SHARP/metal-gauss renderer helper v0.2.5
Known-good automatic stereo-window algorithm integrated with normal InjectZ output.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from scipy import ndimage

from metal_gauss.io import load_ply
from metal_gauss.render_path import (
    frame_cloud, intrinsics, world_to_camera, render_frames, write_png, fov_from_photo
)

def projected_depths(means, opacities, K, width, height):
    xyz = np.asarray(means, dtype=np.float64).reshape(-1, 3)
    op = np.asarray(opacities, dtype=np.float64).reshape(-1)
    if len(xyz) != len(op):
        raise ValueError('SHARP point and opacity counts do not match.')
    if not np.isfinite(K).all() or width < 16 or height < 16:
        raise ValueError('Invalid camera or image dimensions.')
    if len(op) and (np.nanmin(op) < 0 or np.nanmax(op) > 1):
        op = 1 / (1 + np.exp(-np.clip(op, -80, 80)))
    valid = np.isfinite(xyz).all(axis=1) & np.isfinite(op) & (op >= .10) & (xyz[:,2] > 0)
    xyz = xyz[valid]
    if not len(xyz): raise ValueError('No usable SHARP geometry.')
    z = xyz[:,2]
    u = K[0,0] * xyz[:,0] / z + K[0,2]
    v = K[1,1] * xyz[:,1] / z + K[1,2]
    valid = (u >= 0) & (u < width) & (v >= 0) & (v < height)
    u, v, z = u[valid], v[valid], z[valid]
    scale = max(1, round(width / 500))
    gw = (width + scale - 1) // scale
    gh = (height + scale - 1) // scale
    grid = np.full((gh, gw), np.inf, np.float64)
    ix = np.clip((u / scale).astype(int), 0, gw-1)
    iy = np.clip((v / scale).astype(int), 0, gh-1)
    np.minimum.at(grid, (iy, ix), z)
    depth = grid[np.isfinite(grid)]
    if len(depth) < 50:
        raise ValueError('Too little visible geometry for a reliable estimate.')
    return depth


def solve_baseline(width, fx, near, far, crop_near, target_percent,
                   protect=True, margin_px=2.):
    values = [width, fx, near, far, crop_near, target_percent, margin_px]
    if not all(math.isfinite(v) for v in values) or width < 16 or fx <= 0 or near <= 0 or far < near or crop_near <= 0 or target_percent < 0:
        raise ValueError('Invalid depth data or percentage.')
    def measure(base):
        crop = math.ceil((fx * base / crop_near + margin_px) / 2) if protect else 0
        remaining = width - 2 * crop
        if remaining <= 0: return math.inf, crop, remaining
        return 100 * fx * base * delta / remaining, crop, remaining
    delta = 1 / near - 1 / far
    if target_percent == 0:
        crop = math.ceil(margin_px / 2) if protect else 0
        return dict(baseline=0., estimated_percent=0., final_eye_width=width-2*crop,
                    crop_per_eye=crop, width_removed=2*crop,
                    near=near, far=far, crop_near=crop_near)
    if delta <= 1e-9:
        raise ValueError('Estimated depth range is too flat to calculate this percentage.')
    if not protect:
        baseline = target_percent / 100. * width / fx / delta
        if not math.isfinite(baseline):
            raise ValueError('The requested percentage is too large to calculate.')
        actual, crop, remaining = measure(baseline)
    else:
        # Window protection needs at least one remaining pixel. This is a
        # geometric limit, not a cap on the percentage a user can request.
        max_shift = (width - 1) // 2
        high = (2 * max_shift - margin_px) * crop_near / fx
        high = math.nextafter(high, 0.0)
        if high <= 0 or measure(high)[0] < target_percent:
            raise ValueError('Window protection cannot reach this percentage without cropping the entire image. Try allowing window violations or choosing a smaller percentage.')
        low = 0.
        for _ in range(100):
            mid = (low + high) / 2
            if measure(mid)[0] < target_percent: low = mid
            else: high = mid
        baseline = min((low, high), key=lambda v: abs(measure(v)[0] - target_percent))
        actual, crop, remaining = measure(baseline)
    return dict(baseline=baseline, estimated_percent=actual, final_eye_width=remaining,
                crop_per_eye=crop, width_removed=2 * crop,
                near=near, far=far, crop_near=crop_near)


def robust_foreground_depth(sp, K, W, H):
    xyz = sp.means.detach().cpu().numpy()
    op = sp.opacities.detach().cpu().numpy().reshape(-1)
    if np.nanmin(op) < 0 or np.nanmax(op) > 1:
        op = 1.0 / (1.0 + np.exp(-op))

    fx, fy = float(K[0,0]), float(K[1,1])
    cx, cy = float(K[0,2]), float(K[1,2])
    x, y, z = xyz[:,0], xyz[:,1], xyz[:,2]

    valid = np.isfinite(x) & np.isfinite(y) & np.isfinite(z) & (z > 0) & (op >= 0.10)
    x, y, z = x[valid], y[valid], z[valid]

    u = fx * x / z + cx
    v = fy * y / z + cy
    onscreen = (u >= 0) & (u < W) & (v >= 0) & (v < H)
    u, v, z = u[onscreen], v[onscreen], z[onscreen]

    scale = max(1, int(round(W / 500)))
    gw = (W + scale - 1) // scale
    gh = (H + scale - 1) // scale
    ix = np.clip((u / scale).astype(np.int32), 0, gw-1)
    iy = np.clip((v / scale).astype(np.int32), 0, gh-1)

    depth = np.full((gh, gw), np.inf, dtype=np.float32)
    np.minimum.at(depth, (iy, ix), z.astype(np.float32))
    finite = np.isfinite(depth)
    vals = depth[finite]
    if vals.size == 0:
        raise RuntimeError("No projected SHARP geometry found in the image.")

    candidate_percentiles = [0.1, 0.25, 0.5, 1, 2, 3, 5, 7.5, 10]
    chosen = None

    for pct in candidate_percentiles:
        threshold = np.percentile(vals, pct)
        near = finite & (depth <= threshold)
        linked = ndimage.binary_dilation(near, iterations=1)
        labels, n = ndimage.label(linked, structure=np.ones((3,3), dtype=np.uint8))

        best = None
        for lab in range(1, n+1):
            yy, xx = np.where(labels == lab)
            if len(xx) == 0:
                continue
            span_x = xx.max() - xx.min() + 1
            span_y = yy.max() - yy.min() + 1
            touches_edge = (xx.min() <= 1 or yy.min() <= 1 or
                            xx.max() >= gw-2 or yy.max() >= gh-2)

            long_structure = (span_x >= 0.08*gw or span_y >= 0.08*gh)
            enough_support = len(xx) >= max(12, int(0.00015*gw*gh))
            edge_structure = touches_edge and (
                span_x >= 0.03*gw or span_y >= 0.03*gh
            ) and len(xx) >= 6

            if (long_structure and enough_support) or edge_structure:
                original_cells = (labels == lab) & near
                zz = depth[original_cells]
                zz = zz[np.isfinite(zz)]
                if zz.size:
                    component_z = float(np.percentile(zz, 1.0))
                    score = (component_z, -max(span_x/gw, span_y/gh), -len(xx))
                    if best is None or score < best[0]:
                        best = (score, component_z, pct, span_x, span_y, len(xx))

        if best is not None:
            chosen = best
            break

    if chosen is None:
        zc = float(np.percentile(vals, 0.5))
        info = ("fallback", 0.5, 0, 0, 0)
    else:
        _, zc, pct, sx, sy, count = chosen
        info = ("coherent", pct, sx, sy, count)

    return zc, info

def shifted_K(K, delta_x):
    out = K.clone()
    out[0,2] += float(delta_x)
    return out

p = argparse.ArgumentParser()
p.add_argument("--photo", required=True, type=Path)
p.add_argument("--ply", required=True, type=Path)
p.add_argument("--baseline", required=True, type=float)
p.add_argument("--auto-depth", type=float, help="Estimated near-to-far disparity as a percent of final eye width")
p.add_argument("--format", choices=("parallel", "crossview"), default="parallel")
p.add_argument("--eye-width", type=int, default=None,
               help="Optional per-eye width override. Default preserves source dimensions.")
p.add_argument("--output-dir", required=True, type=Path)
p.add_argument("--keep-eyes", action="store_true")
p.add_argument("--allow-window-violations", action="store_true")
p.add_argument("--margin-px", type=float, default=2.0)
p.add_argument("--soften-depth-edges", action="store_true")
p.add_argument("--edge-soften-radius", type=float, default=2.0)
p.add_argument("--edge-soften-strength", type=float, default=0.35)
p.add_argument("--wiggle-frames", type=int, default=0, help="Number of intermediate views between the two eyes")
p.add_argument("--wiggle-fps", type=int, default=24)
p.add_argument("--wiggle-motion", choices=("side", "zoom", "circle", "square", "rise"), default="side")
p.add_argument("--wiggle-zoom-strength", type=float, default=0.05)
p.add_argument("--wiggle-border", type=float, default=0)
p.add_argument("--wiggle-border-color", default="#000000")
p.add_argument("--wiggle-corners", type=float, default=0)
p.add_argument("--wiggle-card-color")
p.add_argument("--wiggle-card-title", default="")
p.add_argument("--export-wiggle-views", action="store_true")
p.add_argument("--no-wiggle-video", action="store_true")
p.add_argument("--wiggle-stereo", action="store_true")
p.add_argument("--wiggle-stereo-separation", type=float, default=0.04)
p.add_argument("--wiggle-pivot-request", type=Path)
a = p.parse_args()
if not 0.5 <= a.edge_soften_radius <= 6 or not 0 <= a.edge_soften_strength <= 1:
    p.error("Edge radius must be 0.5–6 pixels and strength must be 0–1.")
if not 0 <= a.wiggle_frames <= 120 or not 1 <= a.wiggle_fps <= 60:
    p.error("Intermediate frames must be 0–120 and playback speed 1–60 fps.")
if not math.isfinite(a.wiggle_zoom_strength) or not 0 < a.wiggle_zoom_strength <= .6:
    p.error("Zoom strength must be greater than zero and no more than 0.6.")

if not math.isfinite(a.wiggle_stereo_separation) or not 0 < a.wiggle_stereo_separation <= 0.2:
    p.error("Stereo animation separation must be greater than zero and no more than 0.2.")

PHOTO = a.photo.expanduser().resolve()
PLY = a.ply.expanduser().resolve()
OUTDIR = a.output_dir.expanduser().resolve()
OUTDIR.mkdir(parents=True, exist_ok=True)

if not PHOTO.exists():
    raise SystemExit(f"Photo not found: {PHOTO}")
if not PLY.exists():
    raise SystemExit(f"SHARP PLY not found: {PLY}")

BASELINE = a.baseline

# Apple's SHARP loader applies EXIF rotations 3, 6 and 8 before prediction.
# Rotations 6/8 exchange the axes. Use the same upright dimensions when
# rendering, and use a horizontal FOV for those dimensions below.
with Image.open(PHOTO) as im:
    raw_w, raw_h = im.size
    orientation = im.getexif().get(274, 1)
    src_w, src_h = (raw_h, raw_w) if orientation in (6, 8) else (raw_w, raw_h)

if a.eye_width is None:
    W, H = src_w, src_h
else:
    W = a.eye_width
    H = round(W * src_h / src_w)

device = torch.device("mps")
sp = load_ply(PLY, device=device)
means_cpu = sp.means.detach().cpu()

# SHARP may place sky beyond Metal's default far=100. The distant geometry
# already exists in the PLY; do not discard it or change the reconstruction.
positive_z = means_cpu[:, 2]
positive_z = positive_z[torch.isfinite(positive_z) & (positive_z > 0)]
if positive_z.numel() == 0:
    raise RuntimeError("SHARP model has no finite positive depths.")
injectz_far_clip = max(100.0, float(positive_z.max()) * 1.1 + 1.0)
if not np.isfinite(injectz_far_clip) or injectz_far_clip > 1e25:
    raise RuntimeError("SHARP model has extreme depth values; refusing unsafe distance limit.")

def render_frames_with_scene_distance(sp, views, K, W, H, background, backend):
    from metal_gauss.api import render as render_splats
    for vm in views:
        rgb, _, _ = render_splats(
            sp.means, sp.quats, sp.scales, sp.opacities, sp.sh,
            K, vm, W, H, sh_degree=sp.sh_degree, backend=backend,
            background=background, far=injectz_far_clip,
        )
        yield rgb.detach().clamp(0.0, 1.0)
print(f"SHARP scene-aware far clipping distance: {injectz_far_clip:.4f}", flush=True)


# metal-gauss computes horizontal FOV from stored pixel dimensions. For an
# EXIF-rotated image retain the same focal length in pixels but derive the FOV
# using the upright width, matching the dimensions SHARP predicted from.
requested_fov = None
if orientation in (6, 8):
    raw_fov, focal_35mm = fov_from_photo(str(PHOTO))
    focal_px = raw_w / (2.0 * math.tan(math.radians(raw_fov) / 2.0))
    requested_fov = math.degrees(2.0 * math.atan(src_w / (2.0 * focal_px)))
    print(f"EXIF orientation {orientation}: {raw_w}x{raw_h} -> {src_w}x{src_h}; "
          f"focal length {focal_35mm:g}mm, upright horizontal FOV {requested_fov:.2f}°", flush=True)

frame_mode, fov, eye, target = frame_cloud(
    means_cpu,
    frame="input",
    up="-y",
    convention="opencv",
    fov=requested_fov,
    like_photo=str(PHOTO),
    depth=None,
    opacities=sp.opacities.detach().cpu(),
)

K = intrinsics(W, H, fov)

if a.auto_depth is not None:
    try:
        depths = projected_depths(sp.means.detach().cpu().numpy(),
                                  sp.opacities.detach().cpu().numpy(),
                                  K.detach().cpu().numpy(), W, H)
        near, far = map(float, np.percentile(depths, [0.5, 99.5]))
        crop_near = robust_foreground_depth(sp, K, W, H)[0] if not a.allow_window_violations else near
        estimate = solve_baseline(W, float(K[0,0]), near, far, crop_near,
                                  a.auto_depth, protect=not a.allow_window_violations,
                                  margin_px=a.margin_px)
    except ValueError as error:
        raise SystemExit(f"Cannot estimate requested SHARP depth: {error}")
    BASELINE = estimate["baseline"]
    estimate["target_percent"] = a.auto_depth
    estimate["baseline_token"] = f"{BASELINE:.3f}"
    (OUTDIR / "auto-depth-result.json").write_text(json.dumps(estimate), encoding="utf-8")
    print(f"Estimated disparity: {estimate['estimated_percent']:.2f}% (requested {a.auto_depth:g}%); baseline {BASELINE:.6f}", flush=True)

if a.allow_window_violations:
    K_left = K
    K_right = K
    zc = None
    info = None
    foreground_disparity = None
    per_eye_shift = 0.0
else:
    zc, info = robust_foreground_depth(sp, K, W, H)
    fx = float(K[0,0])
    foreground_disparity = fx * BASELINE / zc
    per_eye_shift = (foreground_disparity + a.margin_px) / 2.0
    # Render within the input camera's field of view. Moving the principal
    # point exposes extrapolated splats beyond that field and can produce
    # large blurred or white strips at the image edges.
    K_left = K
    K_right = K

R = torch.eye(3)
left_center = torch.tensor([-BASELINE / 2.0, 0.0, 0.0], dtype=torch.float32)
right_center = torch.tensor([BASELINE / 2.0, 0.0, 0.0], dtype=torch.float32)
left_view = world_to_camera(R, left_center)
right_view = world_to_camera(R, right_center)

left = list(render_frames_with_scene_distance(
    sp, [left_view], K_left, W, H,
    background=(1.0,1.0,1.0), backend="metal"
))[0]
right = list(render_frames_with_scene_distance(
    sp, [right_view], K_right, W, H,
    background=(1.0,1.0,1.0), backend="metal"
))[0]

token = f"{BASELINE:.3f}"
left_path = OUTDIR / f"{PHOTO.stem}_Left_InjectZ_SHARP_Baseline{token}.png"
right_path = OUTDIR / f"{PHOTO.stem}_Right_InjectZ_SHARP_Baseline{token}.png"

write_png(left, left_path, W, H)
write_png(right, right_path, W, H)

left_img = Image.open(left_path).convert("RGB")
right_img = Image.open(right_path).convert("RGB")
if a.soften_depth_edges and a.edge_soften_strength > 0:
    from EdgeSoftener import projected_mask, soften
    print("Softening SHARP depth boundaries independently in each eye…", flush=True)
    left_mask = projected_mask(sp, left_view, K_left, W, H, BASELINE, injectz_far_clip, a.edge_soften_radius)
    right_mask = projected_mask(sp, right_view, K_right, W, H, BASELINE, injectz_far_clip, a.edge_soften_radius)
    left_soft = soften(left_img, left_mask, a.edge_soften_radius, a.edge_soften_strength)
    right_soft = soften(right_img, right_mask, a.edge_soften_radius, a.edge_soften_strength)
    left_img.close(); right_img.close()
    left_img, right_img = left_soft, right_soft
    left_img.save(left_path); right_img.save(right_path)
    print(f"Edge radius {a.edge_soften_radius:.2f}px; strength {a.edge_soften_strength:.0%}; "
          f"affected masks L {np.mean(left_mask > 0):.2%}, R {np.mean(right_mask > 0):.2%}", flush=True)

original_w = W
crop_shift = 0
if not a.allow_window_violations:
    # A whole-pixel shift avoids resampling. Rounding up retains at least the
    # requested stereo-window margin. The two crops are the common overlap
    # of the shifted views, so neither eye contains extrapolated edge pixels.
    crop_shift = math.ceil(per_eye_shift)
    if crop_shift < 0 or 2 * crop_shift >= W:
        raise RuntimeError("Stereo-window protection would crop the entire image. "
                           "Reduce the stereo baseline or allow window violations.")
    if crop_shift:
        old_left, old_right = left_img, right_img
        left_img = old_left.crop((2 * crop_shift, 0, W, H))
        right_img = old_right.crop((0, 0, W - 2 * crop_shift, H))
        old_left.close(); old_right.close()
        W -= 2 * crop_shift
        left_img.save(left_path); right_img.save(right_path)
        print(f"Stereo-window overlap crop: {crop_shift}px from each side; "
              f"remaining eye width {W}px", flush=True)

if a.wiggle_frames:
    # Render camera positions from one reconstruction. Stereo uses synchronized,
    # parallel cameras at each position, rather than pairing unrelated frames.
    sys.path.insert(0, str(Path.home() / 'InjectZ/Development/Reframe'))
    from SharedStereoFormats import finish_eye, finish_stereo_card
    from wiggle_motion import camera_center, stereo_centers
    if not a.no_wiggle_video or a.wiggle_stereo:
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            ffmpeg = shutil.which('ffmpeg')
        if not ffmpeg:
            raise RuntimeError('MP4 export needs FFmpeg; install it or repair the InjectZ runtime.')
    video_path = OUTDIR / f'{PHOTO.stem}_InjectZ_SHARP_Wiggle_Baseline{BASELINE:.3f}.mp4'
    stereo_path = OUTDIR / f'{PHOTO.stem}_InjectZ_SHARP_StereoWiggle_Baseline{BASELINE:.3f}.mp4'
    pivot = None
    if a.wiggle_motion in ('side', 'circle', 'square', 'rise') and a.wiggle_pivot_request:
        request = a.wiggle_pivot_request
        response = request.with_suffix('.response')
        request.write_text(json.dumps({'photo': str(PHOTO)}))
        print('Waiting for wiggle pivot selection...', flush=True)
        deadline = time.monotonic() + 1800
        while not response.exists():
            if time.monotonic() > deadline:
                raise RuntimeError('Timed out waiting for pivot selection.')
            time.sleep(.15)
        choice = json.loads(response.read_text())
        if choice.get('mode') == 'cancel':
            raise SystemExit('Wigglegram cancelled by user.')
        if choice.get('mode') == 'point':
            from wiggle_pivot import estimate_pivot_depth
            x, y = float(choice['x']), float(choice['y'])
            depth = estimate_pivot_depth(sp.means.detach().cpu().numpy(),
                sp.opacities.detach().cpu().numpy(), K.detach().cpu().numpy(),
                original_w, H, x, y)
            pivot = (x * (original_w - 1), y * (H - 1), depth)
            print(f'Wiggle pivot depth: {depth:.4f}; preserving frame dimensions', flush=True)
        elif choice.get('mode') != 'automatic':
            raise RuntimeError('Invalid pivot selection.')
    with tempfile.TemporaryDirectory(prefix='injectz-wiggle-', dir=OUTDIR) as tmp:
        folder = Path(tmp)
        total = a.wiggle_frames + 2
        near_depth = float(torch.quantile(positive_z.float(), .05)) if a.wiggle_motion != 'side' else 0.0
        zoom_distance = near_depth * a.wiggle_zoom_strength
        # The same image-plane correction is applied to both eyes, so stereo
        # disparity is preserved while the chosen point remains stationary.
        def render_view(center, eye_offset, index, kind):
            center_eye = (center[0] + eye_offset, center[1], center[2])
            view = world_to_camera(R, torch.tensor(center_eye, dtype=torch.float32))
            matrix = K.clone()
            if pivot is not None:
                px, py, depth = pivot
                if center[2] >= depth * .95:
                    raise RuntimeError('Camera moved too close to the pivot. Reduce zoom strength or select a farther pivot.')
                fx, fy = float(K[0,0]), float(K[1,1])
                x3 = (px - float(K[0,2])) * depth / fx
                y3 = (py - float(K[1,2])) * depth / fy
                matrix[0,2] += fx * (x3 / depth - (x3 - center[0]) / (depth - center[2]))
                if a.wiggle_motion != 'rise':
                    matrix[1,2] += fy * (y3 / depth - (y3 - center[1]) / (depth - center[2]))
            rgb = next(render_frames_with_scene_distance(sp, [view], matrix, original_w, H,
                background=(1.,1.,1.), backend='metal'))
            temp = folder / f'render_{kind}.png'
            write_png(rgb, temp, original_w, H)
            with Image.open(temp) as im:
                frame = im.convert('RGB')
            if a.soften_depth_edges and a.edge_soften_strength > 0:
                mask = projected_mask(sp, view, matrix, original_w, H, BASELINE, injectz_far_clip, a.edge_soften_radius)
                softened = soften(frame, mask, a.edge_soften_radius, a.edge_soften_strength)
                frame.close(); frame = softened
            finished = (finish_stereo_card(frame, a.wiggle_card_color, a.wiggle_card_title)
                        if a.wiggle_card_color else finish_eye(frame, a.wiggle_border, a.wiggle_corners, a.wiggle_border_color))
            if finished is not frame: frame.close()
            return finished
        for i in range(total):
            # Closed loop has no repeated final frame; side and zoom use a
            # one-way sequence and reverse it when producing the video.
            phase = i / total if a.wiggle_motion in ('circle', 'square', 'rise') else i / (total - 1)
            # Circular travel uses the larger of the requested lateral span and
            # forward travel, so a strong zoom does not flatten the circle.
            horizontal_span = max(BASELINE, zoom_distance) if a.wiggle_motion in ('circle', 'square', 'rise') else BASELINE
            center = camera_center(a.wiggle_motion, phase, horizontal_span, zoom_distance)
            if not a.no_wiggle_video or a.export_wiggle_views:
                frame = render_view(center, 0., i, 'mono')
                frame.save(folder / f'view_{i:04d}.png'); frame.close()
            if a.wiggle_stereo:
                eyes = []
                for name, position in zip(('left', 'right'), stereo_centers(center, a.wiggle_stereo_separation)):
                    eyes.append(render_view(center, position[0] - center[0], i, name))
                stereo = Image.new('RGB', (eyes[0].width * 2, eyes[0].height))
                stereo.paste(eyes[0], (0, 0)); stereo.paste(eyes[1], (eyes[0].width, 0))
                stereo.save(folder / f'stereo_{i:04d}.png')
                stereo.close()
                for eye_image in eyes: eye_image.close()
            print(f'Wiggle view {i + 1}/{total}', flush=True)
        if a.export_wiggle_views:
            views_path = OUTDIR / f'{PHOTO.stem}_InjectZ_SHARP_Views_Baseline{BASELINE:.3f}'
            views_path.mkdir(exist_ok=False)
            for i in range(total):
                shutil.copyfile(folder / f'view_{i:04d}.png', views_path / f'view_{i+1:04d}.png')
            print(f'Saved {total} views: {views_path}', flush=True)
        order = list(range(total)) if a.wiggle_motion in ('circle', 'square', 'rise') else list(range(total)) + list(range(total - 2, 0, -1))
        def encode(prefix, output):
            for i, source_index in enumerate(order):
                os.link(folder / f'{prefix}_{source_index:04d}.png', folder / f'{prefix}_frame_{i:04d}.png')
            command = [str(ffmpeg), '-y', '-loglevel', 'error', '-stream_loop', '4',
                '-framerate', str(a.wiggle_fps), '-i', str(folder / f'{prefix}_frame_%04d.png'),
                '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output)]
            subprocess.run(command, check=True)
        if not a.no_wiggle_video: encode('view', video_path)
        if a.wiggle_stereo: encode('stereo', stereo_path)
    if not a.no_wiggle_video: print(f'Wiggle animation: {video_path}', flush=True)
    if a.wiggle_stereo: print(f'Stereo wiggle animation: {stereo_path}', flush=True)

label = "Parallel" if a.format == "parallel" else "Crossview"
sbs_path = OUTDIR / f"{PHOTO.stem}_{label}_InjectZ_SHARP_Baseline{token}.png"

sbs = Image.new("RGB", (W * 2, H))
if a.format == "parallel":
    sbs.paste(left_img, (0,0))
    sbs.paste(right_img, (W,0))
else:
    sbs.paste(right_img, (0,0))
    sbs.paste(left_img, (W,0))
sbs.save(sbs_path)

left_img.close()
right_img.close()

if not a.keep_eyes:
    left_path.unlink(missing_ok=True)
    right_path.unlink(missing_ok=True)

print()
print("InjectZ SHARP stereo render complete")
print(f"Photo: {PHOTO.name}")
print(f"PLY: {PLY.name}")
print(f"Source: {src_w} x {src_h}")
print(f"Each eye: {W} x {H}")
print(f"{label} SBS: {W*2} x {H}")
print(f"Subject depth: {float(target[2]):.4f}")
print(f"Stereo baseline: {BASELINE:.4f}")
if a.allow_window_violations:
    print("Automatic stereo-window protection: OFF (window violations allowed)")
else:
    mode, pct, sx, sy, count = info
    print("Automatic stereo-window protection: ON")
    print(f"Detected foreground Z: {zc:.6f}")
    print(f"Detection: {mode} (near-set percentile {pct}%)")
    if mode == "coherent":
        print(f"Detected component: span {sx} x {sy} coarse cells; support {count}")
    print(f"Foreground raw disparity: {foreground_disparity:.2f}px")
    print(f"Per-eye convergence shift: {per_eye_shift:.2f}px")
    print(f"Safety margin behind window: {a.margin_px:.2f}px")
print(f"Output: {sbs_path}")
