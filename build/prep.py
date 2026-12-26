"""One-off: cut the pictures out of the portfolio's own material into small sprites."""
import sys, subprocess, tempfile, glob, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
import imageio_ffmpeg
PUB, OUT = sys.argv[1], sys.argv[2]
FF = imageio_ffmpeg.get_ffmpeg_exe()
def frames(src, vf):
    d = tempfile.mkdtemp(); subprocess.run([FF,'-v','error','-i',src,'-vf',vf,f'{d}/%03d.png'],check=True)
    return [Image.open(f).convert('RGB') for f in sorted(glob.glob(d+'/*.png'))]
def cut(im):
    a = np.asarray(im).astype(np.float32); m = a.min(2)
    lab, _ = nd.label(m > 236)
    edge = set(np.unique(np.r_[lab[0], lab[:,0], lab[:,-1]])) - {0}
    bg = np.isin(lab, list(edge))
    # gaps between the hands and the trousers are background too; the shirt (in the middle) is not
    for i, sl in enumerate(nd.find_objects(lab), 1):
        if sl[0].start > 480 and (sl[1].stop < 160 or sl[1].start > 260): bg |= lab == i
    band = nd.binary_dilation(bg, iterations=3) & ~bg
    al = np.where(bg, 0, 1.).astype(np.float32)
    core = nd.grey_erosion(a.mean(2), size=(7,7))
    al[band] = np.clip((251 - a.mean(2)[band]) / np.maximum(20, 251 - core[band]), 0, 1)
    # loose hair: anything grey and bright near the edge, over dark hair, is mostly background showing through
    sat, lum = a.max(2)-m, a.mean(2); yy = np.arange(a.shape[0])[:,None]
    near = nd.binary_dilation(bg, iterations=16) & ~bg & (yy < 172) & (sat < 26) & (lum > 62)
    al[near] = np.minimum(al[near], np.clip((250-lum[near])/(250-52), 0, 1)**1.25); band = band | near
    k = np.maximum(al, .15)[...,None]
    c = np.clip((a - (1-al[...,None])*252) / k, 0, 255)
    c = np.where(band[...,None], c, a)
    return Image.fromarray(np.dstack([c, al*255]).astype(np.uint8), 'RGBA')
look = frames(PUB+'/videos/look.mp4','null')
pick = list(range(43,78,2)) + [85] + list(range(93,127,2))
print(len(pick), pick.index(85))
X0,X1,Y0,Y1,YB = 150,570,70,300,740
W,H = X1-X0, Y1-Y0
full = [cut(look[k-1].crop((X0,Y0,X1,YB))) for k in pick]
hw = 280; hx = 220-X0
SEAM, FADE = 180, 204  # the body never moves: only head and neck are animated, blended into the collar
H = FADE
ramp = np.clip((FADE-np.arange(H))/(FADE-SEAM),0,1)[:,None]
def head(f):
    a = np.asarray(f.crop((hx,0,hx+hw,H))).copy(); a[...,3] = a[...,3]*ramp; return Image.fromarray(a,'RGBA')
s = Image.new('RGBA',(hw*6,H*6))
for i,f in enumerate(full): s.paste(head(f),(i%6*hw,i//6*H))
s.save(OUT+'/head.webp',quality=80,method=6)
full[pick.index(85)].crop((0,SEAM,W,YB-Y0)).save(OUT+'/body.webp',quality=82,method=6)
alg = frames(PUB+'/videos/algoreto-hero.mp4','fps=1,scale=-2:440')
for n,i in enumerate([3,7,11,1]):
    f=alg[i]; x=(f.width-600)//2; f.crop((x,0,x+600,440)).save(f'{OUT}/film-{n}.webp',quality=72,method=6)
def ink(im, w, crop=None):
    im=im.convert('RGBA'); im = im.crop(crop) if crop else im
    im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS); return im
for i in range(1,5): ink(Image.open(f'{PUB}/images/work/andres-mata-arquitectura/footer/casa-{i}.webp'),840).save(f'{OUT}/casa-{i}.webp',quality=60,method=6)
d = Image.open(PUB+'/images/work/diego-prados/cover.webp').convert('L')
g = np.asarray(d).astype(np.float32); b = np.asarray(d.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(14))).astype(np.float32)
al = np.clip((b-g-7)/(b*.82),0,1)
yy,xx = np.mgrid[0:g.shape[0],0:g.shape[1]].astype(np.float32)
rng = np.random.default_rng(4)
for i in range(3):
    dx,dy = (nd.gaussian_filter(rng.standard_normal(g.shape),16) for _ in 'ab')
    dx,dy = dx/dx.std()*1.1, dy/dy.std()*1.1
    w = nd.map_coordinates(al,[yy+dy,xx+dx],order=1)
    o = np.zeros((*g.shape,4),np.uint8); o[...,:3]=26; o[...,3]=w*255
    Image.fromarray(o,'RGBA').crop((190,0,470,780)).save(f'{OUT}/diego-{i}.webp',quality=60,method=6)
p = Image.open(PUB+'/images/work/aksum/port.webp').convert('RGB'); w=round(752*600/440)
p.crop((1344-w,0,1344,752)).resize((600,440),Image.LANCZOS).save(OUT+'/port.webp',quality=78,method=6)
