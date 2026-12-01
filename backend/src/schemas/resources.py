from datetime import datetime, timezone

from src.constants.workflow import BLIND_STATUS_LABELS, BlindStatus


def utc(value: datetime | None):
    return value.replace(tzinfo=timezone.utc).isoformat() if value else None


def dataset_view(dataset, include_rows=False):
    item = {
        "id": dataset.id, "name": dataset.name, "count": len(dataset.rows),
        "checksum": dataset.checksum, "author": dataset.author, "created_at": utc(dataset.created_at),
    }
    if include_rows:
        item["rows"] = dataset.rows
    return item


def run_view(run, include_result=False):
    item = {
        "id": run.id, "dataset_id": run.dataset_id, "label": run.label, "parameter": run.parameter,
        "status": run.status, "error": run.error, "actor": run.actor,
        "created_at": utc(run.created_at), "started_at": utc(run.started_at),
        "finished_at": utc(run.finished_at),
    }
    if include_result:
        item["result"] = run.result
    return item


def review_view(review):
    return {
        "id": review.id, "run_id": review.run_id, "decision": review.decision,
        "samples": review.samples, "note": review.note, "reviewer": review.reviewer,
        "created_at": utc(review.created_at),
    }


def audit_view(event):
    return {"actor": event.actor, "action": event.action, "subject": event.subject, "created_at": utc(event.created_at)}


def blind_trial_view(trial, records_received):
    item = {
        "id": trial.id, "run_id": trial.run_id, "label": trial.label,
        "status": trial.status, "status_label": BLIND_STATUS_LABELS.get(trial.status, trial.status),
        "pairs_total": len(trial.pairs), "actor": trial.actor,
        "created_at": utc(trial.created_at), "finished_at": utc(trial.finished_at),
    }
    if trial.status == BlindStatus.RECONCILED.value:
        item["reconciliation"] = trial.outcome
    else:
        # 配对没验齐时只报待核对，不泄露锁定判断。
        item["records_received"] = records_received
        item["pairs_outstanding"] = len(trial.pairs) - records_received
    return item
