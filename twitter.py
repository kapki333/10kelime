import io
import logging
import tweepy
from card import create_card
from config import config

logger = logging.getLogger(__name__)

_KATEGORI_HASHTAG = {
    "ekonomi": "#ekonomi #haber",
    "gundem": "#gundem #haber",
    "dunya": "#dunya #haber",
    "spor": "#spor #haber",
    "teknoloji": "#teknoloji #haber",
    "saglik": "#saglik #haber",
    "yasam": "#yasam #haber",
    "otomotiv": "#otomotiv #haber",
}


def _bolum_ayir(metin: str, limit: int = 270) -> list[str]:
    """Metni cümle sınırlarından bölerek max `limit` karakterlik parçalara ayırır."""
    cumleler = [c.strip() for c in metin.split(".") if c.strip()]
    parcalar = []
    mevcut = ""
    for cumle in cumleler:
        cumle = cumle + "."
        if len(mevcut) + len(cumle) + 1 <= limit:
            mevcut = (mevcut + " " + cumle).strip()
        else:
            if mevcut:
                parcalar.append(mevcut)
            mevcut = cumle
    if mevcut:
        parcalar.append(mevcut)
    return parcalar or [metin[:limit]]


def _get_api() -> tweepy.API:
    """Medya upload için v1.1 API."""
    auth = tweepy.OAuth1UserHandler(
        config.TWITTER_API_KEY,
        config.TWITTER_API_SECRET,
        config.TWITTER_ACCESS_TOKEN,
        config.TWITTER_ACCESS_TOKEN_SECRET,
    )
    return tweepy.API(auth)


def _upload_card(on_kelimelik: str) -> str | None:
    """Markalı kart oluşturup Twitter'a yükler. Media ID döner."""
    try:
        png = create_card(on_kelimelik)
        api = _get_api()
        media = api.media_upload(filename="card.png", file=io.BytesIO(png))
        return str(media.media_id)
    except Exception as exc:
        logger.warning("Kart yüklenemedi: %s", exc)
        return None


def _get_client() -> tweepy.Client:
    return tweepy.Client(
        bearer_token=config.TWITTER_BEARER_TOKEN,
        consumer_key=config.TWITTER_API_KEY,
        consumer_secret=config.TWITTER_API_SECRET,
        access_token=config.TWITTER_ACCESS_TOKEN,
        access_token_secret=config.TWITTER_ACCESS_TOKEN_SECRET,
    )


def tweet_article(
    on_kelimelik: str,
    link: str,
    kategori: str | None,
    yuz_kelimelik: str | None = None,
    hashtag: str | None = None,
) -> str | None:
    """
    Haberi thread olarak paylaşır.
    1. Tweet: 10 kelimelik özet + link + hashtag
    2. Reply: 100 kelimelik özet

    Returns: ana tweet ID (başarılı) veya None (hata)
    """
    hashtag_str = hashtag if hashtag else _KATEGORI_HASHTAG.get(kategori or "", "#haber")
    ana_metin = f"🗞️ {on_kelimelik}\n\n🔗 {link}\n\n{hashtag_str}"
    if len(ana_metin) > 280:
        ana_metin = ana_metin[:277] + "..."

    media_id = _upload_card(on_kelimelik)

    try:
        client = _get_client()

        # 1. Ana tweet
        kwargs = {"text": ana_metin}
        if media_id:
            kwargs["media_ids"] = [media_id]
        response = client.create_tweet(**kwargs)
        tweet_id = response.data["id"]
        logger.info("Tweet atıldı [%s]: %s", tweet_id, on_kelimelik[:50])

        # 2. Reply: 100 kelimelik özet — tek tweet, cümle sınırından kes
        if yuz_kelimelik:
            detay = _bolum_ayir(yuz_kelimelik, limit=265)[0]
            client.create_tweet(text=f"📖 {detay}", in_reply_to_tweet_id=tweet_id)
            logger.info("Thread reply atıldı [%s]", tweet_id)

        return tweet_id
    except tweepy.TweepyException as exc:
        logger.error("Tweet hatası: %s", exc)
        return None
