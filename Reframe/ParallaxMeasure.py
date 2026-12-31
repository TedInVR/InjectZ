#!/usr/bin/env python3
"""Estimate a robust horizontal disparity span from an existing Reframe pair.

This is a confidence-filtered estimate, not a guarantee of the largest shift.
"""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps


def estimate_disparity(left, right, *, max_width=800):
    if left.size != right.size:
        raise ValueError('Stereo views must have equal dimensions.')
    width, height = left.size
    if width < 100 or height < 80:
        raise ValueError('Images are too small to estimate disparity.')
    ratio = min(1., max_width / width)
    size = (round(width * ratio), round(height * ratio))
    a = np.asarray(left.convert('L').resize(size, Image.Resampling.LANCZOS), dtype=np.float32)
    b = np.asarray(right.convert('L').resize(size, Image.Resampling.LANCZOS), dtype=np.float32)
    h, w = a.shape
    radius = 6
    search = min(w // 3, max(20, round(w * .2)))
    sample_x = np.linspace(radius + search, w - radius - search - 1, 12).astype(int)
    sample_y = np.linspace(radius + 2, h - radius - 3, 10).astype(int)
    if min(sample_x) < radius or max(sample_x) >= w-radius:
        raise ValueError('Image is too narrow for disparity estimation.')
    shifts=[]
    for y in sample_y:
        for x in sample_x:
            patch=a[y-radius:y+radius+1,x-radius:x+radius+1].copy()
            patch-=patch.mean(); norm=float(np.linalg.norm(patch))
            if norm < 100: continue
            line=b[y-radius:y+radius+1,x-search-radius:x+search+radius+1]
            windows=np.lib.stride_tricks.sliding_window_view(line,patch.shape)[0]
            centered=windows-windows.mean(axis=(1,2),keepdims=True)
            norms=np.sqrt((centered*centered).sum(axis=(1,2))) * norm
            scores=np.divide(np.einsum('ijk,jk->i',centered,patch),norms,
                             out=np.full(len(norms),-1.,dtype=np.float32),where=norms>1e-6)
            best=int(np.argmax(scores)); peak=float(scores[best])
            excluded=scores.copy(); excluded[max(0,best-2):best+3]=-1
            if peak >= .82 and peak-float(excluded.max()) >= .035:
                shifts.append(best-search)
    if len(shifts)<12:
        raise ValueError('Not enough reliable matching image detail to estimate parallax.')
    lo,hi=np.percentile(shifts,[5,95]); span=float(hi-lo)
    return {'percent':100*span/w,'matches':len(shifts),'width':width,
            'span_pixels':span/ratio,'left_quantile':float(lo/ratio),'right_quantile':float(hi/ratio)}


def main():
    p=argparse.ArgumentParser();p.add_argument('left',type=Path);p.add_argument('right',type=Path)
    p.add_argument('--pan',type=float,default=0);p.add_argument('--allow-window-violations',action='store_true')
    a=p.parse_args()
    with Image.open(a.left) as l,Image.open(a.right) as r:
        left=ImageOps.exif_transpose(l);right=ImageOps.exif_transpose(r)
        if left.size != right.size:
            if abs(left.width/left.height-right.width/right.height)/(left.width/left.height)>.08:
                raise ValueError('Stereo view aspect ratios differ too much.')
            size=(min(left.width,right.width),min(left.height,right.height))
            left=ImageOps.fit(left.convert('RGB'),size,method=Image.Resampling.LANCZOS)
            right=ImageOps.fit(right.convert('RGB'),size,method=Image.Resampling.LANCZOS)
        result = estimate_disparity(left,right)
        if not a.allow_window_violations:
            from WindowGuard import convergence_pixels
            crop=convergence_pixels(left,right,a.pan)
            remaining=left.width-crop
            if remaining <= 0: raise ValueError('Window protection removed the whole image.')
            result['crop_pixels']=crop
            result['percent']=100*result['span_pixels']/remaining
        print(json.dumps(result))
if __name__ == '__main__':main()
