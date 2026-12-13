#!/usr/bin/env python3
"""Generate requested stereo photographs from one full-size Parallel SBS render.
Dubois matrices and sRGB transfer follow Eric Dubois (2009),
https://www.site.uottawa.ca/~edubois/anaglyph/LeastSquaresHowToPhotoshop.pdf
"""
import argparse
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageColor

FORMATS = ('Parallel', 'Crossview', 'Anaglyph_FullColor', 'Anaglyph_HalfColor', 'Anaglyph_Dubois', 'Left_Right_Left', 'Parallel_Over_Crossview', 'LeftEye', 'RightEye')
DUBOIS_LEFT = np.array([[.437,.449,.164],[-.062,-.062,-.024],[-.048,-.050,-.017]], dtype=np.float32)
DUBOIS_RIGHT = np.array([[-.011,-.032,-.007],[.377,.761,.009],[-.026,-.093,1.234]], dtype=np.float32)

def srgb_to_linear(x):
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)

def linear_to_srgb(x):
    return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - .055)

def left_right_left_with_guides(left, right):
    """Frame each finished view and add fusion dots and eye labels."""
    if left.size != right.size:
        raise ValueError('Left and right views must have equal dimensions')
    width, height = left.size
    scale = min(width, height)
    border = max(1, round(scale * .02))
    guide_height = max(8, round(scale * .05))
    chip_width = width + 2 * border
    chip_height = height + 2 * border + 2 * guide_height
    out = Image.new('RGB', (chip_width * 3, chip_height), 'white')
    draw = ImageDraw.Draw(out)
    font_size = max(6, round(guide_height * .65))
    font = None
    for path in ('/System/Library/Fonts/Helvetica.ttc', '/System/Library/Fonts/Supplemental/Arial.ttf', 'DejaVuSans.ttf'):
        try:
            font = ImageFont.truetype(path, font_size)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()
    # Centering by ink bounds keeps the relative letter positions stable even
    # when font bearings differ. R is central; L's straddle it when fused.
    letter_boxes = [draw.textbbox((0, 0), ch, font=font) for ch in ('L', 'R')]
    left_width, right_width = (box[2] - box[0] for box in letter_boxes)
    # Make the visible ink bounds distinct after corresponding views are fused,
    # with a small space similar to ordinary adjacent letters.
    gap = max(2, round(font_size * .12))
    letter_shift = math.ceil((left_width + right_width) / 2 + gap + 1)
    dot_radius = 2 * max(1, round(guide_height * .075))
    for i, (eye, letter, offset) in enumerate(((left, 'L', -letter_shift),
                                               (right, 'R', 0),
                                               (left, 'L', letter_shift))):
        x0 = i * chip_width
        draw.rectangle((x0, guide_height, x0 + chip_width - 1,
                        guide_height + height + 2 * border - 1), fill='black')
        out.paste(eye, (x0 + border, guide_height + border))
        center = x0 + chip_width // 2
        dot_y = guide_height // 2
        draw.ellipse((center-dot_radius, dot_y-dot_radius,
                      center+dot_radius, dot_y+dot_radius), fill='black')
        bounds = draw.textbbox((0, 0), letter, font=font)
        text_x = center + offset - (bounds[0] + bounds[2]) / 2
        text_y = guide_height + height + 2 * border + (guide_height - (bounds[3] - bounds[1])) / 2 - bounds[1]
        draw.text((round(text_x), round(text_y)), letter, font=font, fill='black')
    return out


def output_image(left, right, fmt):
    if fmt == 'LeftEye': return left.copy()
    if fmt == 'RightEye': return right.copy()
    if fmt == 'Left_Right_Left':
        return left_right_left_with_guides(left, right)
    if fmt == 'Parallel_Over_Crossview':
        out = Image.new('RGB', (left.width * 2, left.height * 2))
        for x, y, eye in ((0, 0, left), (left.width, 0, right),
                          (0, left.height, right), (left.width, left.height, left)):
            out.paste(eye, (x, y))
        return out
    if fmt in ('Parallel', 'Crossview'):
        first, second = (left, right) if fmt == 'Parallel' else (right, left)
        out = Image.new('RGB', (left.width * 2, left.height))
        out.paste(first, (0, 0)); out.paste(second, (left.width, 0))
        return out
    l = np.asarray(left, dtype=np.float32) / 255
    r = np.asarray(right, dtype=np.float32) / 255
    if fmt == 'Anaglyph_FullColor':
        a = np.stack((l[:,:,0], r[:,:,1], r[:,:,2]), axis=2)
    elif fmt == 'Anaglyph_HalfColor':
        red = .299*l[:,:,0] + .587*l[:,:,1] + .114*l[:,:,2]
        a = np.stack((red, r[:,:,1], r[:,:,2]), axis=2)
    else:
        ll, rr = srgb_to_linear(l), srgb_to_linear(r)
        a = linear_to_srgb(np.clip(ll @ DUBOIS_LEFT.T + rr @ DUBOIS_RIGHT.T, 0, 1))
    return Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + .5), 'RGB')

def finish_eye(image, border_percent, corner_percent):
    """Apply identical black framing per eye after stereo generation."""
    w, h = image.size
    scale = min(w, h)
    radius = round(scale * corner_percent / 100)
    if radius:
        factor = 4
        mask = Image.new('L', (w * factor, h * factor), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, w * factor - 1, h * factor - 1),
            radius=radius * factor, fill=255)
        mask = mask.resize((w, h), Image.Resampling.LANCZOS)
        image = Image.composite(image, Image.new('RGB', (w, h), 'black'), mask)
    padding = round(scale * border_percent / 100)
    return ImageOps.expand(image, border=padding, fill='black') if padding else image

def fit_card_caption(draw, title, max_width, max_height, initial_size):
    """Wrap to at most two centered lines, scaling down to fit both bounds."""
    def wrap(text, font):
        lines, line = [], ''
        for word in text.split():
            # Split even a single unusually long word to protect both margins.
            pieces, part = [], ''
            for char in word:
                trial = part + char
                if part and draw.textbbox((0, 0), trial, font=font)[2] > max_width:
                    pieces.append(part); part = char
                else:
                    part = trial
            if part: pieces.append(part)
            for j, piece in enumerate(pieces):
                candidate = (line + ' ' if line and j == 0 else line) + piece
                if line and (j > 0 or draw.textbbox((0, 0), candidate, font=font)[2] > max_width):
                    lines.append(line); line = piece
                else:
                    line = candidate
        if line: lines.append(line)
        return lines

    paths = ('/System/Library/Fonts/Supplemental/Arial.ttf',
             '/System/Library/Fonts/Helvetica.ttc', 'DejaVuSans.ttf')
    for size in range(max(6, initial_size), 5, -1):
        font = None
        for path in paths:
            try: font = ImageFont.truetype(path, size); break
            except OSError: continue
        if font is None: font = ImageFont.load_default()
        lines = wrap(title, font)
        text = '\n'.join(lines)
        spacing = max(1, round(size * .12))
        bounds = draw.multiline_textbbox((0, 0), text, font=font, spacing=spacing, align='center')
        if len(lines) <= 2 and bounds[2] - bounds[0] <= max_width and bounds[3] - bounds[1] <= max_height:
            return text, font, spacing, bounds
    raise ValueError('The stereo-card title is too long to fit. Please shorten it.')

def finish_stereo_card(image, color, title=''):
    """Frame a finished camera view; never alter the source sent to SHARP."""
    rgb = ImageColor.getrgb(color)
    if len(rgb) != 3:
        raise ValueError('Card background must be an opaque color.')
    image = image.convert('RGB')
    w, h = image.size
    unit = min(w, h)
    border = max(2, round(unit * .025))
    title = ' '.join(title.split())
    bottom = max(border, round(unit * .15)) if title else border
    # Even dimensions avoid an encoder adding a black stripe to colored cards.
    canvas_w, canvas_h = w + 2 * border, h + border + bottom
    canvas_w += canvas_w % 2; canvas_h += canvas_h % 2
    canvas = Image.new('RGB', (canvas_w, canvas_h), rgb)
    # Large, symmetric top arches and independently small bottom corners.
    mask = Image.new('L', (w, h), 0)
    draw = ImageDraw.Draw(mask)
    top = max(1, min(round(w * .36), h // 2))
    foot = max(1, round(unit * .025))
    draw.rectangle((0, top, w-1, h-foot-1), fill=255)
    draw.rounded_rectangle((0, max(top, h-2*foot-1), w-1, h-1), radius=foot, fill=255)
    draw.rectangle((top, 0, w-top-1, top), fill=255)
    draw.pieslice((0, 0, 2*top, 2*top), 180, 270, fill=255)
    draw.pieslice((w-1-2*top, 0, w-1, 2*top), 270, 360, fill=255)
    canvas.paste(image, (border, border), mask)
    if title:
        painter = ImageDraw.Draw(canvas)
        text, font, spacing, bounds = fit_card_caption(
            painter, title, max(1, round(w * .80)), max(1, round(bottom * .75)),
            max(8, round(bottom * .38)))
        tw, th = bounds[2]-bounds[0], bounds[3]-bounds[1]
        brightness = .299*rgb[0] + .587*rgb[1] + .114*rgb[2]
        ink = (0,0,0) if brightness >= 140 else (255,255,255)
        painter.multiline_text(((canvas_w-tw)//2-bounds[0], border+h+(bottom-th)//2-bounds[1]),
                               text, font=font, fill=ink, spacing=spacing, align='center')
    return canvas

def main():
    p = argparse.ArgumentParser()
    p.add_argument('parallel_sbs', type=Path)
    p.add_argument('--output-prefix', type=Path, required=True)
    p.add_argument('--depth-token', required=True)
    p.add_argument('--formats', nargs='+', choices=FORMATS, required=True)
    p.add_argument('--retain-source', action='store_true')
    p.add_argument('--border-percent', type=float, default=0, choices=(0, 1, 2, 5, 10))
    p.add_argument('--corner-percent', type=float, default=0, choices=(0, 2, 5, 10, 20))
    p.add_argument('--card-color')
    p.add_argument('--card-title', default='')
    p.add_argument('--input-format', choices=('parallel', 'crossview', 'eyes'), default='parallel')
    p.add_argument('--right-eye', type=Path)
    a = p.parse_args()
    with Image.open(a.parallel_sbs) as image:
        image = ImageOps.exif_transpose(image).convert('RGB')
        if a.input_format == 'eyes':
            if not a.right_eye: p.error('Separate eye input requires --right-eye.')
            left = image.copy()
            with Image.open(a.right_eye) as second:
                right = ImageOps.exif_transpose(second).convert('RGB')
            if left.size != right.size: p.error('The separate left and right images must have identical dimensions.')
        else:
            if image.width % 2: p.error('Full SBS width must be even.')
            w = image.width // 2
            first = image.crop((0, 0, w, image.height))
            second = image.crop((w, 0, image.width, image.height))
            left, right = (first, second) if a.input_format == 'parallel' else (second, first)
    original_left, original_right = left, right
    if a.card_color:
        left = finish_stereo_card(left, a.card_color, a.card_title)
        right = finish_stereo_card(right, a.card_color, a.card_title)
    else:
        left = finish_eye(left, a.border_percent, a.corner_percent)
        right = finish_eye(right, a.border_percent, a.corner_percent)
    for fmt in dict.fromkeys(a.formats):
        name = a.output_prefix.with_name(a.output_prefix.name + '_' + fmt + '_Depth' + a.depth_token)
        dest = Path(str(name) + '.png'); i = 2
        while dest.exists() or dest == a.parallel_sbs:
            dest = Path(str(name) + f'_{i}.png'); i += 1
        if a.card_color and fmt.startswith('Anaglyph_'):
            # Frame after mixing the eye images so anaglyph color transforms
            # do not change the selected card color or neutral caption.
            result = finish_stereo_card(output_image(original_left, original_right, fmt), a.card_color, a.card_title)
        else:
            result = output_image(left, right, fmt)
        result.save(dest)
        print('SUCCESS', dest, flush=True)
    if not a.retain_source:
        # Source is a dedicated temporary render; never delete arbitrary input files.
        pass

if __name__ == '__main__': main()
