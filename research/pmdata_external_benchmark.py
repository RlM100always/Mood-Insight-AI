"""Non-commercial external research benchmark on published PMData.
No raw data, individual predictions, or fitted parameters are published.
The Australian thesis training and production model gates are unchanged.
"""
import argparse, hashlib, io, json, re, subprocess, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import requests
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, confusion_matrix

SOURCE="https://datasets.simula.no/pmdata/"
ARCHIVE="https://datasets.simula.no/downloads/pmdata.zip"
MIRROR="https://huggingface.co/datasets/aai530-group6/pmdata/resolve/2c97bcd6713edd075e1d88fa8401ca0b881c9464/"
FILES=("pmsys/wellness.csv","fitbit/moderately_active_minutes.json","fitbit/very_active_minutes.json")
FEATURES=["mood","sleep_hours","exercise_min","stress","weekday"]
LABELS=[1,2,3,4,5]

def fetch_files():
    wanted=[f"p{i:02d}/{f}" for i in range(1,17) for f in FILES]
    # Select only wellness and daily activity files, avoiding the full 1.4 GB archive.
    try:
        from remotezip import RemoteZip
        with RemoteZip(ARCHIVE, timeout=20) as z:
            names=z.namelist()
            files={}
            for key in wanted:
                hits=[n for n in names if n==key or n.endswith("/"+key)]
                if len(hits)>1: raise ValueError("Ambiguous archive member")
                if hits: files[key]=z.read(hits[0])
            if sum(k.endswith("wellness.csv") for k in files)<10: raise ValueError("Incomplete official archive")
            return files,ARCHIVE
    except Exception as exc:
        print("Selective official archive access unavailable:",type(exc).__name__,flush=True)
    def fetch(key):
        response=requests.get(MIRROR+key,timeout=(15,45))
        if response.status_code==404: return key,None
        response.raise_for_status()
        if len(response.content)>5_000_000: raise ValueError("Unexpectedly large member")
        return key,response.content
    with ThreadPoolExecutor(max_workers=8) as pool:
        files={k:v for k,v in pool.map(fetch,wanted) if v is not None}
    if sum(k.endswith("wellness.csv") for k in files)<10:
        raise ValueError("Insufficient published wellness files")
    return files,MIRROR

def activity(raw):
    if raw is None: return pd.Series(dtype=float)
    rows=json.loads(raw)
    if not isinstance(rows,list): raise ValueError("Unrecognised Fitbit format")
    df=pd.DataFrame(rows)
    day=pd.to_datetime(df["dateTime"],errors="coerce").dt.strftime("%Y-%m-%d")
    val=pd.to_numeric(df["value"],errors="coerce")
    out=pd.DataFrame({"day":day,"minutes":val}).dropna()
    # Conflicting repeated day measurements are not silently combined.
    out=out[~out.duplicated("day",keep=False)]
    return out.set_index("day")["minutes"]

def prepare(files):
    records=[]; raw_count=0; invalid=0; duplicate=0
    for i in range(1,17):
        person=f"p{i:02d}"
        data=files.get(person+"/"+FILES[0])
        if data is None: continue
        df=pd.read_csv(io.BytesIO(data))
        raw_count+=len(df)
        df["day"]=df.effective_time_frame.astype(str).str.extract(r"^(\d{4}-\d{2}-\d{2})")[0]
        df["mood"]=pd.to_numeric(df.mood,errors="coerce")
        df["stress"]=pd.to_numeric(df.stress,errors="coerce")
        df["sleep_hours"]=pd.to_numeric(df.sleep_duration_h,errors="coerce")
        good=df.day.notna() & df.mood.isin(LABELS)
        invalid+=int((~good).sum()); df=df[good].copy()
        df=df.sort_values("effective_time_frame")
        duplicate+=int(df.duplicated("day",keep="last").sum())
        df=df.drop_duplicates("day",keep="last")
        # Fitbit minutes of moderate + vigorous activity are a proxy, not self-reported exercise.
        mod=activity(files.get(person+"/"+FILES[1])); vig=activity(files.get(person+"/"+FILES[2]))
        df["exercise_min"]=df.day.map(mod)+df.day.map(vig)
        df["exercise_min"]=df.exercise_min.where(df.exercise_min.between(0,600)&(df.exercise_min%1==0))
        df["sleep_hours"]=df.sleep_hours.where(df.sleep_hours.between(0,24))
        # PMSys 1=highly stressed, 5=very relaxed; app 5=high stress.
        df["stress"]=6-df.stress.where(df.stress.isin(LABELS))
        df["participant"]=person
        df["weekday"]=pd.to_datetime(df.day).dt.dayofweek.add(1).mod(7)
        records.append(df[["participant","day",*FEATURES]])
    allrows=pd.concat(records,ignore_index=True).sort_values(["participant","day"])
    allrows["target"]=allrows.groupby("participant").mood.shift(-1)
    next_day=allrows.groupby("participant").day.shift(-1)
    gap=(pd.to_datetime(next_day)-pd.to_datetime(allrows.day)).dt.days
    pairs=allrows[gap.eq(1)].dropna(subset=FEATURES+["target"]).copy()
    pairs["target"]=pairs.target.astype(int)
    if len(pairs)<100 or pairs.participant.nunique()<5: raise ValueError("Too few observed consecutive-day pairs")
    return allrows,pairs,dict(raw_wellness_rows=raw_count,invalid_mood_or_date_rows=invalid,duplicate_day_rows=duplicate,
        unique_mood_days=len(allrows),participants_with_mood=int(allrows.participant.nunique()),
        complete_consecutive_pairs=len(pairs),participants_with_pairs=int(pairs.participant.nunique()),
        target_class_counts={str(k):int(v) for k,v in pairs.target.value_counts().sort_index().items()})

def metrics(y,p):
    return dict(accuracy=float(accuracy_score(y,p)),macro_f1=float(f1_score(y,p,labels=LABELS,average="macro",zero_division=0)),
                mae=float(mean_absolute_error(y,p)),confusion_matrix=confusion_matrix(y,p,labels=LABELS).tolist())

def pooled(pairs):
    models={
        "Logistic regression":make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,random_state=42)),
        "Decision tree":DecisionTreeClassifier(max_depth=4,min_samples_leaf=8,random_state=42),
        "Random forest":RandomForestClassifier(n_estimators=150,max_depth=6,min_samples_leaf=5,random_state=42,n_jobs=2),
        "MLP":make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(16,),max_iter=500,random_state=42,alpha=.1)),
    }
    X=pairs[FEATURES]; y=pairs.target.to_numpy(); groups=pairs.participant.to_numpy()
    logo=list(LeaveOneGroupOut().split(X,y,groups))
    temporal=[]
    for _,g in pairs.reset_index(drop=True).groupby("participant"):
        idx=g.index.to_numpy(); cut=int(.8*len(idx))
        if cut>=5 and len(idx)-cut>=1: temporal.append((idx[:cut],idx[cut:]))
    folds={"leave_one_participant_out":logo,"within_participant_chronological_80_20":[(np.concatenate([a for a,b in temporal]),np.concatenate([b for a,b in temporal]))]}
    results={}
    for name,splits in folds.items():
        actual=[]; preds={n:[] for n in [*models,"Majority baseline","Previous mood baseline"]}
        for tr,te in splits:
            if len(np.unique(y[tr]))<2: raise ValueError("Training class variation insufficient")
            actual.extend(y[te])
            preds["Majority baseline"].extend([int(pd.Series(y[tr]).mode().iloc[0])]*len(te))
            preds["Previous mood baseline"].extend(X.iloc[te].mood.astype(int).tolist())
            for label,model in models.items():
                preds[label].extend(clone(model).fit(X.iloc[tr],y[tr]).predict(X.iloc[te]))
        results[name]={"test_pairs":len(actual),"folds":len(splits),"metrics":{n:metrics(actual,p) for n,p in preds.items()}}
    return results

def app_evaluation(allrows, tmp):
    # Invoke the exact TypeScript module used by the native app, not a replacement implementation.
    users=[]
    for _,g in allrows.groupby("participant"):
        rows=[]
        for _,r in g.iterrows():
            fields={}
            for col,flag in [("sleep_hours","sleep_recorded"),("exercise_min","exercise_recorded"),("stress","stress_recorded")]:
                fields[col]=float(r[col]) if pd.notna(r[col]) else 0
                fields[flag]=int(pd.notna(r[col]))
            rows.append({"day":r.day,"mood":int(r.mood),**fields})
        users.append(rows)
    input_path=tmp/"app-input.json"
    input_path.write_text(json.dumps(users))
    p=subprocess.run(["node","--experimental-strip-types","research/pmdata_app_eval.mjs",str(input_path)],capture_output=True,text=True,check=True)
    return json.loads(p.stdout)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    files,download=fetch_files()
    rows,pairs,counts=prepare(files)
    with tempfile.TemporaryDirectory() as t:
        report={"source":"PMData (Thambawita et al., 2020)","doi":"10.1145/3339825.3394926","source_url":SOURCE,
          "license":"CC BY-NC 4.0 (research and teaching only)","download_source":download,
          "dataset_is_real":True,"australian_sample":False,"research_only":True,"not_for_production":True,
          "downloaded_files":len(files),"input_manifest_sha256":hashlib.sha256("".join(k+hashlib.sha256(v).hexdigest() for k,v in sorted(files.items())).encode()).hexdigest(),
          "counts":counts,"pooled_research":pooled(pairs),"actual_app_model":app_evaluation(rows,Path(t)),
          "limitations":["External sports-logging cohort; not Australian or clinical validation.","Fitbit moderate plus vigorous minutes proxy for movement, not self-reported exercise.","Recorded date prefix used; same-day activity may be observed after wellness submission, so forecasts are interpreted as end-of-day.","PMSys stress reversed to app orientation. Invalid values and incomplete predictor days excluded. Latest report retained for duplicate calendar days.","Small sample and fixed exploratory models; no population generalisation, clinical or recommendation effectiveness claim.","No raw participant records or fitted parameters published. No data inserted into production user vault."]}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__": main()
