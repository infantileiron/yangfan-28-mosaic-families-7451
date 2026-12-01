"""盲拼对账：锁定两种分族办法的同族判断，并与实拼结果按同一批配对比较。"""

METHODS = ("spectral", "kmeans")
METHOD_LABELS = {"spectral": "近邻分族", "kmeans": "质心分组"}
CATEGORIES = ("correct", "false_shareable", "false_unshareable", "no_judgment")
CATEGORY_LABELS = {
    "correct": "判断正确",
    "false_shareable": "误判可共用",
    "false_unshareable": "误判不可共用",
    "no_judgment": "没给出判断",
}
DECISION_RULE = "两种办法按同一批配对比较：误判总数较少者用于下一批；并列时误判可共用较少者优先；仍并列维持近邻分族。"


def pair_key(a, b):
    # 配对不区分先后，两班乱序上报也指向同一条。
    return tuple(sorted((a, b)))


def lock_judgments(pairs, rows_by_id, excluded_ids):
    """盲拼前锁定两种办法对同一批配对的同族判断。

    留验样片不参与拟合、没有族属，涉及它的配对两种办法都记为没给出判断。
    """
    locked = []
    for a, b in pairs:
        locked.append({
            "a": a,
            "b": b,
            "spectral": _judge(rows_by_id, excluded_ids, a, b, "family"),
            "kmeans": _judge(rows_by_id, excluded_ids, a, b, "baseline_family"),
        })
    return locked


def _judge(rows_by_id, excluded_ids, a, b, key):
    if a in excluded_ids or b in excluded_ids:
        return None
    return "same" if rows_by_id[a][key] == rows_by_id[b][key] else "different"


def reconcile(locked, actual):
    """实拼对账：误判可共用、误判不可共用和没给出判断分开计，并决出下一批办法。"""
    stats = {method: {category: 0 for category in CATEGORIES} for method in METHODS}
    details = []
    for pair in locked:
        shareable = actual[pair_key(pair["a"], pair["b"])]
        detail = {"a": pair["a"], "b": pair["b"], "shareable": shareable}
        for method in METHODS:
            judgment = pair[method]
            if judgment is None:
                category = "no_judgment"
            elif judgment == "same":
                category = "correct" if shareable else "false_shareable"
            else:
                category = "correct" if not shareable else "false_unshareable"
            stats[method][category] += 1
            detail[method] = category
        details.append(detail)
    methods = {}
    for method in METHODS:
        counts = stats[method]
        methods[method] = {
            "label": METHOD_LABELS[method],
            "misjudgments": counts["false_shareable"] + counts["false_unshareable"],
            **counts,
        }
    winner = min(
        METHODS,
        key=lambda method: (methods[method]["misjudgments"], methods[method]["false_shareable"], METHODS.index(method)),
    )
    return {
        "pairs_total": len(locked),
        "category_labels": CATEGORY_LABELS,
        "methods": methods,
        "next_batch_method": winner,
        "next_batch_label": METHOD_LABELS[winner],
        "rule": DECISION_RULE,
        "pairs": details,
    }
