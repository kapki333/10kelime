# 10kelime Kullanım Kılavuzu

Bu dokümant, 10kelime platformunu günlük kullanım için pratik bilgiler içerir.

## Hızlı Başlangıç

### Sunucuyu Başlatma

```bash
cd 10kelime
python main.py
```

Sunucu başladığında:
- API: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Sunucuyu Durdurma

- Terminal'de `Ctrl+C` tuşlarına basın

## Yaygın Kullanım Senaryoları

### 1. Yeni RSS Feed Ekleme

[feeds.py](feeds.py) dosyasını açın ve yeni feed ekleyin:

```python
FEEDS = [
    # ... mevcut feedler
    {
        "url": "https://example.com/teknoloji.rss",
        "kategori": "teknoloji",
        "interval_minutes": 60,  # Her 60 dakikada bir tara
    },
]
```

Sunucuyu yeniden başlatın.

### 2. Tweet Limitini Değiştirme

`.env` dosyasında:

```env
MAX_TWEET_PER_KATEGORI=5  # Kategori başına 5 tweet
```

### 3. Feed Tarama Sıklığını Ayarlama

[feeds.py](feeds.py) dosyasında `interval_minutes` değerini değiştirin:

```python
{
    "url": "https://example.com/rss",
    "kategori": "gundem",
    "interval_minutes": 15,  # Her 15 dakikada bir
}
```

### 4. Manuel Feed İşleme

API üzerinden manuel olarak feed işleyebilirsiniz:

```bash
curl -X POST "http://localhost:8000/feed/isle" \
  -H "Content-Type: application/json" \
  -d '{
    "feed_url": "https://example.com/rss",
    "kategori": "teknoloji"
  }'
```

### 5. Son Haberleri Görüntüleme

```bash
# Son 10 haber
curl "http://localhost:8000/haberler?limit=10"

# Ekonomi kategorisinden son 5 haber
curl "http://localhost:8000/haberler?kategori=ekonomi&limit=5"
```

### 6. Belirli Bir Haberi Silme

```bash
curl -X DELETE "http://localhost:8000/haberler/123"
```

## Performans İpuçları

### 1. Rate Limiting

**Gemini API:**
- Free tier: 15 request/minute
- `.env` dosyasında `REQUEST_DELAY=4` yaparak güvenli tarafta kalın

**Twitter API:**
- Free tier: 1500 tweet/month
- `MAX_TWEET_PER_KATEGORI` ile günlük limiti kontrol edin

### 2. Duplikasyon Ayarları

Benzer haberleri filtrelemek için:

```env
SIMILARITY_THRESHOLD=0.55  # 0-1 arası, yüksek = daha katı
DEDUP_WINDOW_HOURS=24      # Son X saatte benzer haber kontrolü
```

**Örnekler:**
- `SIMILARITY_THRESHOLD=0.4`: Daha az benzerlik yeterli (daha çok filtre)
- `SIMILARITY_THRESHOLD=0.7`: Çok benzer olmalı (daha az filtre)

### 3. Veritabanı Bakımı

Eski haberleri temizlemek için:

```sql
-- 30 günden eski haberleri sil
DELETE FROM articles
WHERE olusturulma_tarihi < NOW() - INTERVAL '30 days';
```

## Monitoring

### Logları İzleme

```bash
# Linux/Mac
tail -f /path/to/logs/*.log

# Windows PowerShell
Get-Content logs/*.log -Wait
```

### Veritabanı İstatistikleri

```sql
-- Kategori başına haber sayısı
SELECT kategori, COUNT(*) as toplam
FROM articles
GROUP BY kategori;

-- Son 24 saatte eklenen haberler
SELECT COUNT(*) as son_24_saat
FROM articles
WHERE olusturulma_tarihi > NOW() - INTERVAL '24 hours';

-- Tweet atılan haberler
SELECT COUNT(*) as tweet_atildi
FROM articles
WHERE tweet_id IS NOT NULL;
```

## Hata Ayıklama

### Debug Modu

Detaylı log için:

```python
# main.py içinde
logging.basicConfig(
    level=logging.DEBUG,  # INFO yerine DEBUG
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
```

### Yaygın Hatalar ve Çözümleri

#### "Gemini 429 hatası"

**Neden:** Rate limit aşıldı
**Çözüm:**
```env
REQUEST_DELAY=5  # Daha uzun gecikme
GEMINI_MAX_RETRIES=6  # Daha fazla deneme
```

#### "Tweet atılamadı"

**Neden:** Twitter API limiti veya yetki sorunu
**Çözüm:**
1. Twitter Developer Portal'dan limitinizi kontrol edin
2. API v2 Write yetkisi olduğundan emin olun
3. Token'ları yenileyin

#### "Benzer haberler tweet atılıyor"

**Neden:** Duplikasyon eşiği düşük
**Çözüm:**
```env
SIMILARITY_THRESHOLD=0.65  # Daha yüksek eşik
```

#### "Feed işlenmiyor"

**Neden:** RSS feed formatı uyumsuz
**Çözüm:**
1. Feed URL'sini tarayıcıda açıp kontrol edin
2. `services.py` içinde `fetch_rss` fonksiyonunu debug edin

## Bakım

### Günlük

- [ ] Logları kontrol et
- [ ] Tweet limitlerini kontrol et
- [ ] Hata sayısını kontrol et

### Haftalık

- [ ] Veritabanı boyutunu kontrol et
- [ ] API kotalarını kontrol et
- [ ] Feed'lerin aktif olduğunu kontrol et

### Aylık

- [ ] Eski haberleri temizle
- [ ] Bağımlılıkları güncelle (`pip list --outdated`)
- [ ] Backup al

## Backup

### Veritabanı Backup

```bash
# PostgreSQL dump
pg_dump -U postgres 10kelime > backup_$(date +%Y%m%d).sql

# Geri yükleme
psql -U postgres 10kelime < backup_20260402.sql
```

### Yapılandırma Backup

```bash
# .env dosyasını güvenli bir yere kopyala (dikkat: hassas bilgi içerir)
cp .env .env.backup.$(date +%Y%m%d)
```

## Production Deployment

### 1. Gunicorn ile Çalıştırma

```bash
pip install gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### 2. Systemd Service (Linux)

`/etc/systemd/system/10kelime.service`:

```ini
[Unit]
Description=10kelime Media Automation
After=network.target postgresql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/10kelime
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Başlat:
```bash
sudo systemctl enable 10kelime
sudo systemctl start 10kelime
sudo systemctl status 10kelime
```

### 3. Nginx Reverse Proxy

```nginx
server {
    listen 80;
    server_name example.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 4. Docker (Gelecek)

```dockerfile
# Dockerfile oluşturulacak
```

## Güvenlik Kontrol Listesi

- [ ] `.env` dosyası `.gitignore` içinde
- [ ] API anahtarları production'da environment variable olarak
- [ ] PostgreSQL güçlü şifre kullanıyor
- [ ] Firewall sadece gerekli portlara izin veriyor
- [ ] HTTPS kullanılıyor (production)
- [ ] Loglar düzenli temizleniyor
- [ ] Dependency'ler güncel

## Destek

Sorun yaşarsanız:

1. [README.md](README.md) ve bu dokümantasyonu okuyun
2. Logları kontrol edin
3. GitHub Issues'da arayın
4. Yeni issue açın

---

**İpucu:** Bu kılavuzu düzenli olarak güncelleyin ve kendi kullanım senaryolarınızı ekleyin!
