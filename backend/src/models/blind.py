from datetime import datetime

from sqlalchemy import JSON, Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.constants.workflow import BlindStatus
from src.models.base import Base, new_id, utcnow


class BlindTrial(Base):
    """盲拼评估：创建时锁定两种办法对同一批配对的同族判断，验齐后留下对账结果。"""

    __tablename__ = "blind_trials"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    label: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default=BlindStatus.PENDING.value, index=True)
    pairs: Mapped[list] = mapped_column(JSON)
    outcome: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    actor: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    finished_at: Mapped[datetime | None]


class AssemblyRecord(Base):
    """实拼记录：两班可按任意顺序上报，同一配对只认一条。"""

    __tablename__ = "assembly_records"
    __table_args__ = (UniqueConstraint("trial_id", "sample_a", "sample_b", name="one_record_per_pair"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    trial_id: Mapped[str] = mapped_column(ForeignKey("blind_trials.id"), index=True)
    shift: Mapped[str] = mapped_column(String(40))
    sample_a: Mapped[str] = mapped_column(String(120))
    sample_b: Mapped[str] = mapped_column(String(120))
    shareable: Mapped[bool] = mapped_column(Boolean)
    actor: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
