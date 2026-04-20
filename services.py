import re
import time
import logging
import feedparser
from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from config import config
from models import Article
from twitter import tweet_article
from llm_provider import call_llm

logger = logging.getLogger(__name__)

_REQUEST_DELAY = config.REQUEST_DELAY

# --------------------------------------------------------------------------- #
# RSS                                                                          #
# --------------------------------------------------------------------------- #

def fetch_rss(feed_url: str, kategori: str | None = None, max_age_days: int = 3) -> list[dict]:
    """
    RSS feed'i parse ederek ham makale listesi döndürür.

    Args:
        feed_url: RSS feed URL'si
        kategori: Haber kategorisi
        max_age_days: Maksimum haber yaşı (gün). Son X gün içindeki haberleri alır.
    """
    parsed = feedparser.parse(feed_url)
    articles = []
    now = datetime.now(timezone.utc)
    max_age = timedelta(days=max_age_days)

    for entry in parsed.entries:
        # Tarih kontrolü - eski haberleri filtrele
        published_date = None
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            try:
                from time import mktime
                published_date = datetime.fromtimestamp(mktime(entry.published_parsed), tz=timezone.utc)
            except (ValueError, OverflowError, OSError):
                pass
        elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
            try:
                from time import mktime
                published_date = datetime.fromtimestamp(mktime(entry.updated_parsed), tz=timezone.utc)
            except (ValueError, OverflowError, OSError):
                pass

        # Eğer tarih varsa ve çok eskiyse atla
        if published_date and (now - published_date) > max_age:
            logger.debug("Eski haber atlandı (yaş: %d gün): %s", (now - published_date).days, entry.get("title", "")[:60])
            continue

        gorsel_url = None
        if hasattr(entry, "media_content") and entry.media_content:
            gorsel_url = entry.media_content[0].get("url")
        elif hasattr(entry, "links"):
            for link in entry.links:
                if link.get("type", "").startswith("image/"):
                    gorsel_url = link.get("href")
                    break
        articles.append(
            {
                "baslik": entry.get("title", "").strip(),
                "orijinal_link": entry.get("link", "").strip(),
                "kategori": kategori,
                "gorsel_url": gorsel_url,
            }
        )
    return articles


# --------------------------------------------------------------------------- #
# LLM çağrısı (Yeni: Çoklu provider desteği)                                  #
# --------------------------------------------------------------------------- #

def _call_llm(prompt: str, max_retries: int = None) -> str:
    """
    LLM API çağrısı (Groq/Ollama/OpenRouter/Gemini)
    Fallback mekanizması ile çoklu provider desteği
    """
    if max_retries is None:
        max_retries = config.GEMINI_MAX_RETRIES  # Backward compatibility

    return call_llm(prompt, provider_name=None, max_retries=max_retries)


# --------------------------------------------------------------------------- #
# Özet üretimi                                                                 #
# --------------------------------------------------------------------------- #

_PROMPT_TEMPLATE = """Sana bir haber başlığı verilecek. İki özet üreteceksin.

--- ÖRNEKLER ---
Başlık: Deprem sonrası enkaz altındaki 3 kişi kurtarıldı
10_KELIME: Deprem enkazından üç kişi sağ kurtarıldı ekipler çalışmaya devam ediyor
100_KELIME: Türkiye'nin doğusunda meydana gelen 6.2 büyüklüğündeki deprem büyük yıkıma neden oldu. Arama kurtarma ekipleri gece boyunca aralıksız çalışarak enkaz altında kalan vatandaşlara ulaşmaya çalıştı. Sabahın erken saatlerinde üç kişi sağ olarak kurtarıldı ve ambulanslarla en yakın hastaneye sevk edildi. Bölgeye ulaşan sağlık ekipleri yaralılara ilk müdahaleyi yerinde yaptı. Afet koordinasyon merkezi bölgede tam kapasiteyle çalışıyor. Enkaz altında başka kişilerin olabileceği düşünülerek operasyonlar devam ediyor. Valiliğin açıklamasına göre onlarca bina ağır hasar gördü. Vatandaşlar geceyi soğukta geçirdi. Yardım malzemeleri bölgeye ulaştırılmaya devam ediyor.
HASHTAG: #deprem #afet #kurtarma #enkaz #gundem

Başlık: Dolar kuru rekor kırarak 38 lirayı geçti
10_KELIME: Dolar 38 lirayı aştı Türk lirası değer kaybetti yatırımcılar tedirgin
100_KELIME: Türk lirası bugün tarihi bir eşiği geçerek dolar karşısında 38 liranın üzerine çıktı. Bu gelişme finansal piyasalarda sert dalgalanmalara yol açtı. Borsa İstanbul günün büyük bölümünü düşüşle kapattı. Merkez Bankası açıklama yapmayı tercih etmezken ekonomistler, kur artışının enflasyon üzerindeki olumsuz etkilerine dikkat çekti. İthalat maliyetlerinin artmasıyla birlikte tüketici fiyatlarında da yükseliş bekleniyor. Döviz büroları önünde uzun kuyruklar oluştu. Hükümet yetkililerinden henüz resmi bir açıklama gelmedi. Piyasa analistleri kısa vadede belirsizliğin süreceğini öngörüyor. Vatandaşlar birikimlerini dövize yöneltiyor.
HASHTAG: #dolar #kur #enflasyon #ekonomi #TürkLirası
--- ÖRNEKLER SONU ---

Şimdi aşağıdaki haber için aynı formatı uygula:

HABER BAŞLIĞI: {baslik}

Kurallar:
- SADECE Türkçe kullan, başka dil karıştırma
- 10_KELIME: noktalama işareti KULLANMA — 8 ile 10 arasında kelime — tam ve anlamlı bir cümle olmalı — yarım bırakma, isim yığma — akıcı ve vurucu
- 100_KELIME: noktalama işaretlerini KULLAN (nokta, virgül vb.) — yaklaşık 100 Türkçe kelime — bilgilendirici ve akıcı — asla liste veya ek kelime ekleme
- HASHTAG: haberin konusuyla ilgili 4-5 Türkçe hashtag — # ile başlasın — boşlukla ayır

10_KELIME:
100_KELIME:
HASHTAG:"""

def _enforce_word_count(metin: str, max_kelime: int = 105) -> str:
    """Fazlaysa programatik kırp. Eksikse olduğu gibi bırak — çöp ekleme."""
    kelimeler = metin.split()
    if len(kelimeler) > max_kelime:
        return " ".join(kelimeler[:max_kelime])
    return metin


def generate_summaries(baslik: str) -> tuple[str, str, str]:
    """
    Gemini ile 10 kelimelik özet, 100 kelimelik özet ve hashtag üretir.
    Returns: (on_kelimelik, yuz_kelimelik, hashtag)
    """
    text = _call_llm(_PROMPT_TEMPLATE.format(baslik=baslik))

    on_kelimelik = ""
    yuz_kelimelik = ""
    hashtag = ""
    for line in text.splitlines():
        line = line.strip()
        # LLM bazen "HABER BAŞLIĞI:" ekleyebiliyor, onu atla
        if line.startswith("HABER") or line.startswith("Başlık:") or not line:
            continue
        if line.startswith("10_KELIME:") or line.startswith("10 KELİME:"):
            on_kelimelik = line.replace("10_KELIME:", "").replace("10 KELİME:", "").strip()
        elif line.startswith("100_KELIME:") or line.startswith("100 KELİME:"):
            yuz_kelimelik = line.replace("100_KELIME:", "").replace("100 KELİME:", "").strip()
        elif line.startswith("HASHTAG:") or line.startswith("#"):
            hashtag = line.replace("HASHTAG:", "").strip()

    kelimeler = on_kelimelik.split()
    if len(kelimeler) > 10:
        on_kelimelik = " ".join(kelimeler[:10])

    yuz_kelimelik = _enforce_word_count(yuz_kelimelik, max_kelime=105)

    return on_kelimelik, yuz_kelimelik, hashtag


# --------------------------------------------------------------------------- #
# Duplikasyon kontrolü                                                         #
# --------------------------------------------------------------------------- #

_STOPWORDS = {
    "ve", "bir", "bu", "ile", "da", "de", "ki", "mi", "mu", "mü",
    "için", "den", "dan", "ten", "tan", "nin", "nın", "nun", "nün",
    "ın", "in", "un", "ün", "e", "a", "i", "o", "ö", "u", "ü",
    "en", "çok", "daha", "kadar", "gibi", "sonra", "önce", "ne",
    "bu", "şu", "o", "biz", "siz", "onlar", "var", "yok",
}

_SIMILARITY_THRESHOLD = config.SIMILARITY_THRESHOLD
_DEDUP_WINDOW_HOURS = config.DEDUP_WINDOW_HOURS


def _normalize(baslik: str) -> set[str]:
    """Başlığı küçük harfe çevirir, noktalama kaldırır, stopword'leri atar."""
    baslik = baslik.lower()
    baslik = re.sub(r"[^\w\s]", " ", baslik)
    kelimeler = baslik.split()
    return {k for k in kelimeler if k not in _STOPWORDS and len(k) > 2}


def _is_duplicate(db: Session, baslik: str, kategori: str | None) -> bool:
    """Son 24 saatte aynı kategoride benzer başlıklı haber varsa True döner."""
    since = datetime.now(timezone.utc) - timedelta(hours=_DEDUP_WINDOW_HOURS)
    query = db.query(Article.baslik).filter(Article.olusturulma_tarihi >= since)
    if kategori:
        query = query.filter(Article.kategori == kategori)

    yeni = _normalize(baslik)
    if not yeni:
        return False

    for (mevcut_baslik,) in query:
        mevcut = _normalize(mevcut_baslik)
        if not mevcut:
            continue
        kesisim = len(yeni & mevcut)
        birlesim = len(yeni | mevcut)
        if kesisim / birlesim >= _SIMILARITY_THRESHOLD:
            logger.debug(
                "Duplikat atlandı (%.0f%% benzerlik): %s",
                100 * kesisim / birlesim,
                baslik[:60],
            )
            return True
    return False


# --------------------------------------------------------------------------- #
# Orchestration                                                                #
# --------------------------------------------------------------------------- #

def process_feed(db: Session, feed_url: str, kategori: str | None = None) -> dict:
    """
    RSS feed'ini çekip özetler oluşturur ve veritabanına kaydeder.
    Returns: {'islenen': int, 'atlanan': int, 'hatali': int}
    """
    try:
        raw_articles = fetch_rss(feed_url, kategori, max_age_days=config.MAX_NEWS_AGE_DAYS)
    except Exception as exc:
        logger.error("RSS feed cekme hatasi [%s]: %s", feed_url, exc)
        return {"islenen": 0, "atlanan": 0, "hatali": 1}

    stats = {"islenen": 0, "atlanan": 0, "hatali": 0}
    tweet_sayac = 0  # bu taramada atılan tweet sayısı

    for item in raw_articles:
        if not item["baslik"] or not item["orijinal_link"]:
            stats["atlanan"] += 1
            continue

        # URL bazlı dedup (aynı kaynak)
        exists = db.query(Article).filter_by(orijinal_link=item["orijinal_link"]).first()
        if exists:
            stats["atlanan"] += 1
            continue

        # Başlık benzerliği bazlı dedup (farklı kaynak, aynı haber)
        if _is_duplicate(db, item["baslik"], item["kategori"]):
            stats["atlanan"] += 1
            continue

        try:
            on_kelimelik, yuz_kelimelik, hashtag = generate_summaries(item["baslik"])
            if tweet_sayac >= config.MAX_TWEET_PER_KATEGORI:
                stats["atlanan"] += 1
                logger.debug("Tweet limiti doldu (%d), atlandi: %s", config.MAX_TWEET_PER_KATEGORI, item["baslik"][:60])
                continue

            # Twitter paylaşımı
            tweet_id = tweet_article(on_kelimelik, item["orijinal_link"], item["kategori"], yuz_kelimelik, hashtag)
            if tweet_id:
                tweet_sayac += 1



            article = Article(
                baslik=item["baslik"],
                orijinal_link=item["orijinal_link"],
                kategori=item["kategori"],
                gorsel_url=item["gorsel_url"],
                on_kelimelik_ozet=on_kelimelik,
                yuz_kelimelik_ozet=yuz_kelimelik,
                hashtag=hashtag,
                tweet_id=tweet_id,
            )
            db.add(article)
            db.commit()
            db.refresh(article)
            stats["islenen"] += 1
            logger.info("Kaydedildi [%d] tweet=%s: %s", article.id, tweet_id, item["baslik"][:60])
        except IntegrityError:
            db.rollback()
            stats["atlanan"] += 1
        except Exception as exc:
            db.rollback()
            stats["hatali"] += 1
            logger.error("Hata [%s]: %s", item["baslik"][:60], exc)

        time.sleep(_REQUEST_DELAY)

    return stats
