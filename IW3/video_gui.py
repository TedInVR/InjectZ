"""Launch an isolated IW3 video window with separate persistent video presets.

IW3 remains responsible for its full settings, conversion and validation.
The active external IW3 process and its own preferences are not modified.
"""
import os
import sys
from pathlib import Path

# Values mirror Ted's TVT recipe and the captured IW3 interface.
FRAME_CHOICES = {
    'cbo_divergence': '1.7', 'cbo_convergence_mode': 'constant', 'cbo_convergence': '0.7',
    'cbo_synthetic_view': 'both', 'cbo_method': 'mlbw_l2_inpaint',
    'cbo_inpaint_model': 'light_inpaint_v1', 'cbo_mask_inner_dilation': '3',
    'cbo_mask_outer_dilation': '1', 'cbo_inpaint_max_width': '',
    'cbo_stereo_width': '1440', 'cbo_depth_model': 'Distill_Any_S', 'cbo_resolution': '384',
    'cbo_foreground_scale': '0', 'cbo_edge_dilation': '1', 'cbo_edge_dilation_y': '1',
    'cbo_ema_decay': '0.15', 'cbo_ema_buffer': '30', 'cbo_stereo_format': 'Full SBS',
    'cbo_device': 'MPS', 'cbo_batch_size': '4', 'cbo_max_workers': '0',
}
VIDEO_CHOICES = {
    'cbo_video_format': 'mp4', 'cbo_video_codec': 'libx264', 'cbo_fps': '30',
    'cbo_pix_fmt': 'yuv420p', 'cbo_colorspace': 'auto', 'cbo_crf': '18',
    'cbo_profile_level': 'auto', 'cbo_preset': 'veryfast', 'cbo_tune': '',
}
CHECKS = {'chk_ema_normalize': True, 'chk_scene_detect': True, 'chk_scene_detect_cache': True,
          'chk_preserve_screen_border': False, 'chk_limit_resolution': False,
          'chk_tta': False, 'chk_low_vram': False, 'chk_fp16': True, 'chk_cuda_stream': False}


def assign_string(obj, name, value):
    control = getattr(obj, name)
    # Editable controls accept arbitrary numeric values; read-only choices must exist.
    if hasattr(control, 'FindString') and control.FindString(value) != -1:
        control.SetStringSelection(value)
    else:
        control.SetValue(value)
    if str(control.GetValue()) != value:
        raise RuntimeError('Installed IW3 cannot set %s to %s.' % (name, value))


def set_best_depth(frame):
    for name, value in FRAME_CHOICES.items():
        assign_string(frame, name, value)
    frame.sld_ipd_offset.SetValue(1)
    for name, value in CHECKS.items():
        getattr(frame, name).SetValue(value)
    # Refresh visibility and codec-dependent controls before filling encoding fields.
    frame.update_controls()
    for name, value in VIDEO_CHOICES.items():
        assign_string(frame.grp_video, name, value)
    frame.update_controls()
    for name, value in FRAME_CHOICES.items():
        if str(getattr(frame, name).GetValue()) != value:
            raise RuntimeError('IW3 changed the requested Best Depth setting %s.' % name)
    for name, value in CHECKS.items():
        if bool(getattr(frame, name).GetValue()) != value:
            raise RuntimeError('IW3 changed the requested Best Depth setting %s.' % name)
    if frame.sld_ipd_offset.GetValue() != 1:
        raise RuntimeError('IW3 changed the requested Best Depth eye separation.')
    for name, value in VIDEO_CHOICES.items():
        if str(getattr(frame.grp_video, name).GetValue()) != value:
            raise RuntimeError('IW3 changed the requested encoding setting %s.' % name)


def ensure_best_depth_preset(frame, preset_dir):
    # Preserve existing user presets, including a user-created Best Depth.
    if not (preset_dir / 'Best Depth.cfg').exists():
        set_best_depth(frame)
        frame.save_preset('Best Depth')
        frame.cbo_app_preset.SetValue('Best Depth')


def main():
    import iw3.gui as gui
    video_dir = Path.home() / 'InjectZ' / 'Development' / 'IW3' / 'VideoSettings'
    video_dir.mkdir(parents=True, exist_ok=True)
    (video_dir / 'presets').mkdir(exist_ok=True)
    # Point only this process at private GUI settings and a private lock.
    gui.CONFIG_DIR = str(video_dir)
    gui.CONFIG_PATH = str(video_dir / 'iw3-gui.cfg')
    gui.LANG_CONFIG_PATH = str(video_dir / 'iw3-gui-lang.cfg')
    gui.PRESET_DIR = str(video_dir / 'presets')
    original_init = gui.MainFrame.__init__

    def init_with_video_defaults(frame, *args, **kwargs):
        original_init(frame, *args, **kwargs)
        frame.SetTitle('Inject Z — IW3 Video Conversion')
        ensure_best_depth_preset(frame, video_dir / 'presets')

    gui.MainFrame.__init__ = init_with_video_defaults
    gui.main()


if __name__ == '__main__':
    main()
