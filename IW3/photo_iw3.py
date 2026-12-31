"""Inject Z-only IW3 entry point: estimate photo disparity and protect the window."""
import inspect, math, os, sys, textwrap

def border_convergence(depth, current, strength):
    import torch
    if depth.ndim != 4 or not torch.isfinite(depth).all():
        raise ValueError('Cannot protect stereo window: invalid mapped depth tensor')
    b, c, h, w = depth.shape
    sx=min(w,max(2,math.ceil(max(w,h)*abs(float(strength))*.02)+2))
    sy=min(h,max(2,math.ceil(h*.005)))
    edges=torch.cat((depth[:,:,:,:sx].flatten(1),depth[:,:,:,-sx:].flatten(1),
                     depth[:,:,:sy,:].flatten(1),depth[:,:,-sy:,:].flatten(1)),dim=1)
    safe=edges.max(dim=1).values.reshape(b,1,1,1)+0.002
    existing=torch.as_tensor(current,dtype=depth.dtype,device=depth.device)
    if existing.numel()==b: existing=existing.reshape(b,1,1,1)
    return torch.maximum(safe,existing)

def target_divergence(depth, im, args, target):
    import numpy as np
    if depth.ndim != 4 or depth.shape[0] != 1:
        raise ValueError('Target depth requires one photo at a time.')
    if args.method == 'NULL':
        raise ValueError('The selected IW3 method does not generate stereo depth.')
    arr=depth.detach().float().cpu().numpy().reshape(-1)
    arr=arr[np.isfinite(arr)]
    if arr.size < 2:
        raise ValueError('IW3 returned too little valid depth data.')
    if arr.size > 500000:
        arr=arr[::math.ceil(arr.size/500000)]
    near,far=np.percentile(arr,[0.5,99.5]); spread=float(far-near)
    if target == 0:
        return 0.0
    if spread <= 1e-9:
        raise ValueError('Depth map has too little range to calculate a parallax target.')
    height,width=im.shape[-2:]
    if width <= 0 or height <= 0:
        raise ValueError('Invalid photo dimensions.')
    # IW3's forward and grid methods use the longest side; neural backward
    # methods encode divergence relative to image width. These are estimates.
    base=max(width,height) if args.method in {'grid_sample','backward','forward','forward_fill','forward_inpaint'} else width
    result=float(target)*width/(base*spread)
    if not math.isfinite(result):
        raise ValueError('Requested disparity is too large to calculate.')
    print(f'Inject Z: target {target:g}% estimated with IW3 divergence {result:.6f}.',flush=True)
    return result

def install_guard(utils, protected=True, target=None):
    source=textwrap.dedent(inspect.getsource(utils.apply_divergence))
    anchor='    if args.method == "NULL":'
    if source.count(anchor)!=1 or 'depth = get_mapper(args.mapper)(depth)' not in source:
        raise RuntimeError('Installed IW3 stereo code differs; Inject Z photo settings cannot be applied safely')
    additions=''
    if target is not None:
        additions+='    args.divergence = _injectz_target_divergence(depth, im, args, _injectz_target)\n'
    if protected:
        additions+='    convergence = _injectz_border_convergence(depth, convergence, args.divergence)\n'
    source=source.replace(anchor,additions+anchor,1)
    namespace=dict(utils.apply_divergence.__globals__)
    namespace['_injectz_border_convergence']=border_convergence
    namespace['_injectz_target_divergence']=target_divergence
    namespace['_injectz_target']=target
    exec(compile(source,'<Inject Z photo conversion>','exec'),namespace)
    utils.apply_divergence=namespace['apply_divergence']

if __name__=='__main__':
    protected='--injectz-protect-window' in sys.argv
    if protected: sys.argv.remove('--injectz-protect-window')
    target=None
    if '--injectz-target-depth' in sys.argv:
        index=sys.argv.index('--injectz-target-depth')
        if index+1>=len(sys.argv): raise SystemExit('Missing target depth percentage.')
        target=float(sys.argv[index+1]); del sys.argv[index:index+2]
        if not math.isfinite(target) or target<0: raise SystemExit('Target depth must be a nonnegative finite percentage.')
    sys.path.insert(0, os.getcwd())
    import iw3.utils as utils
    if protected or target is not None:
        install_guard(utils,protected,target)
        if protected: print('Inject Z: four-edge depth-based window protection enabled.',flush=True)
    from iw3.cli import main
    main()
