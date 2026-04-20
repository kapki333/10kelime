import logging
import threading
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from config import check_config
from database import Base, SessionLocal, engine, get_db
from feeds import FEEDS
from models import Article
from services import process_feed, generate_summaries, _is_duplicate
from twitter import tweet_article

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Yapılandırma kontrolü
try:
    check_config()
    logger.info("Yapilandirma kontrolu basarili.")
except ValueError as e:
    logger.error("Yapilandirma hatasi: %s", e)
    raise


# --------------------------------------------------------------------------- #
# Lifespan: DB tablolarını otomatik oluştur                                   #
# --------------------------------------------------------------------------- #

def _run_feed(url: str, kategori: str | None):
    db = SessionLocal()
    try:
        logger.info("Zamanlayici tetiklendi: %s", url)
        stats = process_feed(db, url, kategori)
        logger.info("Zamanlayici sonucu: %s", stats)
    except Exception as exc:
        logger.error("Zamanlayici hatasi [%s]: %s", url, exc)
    finally:
        db.close()



@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Uygulama basliyor — veritabani tablolari kontrol ediliyor...")
    Base.metadata.create_all(bind=engine)
    logger.info("Tablolar hazir.")

    scheduler = BackgroundScheduler()
    for feed in FEEDS:
        job_id = f"{feed['kategori']}_{feed['url'][-30:]}"
        scheduler.add_job(
            _run_feed,
            trigger="interval",
            minutes=feed["interval_minutes"],
            args=[feed["url"], feed["kategori"]],
            id=job_id,
            replace_existing=True,
        )
        logger.info(
            "Feed zamanlandı: [%s] %s → her %d dakikada bir",
            feed["kategori"],
            feed["url"],
            feed["interval_minutes"],
        )
    scheduler.start()
    logger.info("Zamanlayici aktif.")

    # Başlangıçta tüm feedleri tek bir arka plan thread'inde sırayla tara (Rate limit ve DB pool yorulmasın diye)
    def _run_all_feeds_sequential():
        import time
        for feed in FEEDS:
            _run_feed(feed["url"], feed["kategori"])
            time.sleep(5)  # Feedler arası kısa bir bekleme

    t = threading.Thread(target=_run_all_feeds_sequential, daemon=True)
    t.start()
    logger.info("Baslangic taramasi baslatildi (%d feed sirayla islenecek).", len(FEEDS))

    yield

    scheduler.shutdown(wait=False)
    logger.info("Uygulama kapaniyor.")


app = FastAPI(
    title="10kelime Media Automation API",
    description="Omni-channel haber otomasyonu: RSS → Gemini → PostgreSQL",
    version="1.0.0",
    lifespan=lifespan,
)


# --------------------------------------------------------------------------- #
# Schemas                                                                      #
# --------------------------------------------------------------------------- #

class FeedRequest(BaseModel):
    feed_url: HttpUrl
    kategori: str | None = None


class ArticleOut(BaseModel):
    id: int
    baslik: str
    orijinal_link: str
    kategori: str | None
    gorsel_url: str | None
    on_kelimelik_ozet: str | None
    yuz_kelimelik_ozet: str | None
    tweet_id: str | None

    model_config = {"from_attributes": True}


class FeedStats(BaseModel):
    islenen: int
    atlanan: int
    hatali: int


# --------------------------------------------------------------------------- #
# Endpoints                                                                    #
# --------------------------------------------------------------------------- #

@app.get("/", tags=["Health"])
def root():
    return {"durum": "aktif", "proje": "10kelime"}


@app.post("/feed/isle", response_model=FeedStats, tags=["Feed"])
def isle_feed(body: FeedRequest, db: Session = Depends(get_db)):
    """
    Verilen RSS feed URL'sini çeker, Gemini ile özetler üretir
    ve yeni haberleri veritabanına kaydeder.
    """
    logger.info("Feed isleniyor: %s", body.feed_url)
    stats = process_feed(db, str(body.feed_url), body.kategori)
    logger.info("Sonuc: %s", stats)
    return stats


@app.get("/haberler", response_model=list[ArticleOut], tags=["Haberler"])
def haberleri_listele(
    kategori: str | None = Query(default=None, description="Kategori filtresi"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Kaydedilen haberleri sayfalı ve opsiyonel kategori filtresiyle listeler."""
    query = db.query(Article)
    if kategori:
        query = query.filter(Article.kategori == kategori)
    return query.order_by(Article.olusturulma_tarihi.desc()).offset(offset).limit(limit).all()


@app.get("/haberler/{article_id}", response_model=ArticleOut, tags=["Haberler"])
def haber_detay(article_id: int, db: Session = Depends(get_db)):
    """ID'ye göre tek bir haberin tüm detaylarını döndürür."""
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Haber bulunamadi.")
    return article


@app.delete("/haberler/{article_id}", status_code=204, tags=["Haberler"])
def haber_sil(article_id: int, db: Session = Depends(get_db)):
    """Belirtilen haberi veritabanından siler."""
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Haber bulunamadi.")
    db.delete(article)
    db.commit()



# Dev runner                                                                   #
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
