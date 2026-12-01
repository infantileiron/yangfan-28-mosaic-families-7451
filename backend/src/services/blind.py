from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.business import blind as compute
from src.config.settings import Session
from src.constants.workflow import BlindStatus, Stage
from src.models.base import utcnow
from src.models.blind import AssemblyRecord, BlindTrial
from src.schemas.resources import blind_trial_view
from src.services import datasets, runs
from src.services.audit import record


def create_trial(body, actor):
    """盲拼前锁定两种办法对同一批配对的同族判断。"""
    with Session.begin() as db:
        run = runs.require(db, body.run_id)
        if run.status != Stage.SUCCEEDED.value or run.result is None:
            raise HTTPException(409, "计算完成后才能锁定盲拼判断。")
        if any("baseline_family" not in row for row in run.result["rows"]):
            raise HTTPException(409, "该计算单不含质心分组标签。请重新提交计算后再锁定盲拼判断。")
        dataset = datasets.require(db, run.dataset_id)
        valid = {row["sample_id"] for row in dataset.rows}
        pairs = []
        seen = set()
        for item in body.pairs:
            key = compute.pair_key(item.a, item.b)
            if key[0] == key[1]:
                raise HTTPException(422, "配对需为两块不同样片。")
            missing = [sample for sample in key if sample not in valid]
            if missing:
                raise HTTPException(422, f"配对样片不属于本次计算批次：{', '.join(missing)}。")
            if key not in seen:
                seen.add(key)
                pairs.append(key)
        rows_by_id = {row["sample_id"]: row for row in run.result["rows"]}
        excluded = {row["sample_id"] for row in run.result.get("excluded", [])}
        trial = BlindTrial(run_id=run.id, label=body.label, pairs=compute.lock_judgments(pairs, rows_by_id, excluded), actor=actor)
        db.add(trial)
        db.flush()
        record(db, actor, "blind_trial_created", trial.id)
        return blind_trial_view(trial, 0)


def add_records(trial_id, body, actor):
    """登记一个班次的实拼记录；配对验齐时当即对账。"""
    with Session.begin() as db:
        trial = db.get(BlindTrial, trial_id, with_for_update=True)
        if trial is None:
            raise HTTPException(404, "盲拼评估不存在。")
        if trial.status != BlindStatus.PENDING.value:
            raise HTTPException(409, "盲拼对账已完成，不再接收实拼记录。")
        locked = {compute.pair_key(pair["a"], pair["b"]) for pair in trial.pairs}
        incoming = []
        seen = set()
        for item in body.records:
            key = compute.pair_key(item.a, item.b)
            if key[0] == key[1]:
                raise HTTPException(422, "配对需为两块不同样片。")
            if key not in locked:
                raise HTTPException(422, f"实拼记录包含未锁定的配对：{key[0]} / {key[1]}。")
            if key in seen:
                raise HTTPException(422, f"同一配对重复上报：{key[0]} / {key[1]}。")
            seen.add(key)
            incoming.append((key, item.shareable))
        recorded = {tuple(row) for row in db.execute(
            select(AssemblyRecord.sample_a, AssemblyRecord.sample_b).where(AssemblyRecord.trial_id == trial.id)
        )}
        repeated = [key for key, _ in incoming if key in recorded]
        if repeated:
            raise HTTPException(409, f"配对已有实拼记录：{repeated[0][0]} / {repeated[0][1]}。")
        for (sample_a, sample_b), shareable in incoming:
            db.add(AssemblyRecord(
                trial_id=trial.id, shift=body.shift, sample_a=sample_a, sample_b=sample_b,
                shareable=shareable, actor=actor,
            ))
        try:
            db.flush()
        except IntegrityError as exc:
            raise HTTPException(409, "配对已有实拼记录。") from exc
        record(db, actor, "assembly_records_added", trial.id)
        received = len(recorded) + len(incoming)
        if received == len(locked):
            actual = {
                compute.pair_key(entry.sample_a, entry.sample_b): entry.shareable
                for entry in db.scalars(select(AssemblyRecord).where(AssemblyRecord.trial_id == trial.id))
            }
            trial.status = BlindStatus.RECONCILED.value
            trial.outcome = compute.reconcile(trial.pairs, actual)
            trial.finished_at = utcnow()
            record(db, actor, "blind_trial_reconciled", trial.id)
        return blind_trial_view(trial, received)


def list_trials():
    with Session() as db:
        trials = db.scalars(select(BlindTrial).order_by(BlindTrial.created_at.desc(), BlindTrial.id.desc()))
        counts = dict(db.execute(select(AssemblyRecord.trial_id, func.count()).group_by(AssemblyRecord.trial_id)).all())
        return [blind_trial_view(trial, counts.get(trial.id, 0)) for trial in trials]


def get_trial(trial_id):
    with Session() as db:
        trial = db.get(BlindTrial, trial_id)
        if trial is None:
            raise HTTPException(404, "盲拼评估不存在。")
        received = db.scalar(select(func.count()).select_from(AssemblyRecord).where(AssemblyRecord.trial_id == trial.id))
        return blind_trial_view(trial, received)
