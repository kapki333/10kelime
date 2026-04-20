from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    baslik: Mapped[str] = mapped_column(String(512), nullable=False)
    orijinal_link: Mapped[str] = mapped_column(String(2048), unique=True, nullable=False)
    kategori: Mapped[str | None] = mapped_column(String(128), nullable=True)
    gorsel_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    on_kelimelik_ozet: Mapped[str | None] = mapped_column(String(256), nullable=True)
    yuz_kelimelik_ozet: Mapped[str | None] = mapped_column(Text, nullable=True)
    hashtag: Mapped[str | None] = mapped_column(String(256), nullable=True)
    tweet_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    olusturulma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<Article id={self.id} baslik={self.baslik[:40]!r}>"
