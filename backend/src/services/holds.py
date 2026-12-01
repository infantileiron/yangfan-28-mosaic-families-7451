from fastapi import HTTPException
from sqlalchemy import select

from src.config.settings import Session
from src.models.dataset import Dataset
from src.models.hold import HoldSample, HoldTray
from src.schemas.resources import utc
from src.services.audit import record


def register(tray, actor):
    """登记留验托盘，并把各数据批次中该托盘上的样片补登进留验名册。"""
    with Session.begin() as db:
        if db.get(HoldTray, tray) is not None:
            raise HTTPException(409, "该托盘已登记为留验托盘。")
        db.add(HoldTray(tray=tray, actor=actor))
        known = set(db.scalars(select(HoldSample.sample_id)))
        added = 0
        for dataset in db.scalars(select(Dataset)):
            for row in dataset.rows:
                if row["source_tray"] == tray and row["sample_id"] not in known:
                    db.add(HoldSample(sample_id=row["sample_id"], tray=tray, actor=actor))
                    known.add(row["sample_id"])
                    added += 1
        record(db, actor, "hold_tray_registered", tray)
        return {"tray": tray, "held_samples_added": added}


def refresh(db, rows, actor):
    """导入批次时把留验托盘上的样片登记入册；已在册样片换托盘复测也仍在册。"""
    trays = set(db.scalars(select(HoldTray.tray)))
    if not trays:
        return 0
    known = set(db.scalars(select(HoldSample.sample_id)))
    added = 0
    for row in rows:
        if row["source_tray"] in trays and row["sample_id"] not in known:
            db.add(HoldSample(sample_id=row["sample_id"], tray=row["source_tray"], actor=actor))
            known.add(row["sample_id"])
            added += 1
    return added


def held_sample_ids(db):
    return set(db.scalars(select(HoldSample.sample_id)))


def overview():
    with Session() as db:
        trays = db.scalars(select(HoldTray).order_by(HoldTray.created_at, HoldTray.tray))
        samples = db.scalars(select(HoldSample).order_by(HoldSample.created_at, HoldSample.sample_id))
        return {
            "trays": [{"tray": tray.tray, "actor": tray.actor, "created_at": utc(tray.created_at)} for tray in trays],
            "samples": [
                {"sample_id": sample.sample_id, "tray": sample.tray, "created_at": utc(sample.created_at)}
                for sample in samples
            ],
        }
