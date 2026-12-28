"""Cloud-only privacy filter; unknown provenance never permits row-level export."""
from provenance import known_synthetic
from inference_engine import COUNTRIES

def prepare(data):
    if known_synthetic(data['sha256']):
        data['filename']='CyberEmpath synthetic fixture.csv'
        return data
    data['filename']='Uploaded dataset '+data['sha256'][:12]+'.csv'
    data['export']=None
    m=data.get('ml',{})
    m['plot']=[]; m['bounds']=[]; m['synthetic']=False
    if m.get('unusual') is not None and min(m['unusual'],data['count']-m['unusual'])<5:
        m['unusual']=None
    # Merge allowlisted labels and suppress small cells before persistence.
    cells={}
    for g in data.get('demographics',[]):
        nat=COUNTRIES.get(g['nationality'].casefold(),'Other / unrecognized')
        key=(nat,g['age'])
        dest=cells.setdefault(key,dict(nationality=nat,age=g['age'],count=0,sums=[0.0]*6))
        dest['count']+=g['count']
        for i,v in enumerate(g['sums']): dest['sums'][i]+=v
    data['demographics']=[g for g in cells.values() if g['count']>=5]
    data['suppressed']=data['count']-sum(g['count'] for g in data['demographics'])
    return data
