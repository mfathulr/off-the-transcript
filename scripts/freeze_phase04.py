from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import joblib
import numpy as np

from src.phase04.experiment import (_select, apply_calibrator, calibration_cv, crossfit_probability,
                                    fit_calibrator, load_plan, make_model, parameters_for, tune,
                                    ProbabilityPipeline)
from src.phase04.reporting import validate_manifest, write_json, write_manifest
from src.v2.artifacts import file_hash


def freeze(root: Path):
    config,lock,X,y,registry,phase02=load_plan(root)
    directory=root/"experiments/v2"/config["experiment_id"]
    validate_manifest(root,directory)
    ids=np.arange(len(y))
    selections=[]
    oof_by_family={}
    for candidate in config["candidates"]:
        family=candidate["family"]
        selected,search=tune(config,phase02,candidate,X,y,ids,seed=config["seeds"]["inner"])
        oof,crossfit=crossfit_probability(config,phase02,candidate,X,y,ids,config["seeds"]["calibration_crossfit"])
        method,methods=calibration_cv(config,y,oof,config["seeds"]["calibration_method"])
        oof_by_family[family]=oof
        selections.append({"family":family,"representation":candidate["representation"],
                           "selected_hyperparameter":selected,"hyperparameter_search":search,
                           "calibration_crossfit_parameter_indices":[x["parameter_index"] for x in crossfit],
                           "selected_method":method["method"],"calibration_cv":methods})
        print(f"full-development selection: {family} / {method['method']}",flush=True)
    rows=[{"family":s["family"],**next(m for m in s["calibration_cv"] if m["method"]==s["selected_method"])}
          for s in selections]
    selected=_select(rows,config,"candidate")
    family=selected["family"]
    entry=next(s for s in selections if s["family"]==family)
    candidate=next(c for c in config["candidates"] if c["family"]==family)
    model=make_model(candidate,entry["selected_hyperparameter"]["parameters"],config["seeds"]["estimator"])
    start=time.perf_counter()
    model.fit(X,y)
    calibrator=fit_calibrator(selected["method"],oof_by_family[family],y)
    pipeline=ProbabilityPipeline(model,selected["method"],calibrator)
    fit_seconds=time.perf_counter()-start
    probe=pipeline.predict_proba(X.iloc[:25])
    model_check=make_model(candidate,entry["selected_hyperparameter"]["parameters"],config["seeds"]["estimator"])
    model_check.fit(X,y)
    calibrator_check=fit_calibrator(selected["method"],oof_by_family[family],y)
    if not np.allclose(probe,ProbabilityPipeline(model_check,selected["method"],calibrator_check).predict_proba(X.iloc[:25]),rtol=0,atol=1e-12):
        raise ValueError("Final procedure was not deterministic on probe rows")
    out=directory/"final_pipeline.joblib"
    joblib.dump(pipeline,out,compress=3)
    loaded=joblib.load(out)
    if not np.allclose(probe,loaded.predict_proba(X.iloc[:25]),rtol=0,atol=1e-12):
        raise ValueError("Saved pipeline prediction mismatch")
    start=time.perf_counter()
    for _ in range(10): loaded.predict_proba(X.iloc[:1000])
    inference_seconds_per_1000=(time.perf_counter()-start)/10
    final={"status":"frozen exploratory research procedure","selection_rule":config["selection"],
           "selected_family":family,"selected_representation":candidate["representation"],
           "selected_method":selected["method"],"selected_parameters":entry["selected_hyperparameter"]["parameters"],
           "full_development_selection":selections,"training_rows":len(y),"positive_n":int(y.sum()),
           "development_sha256":config["development_sha256"],"config_sha256":lock["config_sha256"],
           "split_registry_identity":registry["identity"],"pipeline_sha256":file_hash(out),
           "crossfit_probability_sha256":hashlib.sha256(oof_by_family[family].tobytes()).hexdigest(),
           "probe_probability_sha256":hashlib.sha256(probe.tobytes()).hexdigest(),
           "final_fit_seconds":fit_seconds,"inference_seconds_per_1000_mean":inference_seconds_per_1000,
           "holdout_evaluated":False,
           "limitation":"Selected after Phase 02–04 adaptation on one development dataset; no independent or clinical validation."}
    write_json(directory/"final_config.json",final)
    write_manifest(root,directory,config,lock,registry)
    validate_manifest(root,directory)
    print(f"Frozen {family} / {selected['method']}; artifact validated",flush=True)
    return final


if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--root",type=Path,default=Path.cwd())
    args=parser.parse_args(); freeze(args.root.resolve())
