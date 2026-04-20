import io
import os
import requests
from PIL import Image, ImageDraw, ImageFont
from config import config

_W, _H = config.CARD_WIDTH, config.CARD_HEIGHT
_FONT_MAIN = config.FONT_MAIN
_FONT_BOLD = config.FONT_BOLD
_FONT_REG  = config.FONT_REG

_KATEGORI_QUERY = {
    "ekonomi": "finance economy",
    "gundem":  "city news turkey",
    "dunya":   "world globe",
    "spor":    "sport stadium",
}


def _fetch_unsplash(query: str) -> bytes | None:
    """Unsplash'tan arama yapıp rastgele bir fotoğraf indirir."""
    if not config.UNSPLASH_ACCESS_KEY:
        return None
    try:
        resp = requests.get(
            "https://api.unsplash.com/photos/random",
            params={"query": query, "orientation": "landscape", "content_filter": "high"},
            headers={"Authorization": f"Client-ID {config.UNSPLASH_ACCESS_KEY}"},
            timeout=10,
        )
        resp.raise_for_status()
        img_url = resp.json()["urls"]["regular"]
        img_resp = requests.get(img_url, timeout=15)
        img_resp.raise_for_status()
        return img_resp.content
    except Exception:
        return None


def _upper_tr(text: str) -> str:
    """Türkçe karakterlere duyarlı büyük harf dönüşümü."""
    return text.replace("i", "İ").replace("ı", "I").upper()


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines, current = [], ""
    dummy_draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for word in words:
        test = (current + " " + word).strip()
        if dummy_draw.textlength(test, font=font) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _draw_text_layer(img: Image.Image, on_kelimelik: str):
    """Yazıları çizer. img üzerinde in-place çalışır."""
    draw = ImageDraw.Draw(img)

    # Ana metin — tam dikey orta
    font_main = ImageFont.truetype(_FONT_MAIN, 66)
    satirlar = _wrap_text(_upper_tr(on_kelimelik), font_main, _W - 120)
    line_h = 82
    toplam_h = len(satirlar) * line_h
    y = (_H - toplam_h) // 2 + 40

    for satir in satirlar:
        satir_w = draw.textlength(satir, font=font_main)
        x = (_W - satir_w) // 2
        draw.text((x + 3, y + 3), satir, font=font_main, fill=(110, 5, 5))
        draw.text((x, y), satir, font=font_main, fill=(255, 255, 255))
        y += line_h


_LOGO_PATH = os.path.join(os.path.dirname(__file__), "logo.png")
_LOGO_SIZE = config.LOGO_SIZE  # kart üzerindeki logo boyutu (px)


def _paste_logo(img: Image.Image):
    """Logoyu üst ortaya yapıştırır."""
    if not os.path.exists(_LOGO_PATH):
        return
    logo = Image.open(_LOGO_PATH).convert("RGBA")
    ratio = _LOGO_SIZE / max(logo.size)
    new_size = (int(logo.width * ratio), int(logo.height * ratio))
    logo = logo.resize(new_size, Image.LANCZOS)
    x = (_W - new_size[0]) // 2
    y = 20
    img.paste(logo, (x, y), logo)


def create_card(on_kelimelik: str) -> bytes:
    """
    Kırmızı zemin üzerine logo + yazı kartı.
    Returns: PNG bytes
    """
    img = Image.new("RGB", (_W, _H), (160, 15, 15))
    _draw_text_layer(img, on_kelimelik)
    _paste_logo(img)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.read()
