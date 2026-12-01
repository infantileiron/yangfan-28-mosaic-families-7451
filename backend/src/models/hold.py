from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, utcnow


class HoldTray(Base):
    """留验托盘：登记后其样片的各次测量均不参与拟合。"""

    __tablename__ = "hold_trays"
    tray: Mapped[str] = mapped_column(String(120), primary_key=True)
    actor: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class HoldSample(Base):
    """留验样片名册：按样片号生效，换过托盘复测也仍然排除在拟合外。"""

    __tablename__ = "hold_samples"
    sample_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    tray: Mapped[str] = mapped_column(String(120))
    actor: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
