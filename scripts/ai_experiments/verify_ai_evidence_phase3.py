#!/usr/bin/env python3
"""Đối chiếu số liệu AI Phase 3 với raw JSON + SHA weights (FR-P3-02).

Kiểm tra:
1. Holdout 47 ảnh: ONNX/PT eval mới (2026-12-22) khớp số công bố và SHA weights trong MANIFEST.
2. Multiseed: đọc per-seed raw JSON trong multiseed_summary.json, tự tính mean/std (sample, ddof=1)
   và so khớp aggregate_mean_std; seed_42-onnx phải trùng khít holdout re-run.
3. Provenance training_metrics.json: model = base yolov8n.pt (không phải production).
4. Ghi chú các số val/day/night cũ thuộc split leaky -> KHÔNG reportable.

Exit 0 nếu mọi check khớp; 1 nếu lệch.
"""

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]
for p in (str(PROJECT_ROOT), str(SCRIPT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from ai_service.console_encoding import configure_console_encoding
except ImportError:
    configure_console_encoding = lambda: None
configure_console_encoding()

RES = SCRIPT_DIR / "results" / "phase3"
MS = PROJECT_ROOT / "runs" / "eval_multiseed"

EXPECT = {
    "onnx": {"precision": 1.0, "recall": 0.9361702127659575, "map50": 0.935, "map50_95": 0.7646164902837517, "sha": "9a0b63dbb1978b52c6b7dbeebd46e2f53e985099c7b1306efb25ba6a4ae598f5"},
    "pt": {"precision": 1.0, "recall": 0.8936170212765957, "map50": 0.895, "map50_95": 0.7138186818463559, "sha": "ae2a7dfb608385d8bafbbf094266d2235988ff292cf450495a781ea4f2dea5c7"},
}


def close(a, b, tol=1e-9):
    return abs(float(a) - float(b)) <= tol


def main():
    out = {"generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"), "checks": {}, "ok": True}

    # 1) holdout re-run
    hold = {}
    for kind, fn in (("onnx", "holdout_best_hue_gate_onnx.json"), ("pt", "holdout_best_hue_gate_pt.json")):
        p = RES / fn
        j = json.loads(p.read_text(encoding="utf-8"))
        exp = EXPECT[kind]
        ok = all(close(j["metrics"][k], exp[k]) for k in ("precision", "recall", "map50", "map50_95")) and j["weights_sha256"] == exp["sha"]
        hold[kind] = {
            "raw_json": p.relative_to(PROJECT_ROOT).as_posix(),
            "weights": j["weights"],
            "weights_sha256": j["weights_sha256"],
            "timestamp": j["timestamp"],
            "samples": j["samples"]["images"],
            "metrics": j["metrics"],
            "match_expected": ok,
        }
        out["checks"]["holdout_" + kind] = ok
        out["ok"] = out["ok"] and ok
        print(f"[holdout {kind}] mAP50={j['metrics']['map50']*100:.2f}% recall={j['metrics']['recall']*100:.2f}% P={j['metrics']['precision']*100:.2f}% sha={j['weights_sha256'][:16]}… match={ok}")
    out["holdout"] = hold

    # 2) multiseed
    ms = json.loads((MS / "multiseed_summary.json").read_text(encoding="utf-8"))
    seeds = ms["seeds"]
    per = ms["per_seed_metrics"]
    agg = ms["aggregate_mean_std"]["onnx"]["night_holdout"]
    ms_out = {"source": "runs/eval_multiseed/multiseed_summary.json", "seeds": seeds, "metrics": {}}
    for metric in ("precision", "recall", "map50", "map50_95"):
        vals = [per[f"seed_{s}"]["onnx"]["night_holdout"][metric] for s in seeds]
        mean = statistics.mean(vals)
        std = statistics.stdev(vals)  # sample stdev ddof=1
        ok = close(mean, agg[metric]["mean"], 5e-4) and close(std, agg[metric]["std"], 5e-4)
        ms_out["metrics"][metric] = {"values": vals, "mean": mean, "std_sample_ddof1": std, "summary_mean": agg[metric]["mean"], "summary_std": agg[metric]["std"], "match": ok}
        out["checks"]["multiseed_" + metric] = ok
        out["ok"] = out["ok"] and ok
        print(f"[multiseed {metric}] values={[round(v*100,2) for v in vals]} mean={mean*100:.2f}% std(ddof=1)={std*100:.2f}% summary=({agg[metric]['mean']*100:.2f}±{agg[metric]['std']*100:.2f}) match={ok}")
    seed42 = per["seed_42"]["onnx"]["night_holdout"]
    h = hold["onnx"]["metrics"]
    seed42_match = all(close(seed42[k], h[k]) for k in ("precision", "recall", "map50", "map50_95"))
    ms_out["seed42_equals_holdout_rerun"] = seed42_match
    ms_out["formula"] = "mean = arithmetic mean over 3 seed (42,123,2026); std = sample standard deviation (ddof=1, n-1)"
    out["checks"]["seed42_equals_holdout_rerun"] = seed42_match
    out["ok"] = out["ok"] and seed42_match
    # Đối chiếu từng raw JSON per-seed với summary (không chỉ tin summary)
    raw_seed = {}
    for s in seeds:
        rp = MS / f"seed{s}_onnx_night_holdout.json"
        rj = json.loads(rp.read_text(encoding="utf-8"))
        ok = all(close(rj["metrics"][k], per[f"seed_{s}"]["onnx"]["night_holdout"][k]) for k in ("precision", "recall", "map50", "map50_95"))
        raw_seed[str(s)] = {"raw_json": f"runs/eval_multiseed/{rp.name}", "weights_sha256": rj.get("weights_sha256"), "metrics": rj["metrics"], "matches_summary": ok}
        out["checks"][f"raw_seed_{s}_matches_summary"] = ok
        out["ok"] = out["ok"] and ok
    ms_out["raw_per_seed"] = raw_seed
    out["multiseed"] = ms_out

    # 3) provenance
    tm = json.loads((PROJECT_ROOT / "ai_service" / "weights" / "training_metrics.json").read_text(encoding="utf-8"))
    hm = json.loads((PROJECT_ROOT / "ai_service" / "weights" / "hue_gate_training_metrics.json").read_text(encoding="utf-8"))
    out["provenance"] = {
        "training_metrics": {"model": tm.get("model"), "epochs": tm.get("epochs"), "map50": tm.get("map50"), "role": "BASE yolov8n (train_yolo.py, vietnam_plates) — KHÔNG phải production; train_yolo.py ghi field 'model' = base weights truyền vào (--model)."},
        "hue_gate_training_metrics": {"model": hm.get("model"), "epochs": hm.get("epochs"), "map50": hm.get("map50"), "role": "v3 seed_42 — val trong train-run (split cũ, đã dùng chọn model/epoch) => KHÔNG phải generalization."},
    }
    prov_ok = str(tm.get("model", "")).endswith("yolov8n.pt") and str(hm.get("model", "")).endswith("best_hue_gate.pt")
    out["checks"]["provenance"] = prov_ok
    out["ok"] = out["ok"] and prov_ok
    print(f"[provenance] training_metrics.model={tm.get('model')} (base, not production); hue_gate.model={hm.get('model')}")

    # 4) legacy val/day numbers now invalid
    out["leaky_legacy_metrics_not_reportable"] = {
        "night_val_mean_map50": agg["night_val"]["map50"]["mean"] if "night_val" in agg else None,
        "note": "night_val/day_val trong multiseed_summary.json được đo trên split CŨ có rò rỉ group/dHash (xem data_leakage_audit_before.json) → KHÔNG dùng làm số tổng quát hóa.",
    }

    out_path = RES / "evidence_summary.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[wrote] {out_path.relative_to(PROJECT_ROOT)}")
    print("VERDICT:", "PASS" if out["ok"] else "FAIL")
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
