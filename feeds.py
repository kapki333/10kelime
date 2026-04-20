"""
Takip edilen RSS feed listesi.
Her feed için:
  - url              : RSS adresi
  - kategori         : veritabanında kullanılacak kategori etiketi
  - interval_minutes : kaç dakikada bir taransın
"""

# Feed yapılandırmaları
FEEDS = [
    # ============================================
    # SON DAKİKA / ANLIK HABERLER (ÖNCELİKLİ!)
    # ============================================
    {
        "url": "https://www.ntv.com.tr/son-dakika.rss",
        "kategori": "sondakika",
        "interval_minutes": 20,  # Rate limit için yavaşlatıldı
    },
    {
        "url": "https://www.hurriyet.com.tr/rss/anasayfa",
        "kategori": "sondakika",
        "interval_minutes": 20,
    },
    {
        "url": "https://www.cnnturk.com/feed/rss/all/news",
        "kategori": "sondakika",
        "interval_minutes": 20,
    },
    {
        "url": "https://www.sabah.com.tr/rss/anasayfa.xml",
        "kategori": "sondakika",
        "interval_minutes": 20,
    },
    {
        "url": "https://www.haberturk.com/rss",
        "kategori": "sondakika",
        "interval_minutes": 20,
    },
    {
        "url": "https://www.milliyet.com.tr/rss/rssnew/gundemrss.xml",
        "kategori": "sondakika",
        "interval_minutes": 20,
    },

    # ============================================
    # EKONOMİ
    # ============================================
    {
        "url": "https://www.ntv.com.tr/ekonomi.rss",
        "kategori": "ekonomi",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.cnnturk.com/feed/rss/ekonomi/news",
        "kategori": "ekonomi",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.hurriyet.com.tr/rss/ekonomi",
        "kategori": "ekonomi",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.haberturk.com/rss/kategori/ekonomi.xml",
        "kategori": "ekonomi",
        "interval_minutes": 60,
    },

    # ============================================
    # GÜNDEM
    # ============================================
    {
        "url": "https://www.ntv.com.tr/turkiye.rss",
        "kategori": "gundem",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.cnnturk.com/feed/rss/turkiye/news",
        "kategori": "gundem",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.hurriyet.com.tr/rss/gundem",
        "kategori": "gundem",
        "interval_minutes": 60,
    },

    # ============================================
    # DÜNYA
    # ============================================
    {
        "url": "https://www.ntv.com.tr/dunya.rss",
        "kategori": "dunya",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.cnnturk.com/feed/rss/dunya/news",
        "kategori": "dunya",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.hurriyet.com.tr/rss/dunya",
        "kategori": "dunya",
        "interval_minutes": 60,
    },

    # ============================================
    # SPOR
    # ============================================
    {
        "url": "https://www.cnnturk.com/feed/rss/spor/news",
        "kategori": "spor",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.hurriyet.com.tr/rss/spor",
        "kategori": "spor",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.ntv.com.tr/spor.rss",
        "kategori": "spor",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.haberturk.com/rss/kategori/spor.xml",
        "kategori": "spor",
        "interval_minutes": 60,
    },

    # ----- TEKNOLOJİ -----
    {
        "url": "https://www.hurriyet.com.tr/rss/teknoloji",
        "kategori": "teknoloji",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.cnnturk.com/feed/rss/teknoloji/news",
        "kategori": "teknoloji",
        "interval_minutes": 60,
    },

    # ----- SAĞLIK -----
    {
        "url": "https://www.ntv.com.tr/saglik.rss",
        "kategori": "saglik",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.hurriyet.com.tr/rss/saglik",
        "kategori": "saglik",
        "interval_minutes": 60,
    },

    # ----- YAŞAM -----
    {
        "url": "https://www.hurriyet.com.tr/rss/yasam",
        "kategori": "yasam",
        "interval_minutes": 60,
    },
    {
        "url": "https://www.ntv.com.tr/yasam.rss",
        "kategori": "yasam",
        "interval_minutes": 60,
    },

    # ----- OTOMOTİV -----
    {
        "url": "https://www.ntv.com.tr/otomobil.rss",
        "kategori": "otomotiv",
        "interval_minutes": 60,
    },

    # Yeni feed eklemek için bu bloğu kopyala:
    # {
    #     "url": "https://...",
    #     "kategori": "kategori_adi",
    #     "interval_minutes": 30,
    # },
]
