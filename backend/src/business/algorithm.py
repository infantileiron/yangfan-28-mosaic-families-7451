from .families import classify, describe_families
from .graph import build_affinity, normalized_cut
from .swatches import prepare_swatches


def analyze(rows, parameter, held=frozenset()):
    swatches, features, family_count, excluded = prepare_swatches(rows, parameter, held)
    graph, weights, bandwidth = build_affinity(features)
    assigned, baseline = classify(graph, features, family_count)
    output = describe_families(swatches, weights, assigned, baseline)
    needs_check = sum(row["decision"] == "返台对照" for row in output)
    return {
        "summary": f"{len(output)} 块拼样归入 {family_count} 个夹具族，{needs_check} 块安排返台对照。",
        "rows": output,
        "excluded": [
            {
                "sample_id": row["sample_id"],
                "source_tray": row["source_tray"],
                "side_mm": int(row["side_mm"]),
                "reason": "留验托盘样片，换托盘复测的各次测量也均不参与拟合。",
            }
            for row in excluded
        ],
        "metrics": [
            {"label": "拼样节点", "value": len(output)},
            {"label": "无向相似边", "value": graph.nnz // 2},
            {"label": "核带宽", "value": round(bandwidth, 6)},
            {"label": "谱分族归一化割", "value": round(normalized_cut(weights, assigned), 6)},
            {"label": "质心分组归一化割", "value": round(normalized_cut(weights, baseline), 6)},
            {"label": "返台对照数", "value": needs_check},
            {"label": "留验排除样片", "value": len(excluded)},
        ],
        "notes": [
            "源托盘和拼样号只用于交接和稳定编号，聚类只使用实测响应。",
            "归一化割衡量同一近邻图被跨族边切断的相对权重，数值较小表明局部相似关系保留较多。",
            "代表样以族内加权相似度与族内边占比的乘积排名。族内边占比低于 0.96 的样片返台对照。",
            "留验托盘的样片不参与近邻图构造和质心拟合；涉及它的配对在盲拼对账中记为没给出判断。",
        ],
    }
