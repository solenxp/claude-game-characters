# ember knight: 16:9 montage from the Blender renders.  python make.py  -> ../final_x.mp4
# MUS=<file in music/> M0=<start s>  ONLY=0,95,300 (preview frames into ../frames)
import os, sys, glob, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FF = os.environ.get('FFMPEG', 'ffmpeg')

W, H, FPS = 1280, 720, 30
RAW = os.path.join(ROOT, 'render', 'raw')
FIN = os.path.join(ROOT, 'render', os.environ.get('FIN', 'final'))
MUS = os.path.join(HERE, 'music', os.environ.get('MUS', 'dark_cinematic_527552.mp3'))
M0 = float(os.environ.get('M0', '148'))
OUT = os.path.join(ROOT, os.environ.get('OUTNAME', 'final_x.mp4'))

F_B = os.environ.get('FONT_BOLD', 'C:/Windows/Fonts/arialbd.ttf')
F_R = os.environ.get('FONT', 'C:/Windows/Fonts/arial.ttf')
f_tag = ImageFont.truetype(F_B, 22)
f_ref_h = ImageFont.truetype(F_B, 14)
f_ref = ImageFont.truetype(F_R, 15)


def seq(prefix, d=FIN):
    fs = sorted(glob.glob(os.path.join(d, prefix + '_*.png')))
    if not fs:
        raise SystemExit('no frames ' + prefix)
    return fs


RAWF = seq('rawturn', RAW)
TURN = seq('turn')
SWING = [f for f in seq('swing') if os.path.basename(f).startswith('swing_')]
SWING2 = seq('swing2')
HERO = seq('hero')

# segments: (frames, kind, source, tag)
SEG = [
    (90, 'split', None, None),
    (70, 'full', TURN[95:165], '60,000 triangles · 56 bones'),
    (70, 'full', TURN[165:235], '36 of the 56 bones are just for the cloak'),
    (len(SWING), 'full', SWING, 'claude rigged it, keyed it, baked the cloak physics'),
    (len(SWING2), 'full', SWING2, "36 cloak bones · gravity · wind · legs it can't pass through"),
    (len(HERO), 'full', HERO, None),
]
TOTAL = sum(s[0] for s in SEG)


def tag(dr, xy, txt, font=f_tag, anchor_right=False):
    x, y = xy
    tw = dr.textlength(txt, font=font)
    if anchor_right:
        x -= tw + 28
    dr.rounded_rectangle((x, y, x + tw + 28, y + 40), 10, fill=(0, 0, 0, 165))
    dr.text((x + 14, y + 8), txt, font=font, fill=(255, 255, 255, 255))


def load(p):
    im = Image.open(p).convert('RGBA')
    return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)


def frame(f):
    k = f
    for n, kind, src, tg in SEG:
        if k < n:
            break
        k -= n
    if kind == 'split':
        canvas = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        a = load(RAWF[min(k, len(RAWF) - 1)]).crop((320, 0, 960, H))
        b = load(TURN[min(k, len(TURN) - 1)]).crop((320, 0, 960, H))
        canvas.alpha_composite(a, (0, 0))
        canvas.alpha_composite(b, (640, 0))
        dr = ImageDraw.Draw(canvas)
        dr.rectangle((638, 0, 641, H), fill=(255, 255, 255, 255))
        tag(dr, (20, H - 64), 'tripo raw: 1,970,892 triangles, 0 bones')
        tag(dr, (W - 20, H - 64), 'after claude: 60,000 + 56 bones', anchor_right=True)
    elif kind == 'zoom':
        im = load(src[min(k, len(src) - 1)])
        z = 1.25
        cw_, ch_ = int(W / z), int(H / z)
        x0, y0 = (W - cw_) // 2 + 40, int(H * 0.06)
        canvas = im.crop((x0, y0, x0 + cw_, y0 + ch_)).resize((W, H), Image.LANCZOS)
        dr = ImageDraw.Draw(canvas)
        if tg:
            tag(dr, (20, H - 64), tg)
    else:
        canvas = load(src[min(k, len(src) - 1)])
        dr = ImageDraw.Draw(canvas)
        if tg:
            tag(dr, (20, H - 64), tg)
    return canvas.convert('RGB')


def main():
    only = os.environ.get('ONLY')
    if only:
        os.makedirs(os.path.join(ROOT, 'frames'), exist_ok=True)
        for f in map(int, only.split(',')):
            frame(f).save(os.path.join(ROOT, 'frames', f'preview_{f:04d}.png'))
        return
    dur = TOTAL / FPS
    cmd = [FF, '-y', '-hide_banner', '-v', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-ss', str(M0), '-t', str(dur), '-i', MUS,
           '-filter_complex', f'[1:a]afade=t=in:d=0.15,afade=t=out:st={dur - 1.5}:d=1.5,loudnorm=I=-16:TP=-1.5:LRA=11[a]',
           '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', str(FPS),
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart',
           '-map_metadata', '-1', OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(TOTAL):
        p.stdin.write(frame(f).tobytes())
    p.stdin.close()
    p.wait()
    print('OK', OUT, TOTAL, round(dur, 2), p.returncode)


if __name__ == '__main__':
    main()
