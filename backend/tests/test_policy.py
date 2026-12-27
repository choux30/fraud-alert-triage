import json
import pytest
import numpy as np
from app.core.models import load,predict
from app.core.features import backfill,compute_features
from app.core.policy import Policy,select,hits
from app.core.reasons import reasons,contributions
from pathlib import Path
from test_leakage import stream

ROOT=Path(__file__).parents[2]/'artifacts'

@pytest.mark.parametrize('budget',[1,50,100,150,200,500])
def test_budget(budget):
    x=np.linspace(.1,.9,321)
    pick=select(x,x,x<.12,1,Policy(budget))
    k=min(budget,len(x))
    assert len(set(pick.ids))==len(pick.ids)==k
    assert pick.sources.count('exploration')==int(.05*k+.5)
    assert pick.threshold==x[pick.ids[k-int(.05*k+.5)-1]] and sum(pick.sources.count(s) for s in ['model','rule','both','exploration'])==k

@pytest.mark.parametrize('v',['v1','v2'])
def test_model(v,tmp_path):
    model=load(ROOT,v)
    x=stream[11]._replace(cents=12000)
    f=compute_features(x,stream)
    single=predict(model,[f.numeric()])[0]
    for events in (stream[:11]+[x],stream+[x],stream[::-1]+[x],stream+[x,stream[-1]._replace(cents=700000)]):
        assert predict(model,backfill(events))[events.index(x)]==pytest.approx(single)
    rr=reasons(x,f,hits(x,f),contributions(model,np.array([f.numeric()]))[0])
    assert len(rr)==3 and rr[0]['impact']>=rr[1]['impact']>=rr[2]['impact']
    assert all('fraud detected' not in r['text'].lower() for r in rr)
    data=json.loads((ROOT/f'{v}.json').read_bytes())
    data['model']['base']+=1
    (tmp_path/f'{v}.json').write_text(json.dumps(data))
    with pytest.raises(ValueError):load(tmp_path,v)
