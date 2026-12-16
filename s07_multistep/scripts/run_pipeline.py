#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""多步骤流水线：load → profile → clean → analyze → visualize → report。

用法:
    python3 run_pipeline.py --input data.csv --spec work/spec.json --out-dir out --state work/state.json [--resume]
"""
import argparse
import json
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline_lib as lib  # noqa: E402


STEP_NAMES = ["load", "profile", "clean", "analyze", "visualize", "report"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=None)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    spec = json.load(open(args.spec, encoding="utf-8-sig"))
    out_dir = args.out_dir
    os.makedirs(out_dir, exist_ok=True)
    state = {"steps": {}, "rows": {}, "unresolved": []}
    if args.resume and os.path.exists(args.state):
        state = json.load(open(args.state, encoding="utf-8-sig"))
    state.setdefault("steps", {})

    def run(name, fn):
        rec = state["steps"].get(name) or {}
        if args.resume and rec.get("status") == "success":
            print("[skip]", name)
            return True, rec
        t0 = time.time()
        try:
            ok, outputs, err = fn()
            rec = {"name": name, "status": "success" if ok else "partial",
                   "seconds": round(time.time() - t0, 2), "outputs": outputs, "error": err}
            state["steps"][name] = rec
            print("[ok]" if ok else "[partial]", name, rec["seconds"])
            return True, rec
        except Exception as e:
            rec = {"name": name, "status": "failed", "seconds": round(time.time() - t0, 2),
                   "outputs": [], "error": str(e)[:200]}
            state["steps"][name] = rec
            print("[fail]", name, str(e)[:140])
            return False, rec

    data_path = args.input or spec.get("data")
    holder = {}

    def do_load():
        df, meta = lib.step_load(data_path)
        holder["df"] = df
        state["rows"]["input"] = meta["rows"]
        return True, ["loaded.csv"], ""

    ok, _ = run("load", do_load)
    if not ok:
        _save(args.state, state)
        print(json.dumps({"status": "failed", "reason": "load 失败"}, ensure_ascii=False))
        return 1
    if "df" not in holder:
        holder["df"] = lib.norm_columns(lib.read_table(data_path))

    def do_profile():
        prof = lib.step_profile(holder["df"])
        json.dump(prof, open(os.path.join(out_dir, "profile.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        return True, ["profile.json"], ""

    run("profile", do_profile)

    def do_clean():
        cleaned, log = lib.step_clean(holder["df"], spec)
        holder["clean"] = cleaned
        cleaned.to_csv(os.path.join(out_dir, "cleaned.csv"), index=False, encoding="utf-8-sig")
        json.dump(log, open(os.path.join(out_dir, "clean_log.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        state["rows"]["output"] = int(len(cleaned))
        return True, ["cleaned.csv", "clean_log.json"], ""

    ok, _ = run("clean", do_clean)
    if "clean" not in holder:
        holder["clean"] = holder["df"]

    def do_analyze():
        an = lib.step_analyze(holder["clean"], spec)
        json.dump(an, open(os.path.join(out_dir, "analysis.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        state["analysis"] = an
        return True, ["analysis.json"], ""

    run("analyze", do_analyze)

    def do_viz():
        path, err = lib.step_chart(holder["clean"], spec, os.path.join(out_dir, "chart.svg"))
        if path:
            return True, ["chart.svg"], ""
        state["unresolved"].append({"step": "visualize", "issue": err, "why": "缺少可用数值列"})
        return False, [], err

    run("visualize", do_viz)

    def do_report():
        an = state.get("analysis") or lib.step_analyze(holder["clean"], spec)
        lib.step_report(state, an, state.get("rows", {}), os.path.join(out_dir, "report.md"))
        return True, ["report.md"], ""

    run("report", do_report)

    _save(args.state, state)
    statuses = [state["steps"].get(n, {}).get("status", "skipped") for n in STEP_NAMES]
    overall = "success" if all(s == "success" for s in statuses) else (
        "partial" if any(s in ("success", "partial") for s in statuses) else "failed")
    json.dump({"overall": overall, "states": statuses},
              open(os.path.join(out_dir, "pipeline_state.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"status": overall, "steps": dict(zip(STEP_NAMES, statuses))}, ensure_ascii=False))
    return 0 if overall != "failed" else 1


def _save(path, state):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    json.dump(state, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
