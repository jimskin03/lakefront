from PIL import Image, ImageOps, ImageDraw
from pathlib import Path

root = Path(__file__).resolve().parents[1]
frames = sorted((root / 'references').glob('frame_*.jpg'))
for start in range(0, len(frames), 12):
    page = Image.new('RGB', (1600, 780), '#20242a')
    d = ImageDraw.Draw(page)
    for n, path in enumerate(frames[start:start+12]):
        im = Image.open(path)
        im.thumbnail((396, 224))
        x, y = (n % 4) * 400, (n // 4) * 260
        page.paste(im, (x, y + 28))
        d.text((x + 8, y + 6), f'{path.stem} / approx. {(start+n)*8+4}s', fill='white')
    page.save(root / 'references' / f'contact_{start//12+1}.jpg', quality=95)
