"""
anomaly_detector.py
--------------------
Turns real, live-collected activity (from real_log_collector.py) into
numeric features and scores them with an IsolationForest, an unsupervised
model well suited to "find the statistically weird stuff" without needing
labeled attack data - which matters here since this is real activity from
your own machine, not synthetic attack scenarios with known answers.

This stage is classical ML (not an LLM) - fast, cheap, and runs over every
collected entry. Its job is to cut down to a short list of the entries most
worth a closer look, which is what gets handed to the agent pipeline.
"""

from collections import Counter

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import LabelEncoder

from real_log_collector import asset_criticality

CRITICALITY_WEIGHT = {"critical": 4, "high": 3, "medium": 2, "low": 1}


def _engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    process_counts = Counter(df["process"])
    dst_counts = Counter(df["dst_ip"])
    df["process_freq"] = df["process"].map(process_counts)
    df["dst_ip_freq"] = df["dst_ip"].map(dst_counts)

    df["is_external"] = (~df["is_private_remote"]).astype(int)
    df["is_elevated_user_int"] = df["is_elevated_user"].astype(int)
    df["criticality_score"] = df["host"].map(asset_criticality).map(CRITICALITY_WEIGHT).fillna(1)

    le_event = LabelEncoder()
    df["event_type_enc"] = le_event.fit_transform(df["event_type"])

    df["distinct_remote_ips"] = df.get("distinct_remote_ips", 0)

    feature_cols = [
        "process_freq",
        "dst_ip_freq",
        "is_external",
        "is_elevated_user_int",
        "criticality_score",
        "event_type_enc",
        "distinct_remote_ips",
    ]
    return df, feature_cols


def detect_anomalies(logs: list[dict], contamination: float = 0.08, top_n: int = 8, seed: int = 7):
    """
    Runs IsolationForest over the real collected entries and returns the
    top_n most anomalous ones, enriched with an `anomaly_score` (higher =
    more anomalous) and sorted worst-first.
    """
    df = pd.DataFrame(logs)
    if df.empty:
        return [], df

    df, feature_cols = _engineer_features(df)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=seed,
    )
    model.fit(df[feature_cols])

    raw_scores = -model.decision_function(df[feature_cols])
    df["anomaly_score"] = (raw_scores - raw_scores.min()) / (raw_scores.max() - raw_scores.min() + 1e-9)

    ranked = df.sort_values("anomaly_score", ascending=False)
    top = ranked.head(top_n)

    # Group by process so multiple connections from the same process collapse
    # into ONE incident instead of duplicate alerts.
    incidents = []
    seen_keys = set()
    for _, row in top.iterrows():
        key = (row["process"], row["dst_ip"], row["event_type"])
        if key in seen_keys:
            continue
        seen_keys.add(key)

        cluster = df[(df["process"] == row["process"]) & (df["host"] == row["host"])]
        incidents.append({
            "incident_id": row["log_id"],
            "representative_log": row.to_dict(),
            "related_log_count": int(len(cluster)),
            "anomaly_score": round(float(row["anomaly_score"]), 3),
            "host": row["host"],
            "host_criticality": asset_criticality(row["host"]),
            "src_ip": row["dst_ip"],  # the remote/other party is what matters for review
        })

    return incidents, df


if __name__ == "__main__":
    from real_log_collector import collect_real_logs

    logs = collect_real_logs(max_total=150)
    incidents, _ = detect_anomalies(logs)
    for inc in incidents:
        log = inc["representative_log"]
        print(f"[{inc['anomaly_score']:.3f}] process={log['process']} dst={log['dst_ip']} "
              f"related_logs={inc['related_log_count']}")
