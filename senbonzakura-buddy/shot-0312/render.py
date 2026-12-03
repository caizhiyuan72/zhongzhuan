"""Standalone 03:12 compositor. Requires Python 3, Pillow + WebP support, and FFmpeg."""
from pathlib import Path
from PIL import Image
import argparse, subprocess

W, H, FPS, N = 1280, 720, 30, 60
ROOT = Path(__file__).resolve().parent
S = 2
F = Image.Resampling.LANCZOS

def render(bg, fg, t):
    p = t*t*(3-2*t)
    w0, h0 = W*S, H*S
    zb = 1.015 + .007*p
    bg = bg.resize((round(w0*zb), round(h0*zb)), F)
    bx = (bg.width-w0)//2 + round(2*S*p)
    by = bg.height-h0
    out = bg.crop((bx,by,bx+w0,by+h0)).convert('RGBA')
    zf = .950 + .024*p
    fg = fg.resize((round(w0*zf), round(h0*zf)), F)
    x = round(-3*S*p)
    out.alpha_composite(fg, (x, h0-fg.height))
    return out.convert('RGB').resize((W,H), F)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=ROOT)
    ns = ap.parse_args()
    ns.out.mkdir(parents=True,exist_ok=True)
    bg = Image.open(ROOT/'assets/background.webp').convert('RGB')
    fg = Image.open(ROOT/'assets/foreground.webp').convert('RGBA')
    if bg.size != (W,H) or fg.size != (W,H) or fg.getchannel('A').getextrema() != (0,255):
        raise ValueError('Expected matching 1280x720 layers and meaningful foreground alpha.')
    with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y',
          '-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0',
          '-frames:v',str(N),'-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p',
          '-movflags','+faststart',str(ns.out/'preview.mp4')], stdin=subprocess.PIPE) as p:
        for i in range(N):
            im=render(bg,fg,i/(N-1))
            if i==0:
                im.save(ns.out/'poster.webp',quality=95,method=6)
            if i in (0,30,59):
                im.save(ns.out/f'frame_{i:02}.png')
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait()!=0:
            raise RuntimeError('FFmpeg export failed.')
if __name__=='__main__':
    main()
