"""Veritabanını temizleme scripti"""
from database import SessionLocal, engine
from sqlalchemy import text

def reset_database():
    """Tüm haberleri sil ve ID sequence'i sıfırla"""
    db = SessionLocal()
    try:
        # Tüm haberleri sil
        result = db.execute(text("DELETE FROM articles"))
        deleted_count = result.rowcount

        # Sequence'i sıfırla
        db.execute(text("ALTER SEQUENCE articles_id_seq RESTART WITH 1"))

        db.commit()
        print(f"OK: {deleted_count} haber silindi!")
        print("OK: ID sequence sifirlanda!")
        print("OK: Veritabani temizlendi!")

    except Exception as e:
        db.rollback()
        print(f"HATA: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    print("Veritabani temizleniyor...")
    reset_database()
