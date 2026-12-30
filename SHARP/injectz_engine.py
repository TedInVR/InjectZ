#!/usr/bin/env python3
import argparse, os, shutil, subprocess
from pathlib import Path

HOME=Path.home()
INJECTZ_DIR=HOME/"InjectZ"
RUNTIME_PYTHON=INJECTZ_DIR/"Runtime"/"python"/"bin"/"python3"
RENDER_SCRIPT=INJECTZ_DIR/"injectz_sharp_render.py"
SHARP_CHECKPOINT=INJECTZ_DIR/"Models"/"SHARP"/"sharp_2572gikvuh.pt"
CACHE_DIR=INJECTZ_DIR/"cache"/"sharp"
TORCH_EXTENSIONS_DIR=INJECTZ_DIR/"Runtime"/"torch_extensions"
PRESETS={"low":0.010,"medium":0.020,"strong":0.040,"very-strong":0.060,"extra-strong":0.080,"maximum":0.100,"extreme":0.120}

def die(s): raise SystemExit("InjectZ error: "+s)

def run(cmd,env=None):
    print("\n> "+" ".join(map(str,cmd)))
    r=subprocess.run(list(map(str,cmd)),env=env)
    if r.returncode: die(f"command failed ({r.returncode})")

def main():
    p=argparse.ArgumentParser(description="InjectZ Engine v0.2.5 — portable SHARP stereo converter")
    p.add_argument("photo",type=Path)
    p.add_argument("--format",choices=["parallel","crossview"],default="parallel")
    p.add_argument("--depth",choices=list(PRESETS),default="medium")
    p.add_argument("--baseline",type=float)
    p.add_argument("--auto-depth",type=float,default=None,metavar="SHARE",
                   help="Choose the baseline per photo so its depth spans this share of the eye width (e.g. 0.015).")
    p.add_argument("--keep-eyes",action="store_true")
    p.add_argument("--allow-window-violations",action="store_true")
    p.add_argument("--eye-width",type=int,default=None,
                   help="Optional per-eye width override. Default preserves source dimensions.")
    p.add_argument("--output-dir",type=Path,default=None)
    p.add_argument("--rebuild",action="store_true")
    p.add_argument("--soften-depth-edges",action="store_true")
    p.add_argument("--edge-soften-radius",type=float,default=2.0)
    p.add_argument("--edge-soften-strength",type=float,default=0.35)
    p.add_argument("--wiggle-frames",type=int,default=0)
    p.add_argument("--wiggle-fps",type=int,default=24)
    p.add_argument("--wiggle-motion",choices=["side","zoom","circle","square","rise"],default="side")
    p.add_argument("--wiggle-zoom-strength",type=float,default=0.05)
    p.add_argument("--wiggle-border",type=float,default=0)
    p.add_argument("--wiggle-border-color",default="#000000")
    p.add_argument("--wiggle-corners",type=float,default=0)
    p.add_argument("--wiggle-card-color")
    p.add_argument("--wiggle-card-title",default="")
    p.add_argument("--export-wiggle-views",action="store_true")
    p.add_argument("--no-wiggle-video",action="store_true")
    p.add_argument("--wiggle-stereo",action="store_true")
    p.add_argument("--wiggle-stereo-separation",type=float,default=0.04)
    p.add_argument("--wiggle-pivot-request",type=Path)
    p.add_argument("--lenticular",action="store_true")
    p.add_argument("--lenticular-width",type=float)
    p.add_argument("--lenticular-height",type=float)
    p.add_argument("--lenticular-ppi",type=int)
    p.add_argument("--lenticular-lpi",type=float)
    p.add_argument("--lenticular-angle",type=float)
    p.add_argument("--lenticular-distance",type=float)
    p.add_argument("--lenticular-count",type=int)
    p.add_argument("--lenticular-phase",type=float,default=0)
    p.add_argument("--lenticular-reverse",action="store_true")
    p.add_argument("--lenticular-jpegs",action="store_true")
    a=p.parse_args()

    photo=a.photo.expanduser().resolve()
    if not photo.is_file(): die(f"photo not found: {photo}")
    if not RUNTIME_PYTHON.is_file(): die(f"portable Python runtime not found: {RUNTIME_PYTHON}")
    if not RENDER_SCRIPT.is_file(): die(f"renderer helper not found: {RENDER_SCRIPT}")
    if not SHARP_CHECKPOINT.is_file(): die(f"SHARP checkpoint not found: {SHARP_CHECKPOINT}")

    baseline=a.baseline if a.baseline is not None else PRESETS[a.depth]
    if baseline<=0: die("baseline must be greater than zero")
    out=a.output_dir.expanduser().resolve() if a.output_dir is not None else photo.parent
    out.mkdir(parents=True,exist_ok=True)
    CACHE_DIR.mkdir(parents=True,exist_ok=True)
    TORCH_EXTENSIONS_DIR.mkdir(parents=True,exist_ok=True)
    ply=CACHE_DIR/f"{photo.stem}.ply"

    print("\nInjectZ Engine v0.2.5")
    print(f"Photo: {photo.name}\nEngine: SHARP 3DGS\nBaseline: {'auto, ' + format(a.auto_depth, '.2%') + ' of the eye width' if a.auto_depth is not None else format(baseline, '.4f')}\nFormat: {a.format}\nOutput: {out}")

    env=os.environ.copy()
    env["TORCH_EXTENSIONS_DIR"]=str(TORCH_EXTENSIONS_DIR)

    if a.rebuild or not ply.exists():
        work=CACHE_DIR/f".work_{photo.stem}"
        shutil.rmtree(work,ignore_errors=True); work.mkdir()
        code="from sharp.cli import main_cli; main_cli()"
        run([RUNTIME_PYTHON,"-c",code,"--","predict","-i",photo,"-o",work,
             "-c",SHARP_CHECKPOINT,"--device","mps","--no-render"],env)
        made=work/f"{photo.stem}.ply"
        if not made.exists():
            c=list(work.glob("*.ply"))
            if len(c)!=1: die("could not locate SHARP PLY")
            made=c[0]
        if ply.exists(): ply.unlink()
        shutil.move(str(made),str(ply)); shutil.rmtree(work,ignore_errors=True)
    else:
        print(f"Reusing cached reconstruction: {ply.name}")

    lock=TORCH_EXTENSIONS_DIR/"metal_gauss_metal"/"lock"
    if lock.exists():
        try: lock.unlink()
        except OSError: pass

    cmd=[RUNTIME_PYTHON,RENDER_SCRIPT,"--photo",photo,"--ply",ply,
         "--baseline",str(baseline),"--format",a.format,
         "--output-dir",out]
    if a.eye_width is not None:
        cmd.extend(["--eye-width",str(a.eye_width)])
    if a.auto_depth is not None: cmd += ["--auto-depth",str(a.auto_depth)]
    if a.keep_eyes: cmd.append("--keep-eyes")
    if a.wiggle_frames:
        cmd += ["--wiggle-frames", str(a.wiggle_frames), "--wiggle-fps", str(a.wiggle_fps),
                "--wiggle-motion", a.wiggle_motion, "--wiggle-zoom-strength", str(a.wiggle_zoom_strength),
                "--wiggle-border", str(a.wiggle_border), "--wiggle-corners", str(a.wiggle_corners),
                "--wiggle-border-color", a.wiggle_border_color]
        if a.wiggle_card_color:
            cmd += ["--wiggle-card-color", a.wiggle_card_color, "--wiggle-card-title", a.wiggle_card_title]
        if a.export_wiggle_views: cmd.append("--export-wiggle-views")
        if a.no_wiggle_video: cmd.append("--no-wiggle-video")
        if a.wiggle_stereo: cmd += ["--wiggle-stereo", "--wiggle-stereo-separation", str(a.wiggle_stereo_separation)]
        if a.wiggle_pivot_request: cmd += ["--wiggle-pivot-request", str(a.wiggle_pivot_request)]
    if a.allow_window_violations: cmd.append("--allow-window-violations")
    if a.soften_depth_edges:
        cmd += ["--soften-depth-edges", "--edge-soften-radius", str(a.edge_soften_radius),
                "--edge-soften-strength", str(a.edge_soften_strength)]
    run(cmd,env)
    if a.auto_depth is not None:
        # The renderer chose the baseline for this photo; its outputs carry it.
        prefix=f"{photo.stem}_InjectZ_SHARP_Views_Baseline"
        made=sorted(out.glob(prefix+"*"),key=lambda f:f.stat().st_mtime)
        if made: baseline=float(made[-1].name[len(prefix):])
    if a.lenticular:
        viewdir=out/f"{photo.stem}_InjectZ_SHARP_Views_Baseline{baseline:.3f}"
        image=out/f"{photo.stem}_InjectZ_SHARP_Lenticular_Baseline{baseline:.3f}.png"
        helper=INJECTZ_DIR/"lenticular_export.py"
        args=[RUNTIME_PYTHON,helper,"--views",viewdir,"--output",image,
              "--width-in",a.lenticular_width,"--height-in",a.lenticular_height,
              "--ppi",a.lenticular_ppi,"--lpi",a.lenticular_lpi,
              "--angle",a.lenticular_angle,"--distance-in",a.lenticular_distance,
              "--count",a.lenticular_count,"--phase",a.lenticular_phase]
        if a.lenticular_reverse: args.append("--reverse")
        if a.lenticular_jpegs: args += ["--jpeg-dir",out/f"{photo.stem}_InjectZ_SHARP_LenticularJPEG_Baseline{baseline:.3f}"]
        run(args,env)
    print("\nInjectZ conversion complete.")

if __name__=="__main__":
    main()
