"""
Uygulama yapılandırma ayarları.
Tüm environment variable'lar buradan yönetilir.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Merkezi yapılandırma sınıfı"""

    # LLM Provider (Çoklu Destek - v1.2.0)
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")  # groq, ollama, openrouter, gemini

    # Groq API (ÜCRETSİZ - Önerilen)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")

    # Ollama (Self-hosted - ÜCRETSİZ)
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

    # OpenRouter (Ucuz - $0.02/1M token)
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "mistralai/mistral-7b-instruct")

    # Gemini API (Fallback - Ücretli)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    REQUEST_DELAY: float = float(os.getenv("REQUEST_DELAY", "2"))
    GEMINI_MAX_RETRIES: int = int(os.getenv("GEMINI_MAX_RETRIES", "4"))

    # Hugging Face API (Fallback - Ücretsiz)
    HUGGINGFACE_API_KEY: str = os.getenv("HUGGINGFACE_API_KEY", "")
    HUGGINGFACE_MODEL: str = os.getenv("HUGGINGFACE_MODEL", "meta-llama/Meta-Llama-3-8B-Instruct")

    # Twitter API
    TWITTER_API_KEY: str = os.getenv("TWITTER_API_KEY", "")
    TWITTER_API_SECRET: str = os.getenv("TWITTER_API_SECRET", "")
    TWITTER_ACCESS_TOKEN: str = os.getenv("TWITTER_ACCESS_TOKEN", "")
    TWITTER_ACCESS_TOKEN_SECRET: str = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "")
    TWITTER_BEARER_TOKEN: str = os.getenv("TWITTER_BEARER_TOKEN", "")


    # Unsplash API (optional)
    UNSPLASH_ACCESS_KEY: str = os.getenv("UNSPLASH_ACCESS_KEY", "")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    # Application Settings
    MAX_TWEET_PER_KATEGORI: int = int(os.getenv("MAX_TWEET_PER_KATEGORI", "3"))
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.55"))
    DEDUP_WINDOW_HOURS: int = int(os.getenv("DEDUP_WINDOW_HOURS", "24"))
    MAX_NEWS_AGE_DAYS: int = int(os.getenv("MAX_NEWS_AGE_DAYS", "3"))  # Maksimum haber yaşı (gün)

    # Font paths (Windows)
    FONT_MAIN: str = os.getenv("FONT_MAIN", "arial.ttf")
    FONT_BOLD: str = os.getenv("FONT_BOLD", "arialbd.ttf")
    FONT_REG: str = os.getenv("FONT_REG", "arial.ttf")

    # Card dimensions
    CARD_WIDTH: int = int(os.getenv("CARD_WIDTH", "1200"))
    CARD_HEIGHT: int = int(os.getenv("CARD_HEIGHT", "675"))
    LOGO_SIZE: int = int(os.getenv("LOGO_SIZE", "140"))

    @classmethod
    def validate(cls) -> list[str]:
        """
        Gerekli yapılandırmaların eksik olup olmadığını kontrol eder.
        Returns: Eksik yapılandırmaların listesi
        """
        missing = []

        # Database her zaman gerekli
        if not cls.DATABASE_URL:
            missing.append("DATABASE_URL")

        # LLM Provider kontrolü (en az bir tanesi gerekli)
        has_llm = any([
            cls.GROQ_API_KEY,
            cls.OLLAMA_BASE_URL,
            cls.OPENROUTER_API_KEY,
            cls.GEMINI_API_KEY,
        ])
        if not has_llm:
            missing.append("LLM_PROVIDER (en az biri: GROQ_API_KEY, OLLAMA_BASE_URL, OPENROUTER_API_KEY, GEMINI_API_KEY)")

        # Twitter opsiyonel (tüm alanlar varsa aktif)
        twitter_fields = [
            cls.TWITTER_API_KEY,
            cls.TWITTER_API_SECRET,
            cls.TWITTER_ACCESS_TOKEN,
            cls.TWITTER_ACCESS_TOKEN_SECRET,
            cls.TWITTER_BEARER_TOKEN,
        ]
        if any(twitter_fields) and not all(twitter_fields):
            missing.append("TWITTER_* (eksik Twitter API bilgileri)")



        return missing


# Uygulama başlangıcında yapılandırma kontrolü
def check_config():
    """Yapılandırmayı kontrol eder ve eksik alanları loglar."""
    missing = Config.validate()
    if missing:
        raise ValueError(
            f"Eksik yapılandırma tespit edildi: {', '.join(missing)}. "
            f"Lütfen .env dosyasını kontrol edin."
        )


# Export
config = Config()
