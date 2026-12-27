"""Rebuild evidence in a separate output directory by default."""
import os,sys,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
os.environ["OMP_NUM_THREADS"]="2"
os.environ["OPENBLAS_NUM_THREADS"]="1"
import numpy as np
from app.core.generator import generate
from app.core.features import backfill
from app.core.leaky_features import contaminate
from app.core.models import fit,sign,predict

def train(seed,out,cache=None):
    out.mkdir(parents=True,exist_ok=True)
    a,t,y=generate(seed)
    if cache:
        with np.load(cache) as f:X,L=f["X"],f["L"]
    else:
        X=backfill(t)
        L=contaminate(t,X)
    train_end=sum(x.day<=90 for x in t)
    labels=np.array([e.fraud for e in y[:train_end]])
    models={v:fit(X[:train_end],labels,v) for v in ('v1','v2')}
    sign(models,out)
    leaky=fit(L[:train_end],labels,'v1')
    scores={v:predict(m,X) for v,m in models.items()}
    scores['leaky']=predict(leaky,L)
    return a,t,y,X,models,scores
