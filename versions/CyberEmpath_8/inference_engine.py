"""Local, aggregate-only exploratory inference; no automatic hypothesis selection."""
from itertools import combinations
from datetime import datetime, timezone
from math import isfinite, sqrt
from statistics import fmean
import warnings
import numpy as np
from scipy import stats
import pycountry
from scoring import DOMAINS, parse_responses, sha256
from provenance import known_synthetic

METHODS = {'pearson':'Pearson correlation (all 15 domain pairs)', 'spearman':'Spearman correlation (all 15 domain pairs)',
           'welch':'Welch independent-samples t-test', 'student':'Student independent-samples t-test',
           'mannwhitney':'Mann–Whitney U', 'anova':'One-way ANOVA', 'kruskal':'Kruskal–Wallis'}
NULLS = {'pearson':'Each population Pearson correlation is zero.', 'spearman':'Each population Spearman rank correlation is zero.', 'welch':'The two population domain means are equal.', 'student':'The two population domain means are equal.', 'mannwhitney':'The two distributions are equal (under the usual exchangeability assumptions).', 'anova':'All selected population domain means are equal.', 'kruskal':'All selected population distributions are equal (under the usual exchangeability assumptions).'}
SHORT = ['PVS','VC','PS','OR','IR','EC']
AGE = ['18–24','25–34','35–44','45–54','55–64','65+']
COUNTRIES = {v.casefold():v for c in pycountry.countries for v in (c.name, getattr(c,'official_name',c.name),getattr(c,'common_name',c.name))}
COUNTRIES.update({v.casefold():v for v in ('Indian','American','British','Canadian','Australian','Japanese','German','Chinese','French','Pakistani','Bangladeshi','Nepali','Sri Lankan','Afghan','Russian','Brazilian','Nigerian','South African','Emirati','Italian','Spanish','Korean','Mexican','Indonesian','Filipino','Malaysian','Singaporean','UK','USA','UAE')})
LIMITATIONS = ('Exploratory, two-sided tests; no causal, clinical, or cross-cultural validity claims. '
               'Independence, sampling, cultural orientation measurement and measurement invariance cannot be verified by this software. '
               'Nationality is not cultural orientation. Repeated runs are not jointly adjusted; define hypotheses and test families in the approved protocol before confirmatory analysis.')

def group_label(nationality, age, factor):
    if factor=='nationality': return COUNTRIES.get(nationality.casefold())
    if age is None or age<18: return None
    return AGE[0 if age<25 else 1 if age<35 else 2 if age<45 else 3 if age<55 else 4 if age<65 else 5]

def choices(data):
    # Use only already visible, allowlisted labels. Exact sample eligibility is checked on raw input.
    return {'nationality': sorted({COUNTRIES[g['nationality'].casefold()] for g in data.get('demographics',[]) if g['nationality'].casefold() in COUNTRIES}),
            'age': [a for a in AGE if any(g['age']==a for g in data.get('demographics',[]))]}

def finite(x):
    return float(x) if x is not None and isfinite(x) else None

def holm(rows, family_size=None):
    # Undefined planned tests remain in multiplicity denominator, conservatively.
    m=family_size if family_size is not None else len(rows)
    ordered=sorted((r for r in rows if r['p'] is not None),key=lambda r:r['p'])
    prev=0.0
    for i,r in enumerate(ordered):
        prev=max(prev,min(1.0,(m-i)*r['p'])); r['adjusted']=prev
    return rows

def row(label, statistic, p, effect, effect_label, ci=None):
    return dict(label=label, statistic=finite(statistic), p=finite(p), adjusted=None,
                effect=finite(effect), effect_label=effect_label, ci=[finite(v) for v in ci] if ci is not None else None)

def safe_p(fn,*args,**kwargs):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); return finite(fn(*args,**kwargs).pvalue)

def t_test(a,b,equal):
    na,nb=len(a),len(b); va,vb=np.var(a,ddof=1),np.var(b,ddof=1); diff=float(np.mean(a)-np.mean(b))
    pooled=((na-1)*va+(nb-1)*vb)/(na+nb-2)
    if equal: se2=pooled*(1/na+1/nb); df=na+nb-2
    else:
        se2=va/na+vb/nb; denom=(va/na)**2/(na-1)+(vb/nb)**2/(nb-1); df=se2**2/denom if denom>0 else None
    if not se2>0 or df is None: return row('',None,None,diff,'Mean difference (A − B)')
    se=sqrt(se2); t=diff/se; q=stats.t.ppf(.975,df)*se
    r=row('',t,2*stats.t.sf(abs(t),df),diff,'Mean difference (A − B)',[diff-q,diff+q]); r['df']=float(df)
    return r

def mw(a,b):
    if np.ptp(np.concatenate([a,b]))==0: return row('',None,None,0,'Rank-biserial (A − B)')
    u,p=stats.mannwhitneyu(a,b,alternative='two-sided',method='asymptotic')
    return row('',u,p,2*u/(len(a)*len(b))-1,'Rank-biserial (A − B)')

def run(raw,data,method,domain=None,factor=None,selected=()):
    if sha256(raw)!=data['sha256']: raise ValueError('CSV fingerprint does not match the active dataset. Select its exact original CSV.')
    if method not in METHODS: raise ValueError('Choose a supported statistical test.')
    dtype='Synthetic demo' if known_synthetic(data['sha256']) else data['dataset_type']
    if dtype not in ('Synthetic demo','Pilot','Main study'): raise ValueError('Unknown dataset classification.')
    if dtype!=data['dataset_type']: raise ValueError('Known synthetic fingerprint conflicts with the saved classification. Reimport as Synthetic demo.')
    demo=[]; responses=parse_responses(raw,demo)
    n=len(responses)
    if n!=data['count']: raise ValueError('Response count conflicts with saved snapshot. Reimport the original CSV.')
    if n<5: raise ValueError('At least five complete responses are required for inference.')
    x=np.array([[fmean(r[start+o] for start in range(0,42,7) for o in offsets) for _,offsets in DOMAINS] for r in responses],dtype=float)
    result=dict(method=method, title=METHODS[method],null=NULLS[method],dataset_type=dtype,digest=data['sha256'],created=datetime.now(timezone.utc).isoformat(timespec='seconds'),n=n,alpha=.05,rows=[],posthoc=[],groups=[],notes=[],domain=None,factor=None,used=n)
    if method in ('pearson','spearman'):
        result['notes']=['All 15 unique domain pairs form one Holm family. Pearson: linear association, approximate bivariate normality for inference; Spearman: monotonic association, asymptotic p-values (particularly uncertain in small samples). Independent responses required. Pearson 95% Fisher intervals are unadjusted; Spearman intervals are not calculated. No automatic linearity or outlier assessment.']
        for i,j in combinations(range(6),2):
            a,b=x[:,i],x[:,j]; label=f'{SHORT[i]} vs {SHORT[j]}'
            if np.ptp(a)==0 or np.ptp(b)==0: r=row(label,None,None,None,'r' if method=='pearson' else 'rho')
            else:
                s,p=(stats.pearsonr if method=='pearson' else stats.spearmanr)(a,b)
                ci=None
                if method=='pearson' and abs(s)<1:
                    z=np.arctanh(s); d=stats.norm.ppf(.975)/sqrt(n-3); ci=np.tanh([z-d,z+d])
                r=row(label,s,p,s,'r' if method=='pearson' else 'rho',ci)
            result['rows'].append(r)
        holm(result['rows']); return result
    if domain not in SHORT or factor not in ('nationality','age'): raise ValueError('Choose one outcome domain and a demographic factor.')
    if len(selected)!=len(set(selected)): raise ValueError('Choose distinct groups.')
    if method in ('welch','student','mannwhitney') and len(selected)!=2: raise ValueError('Select exactly two groups.')
    if method in ('anova','kruskal') and not 3<=len(selected)<=6: raise ValueError('Select three to six groups.')
    allowed=choices(data)[factor]
    if any(s not in allowed for s in selected): raise ValueError('Select only available demographic groups.')
    labels=[group_label(nat,age,factor) for nat,age in demo]; y=x[:,SHORT.index(domain)]
    arrays=[y[np.array([l==s for l in labels])] for s in selected]
    if any(len(a)<5 for a in arrays): raise ValueError('Every selected group must have at least five complete responses.')
    used=sum(map(len,arrays)); result.update(domain=domain,factor=factor,used=used)
    result['notes']=['Selected groups only; unknown, missing, under-18 age values (age comparisons) and unselected categories excluded. Group comparisons use one response-level domain mean per person, not individual items. Group membership is researcher-reported, not a cultural orientation score.',
                     'Shapiro–Wilk and median-centred Levene p-values are descriptive diagnostics (not automatic test selectors). Small samples have low power; examine distributions, outliers and independence manually. Confidence intervals are unadjusted. Mann–Whitney and Kruskal–Wallis test distributions/ranks, not necessarily medians.']
    for name,a in zip(selected,arrays):
        result['groups'].append(dict(label=name,n=len(a),mean=float(np.mean(a)),sd=float(np.std(a,ddof=1)),median=float(np.median(a)),shapiro=safe_p(stats.shapiro,a) if len(a)<=5000 and np.ptp(a)>0 else None))
    result['levene']=safe_p(stats.levene,*arrays,center='median') if any(np.ptp(a)>0 for a in arrays) else None
    a,b=arrays[:2]; outcome=f'{domain}: '+(' vs '.join(selected) if len(selected)==2 else 'selected groups')
    if method in ('welch','student'): r=t_test(a,b,method=='student')
    elif method=='mannwhitney': r=mw(a,b)
    else:
        all_y=np.concatenate(arrays); k=len(arrays); N=len(all_y)
        if np.ptp(all_y)==0: r=row('',None,None,None,'Eta squared' if method=='anova' else 'Epsilon squared')
        elif method=='anova':
            ssb=sum(len(a)*(np.mean(a)-np.mean(all_y))**2 for a in arrays); ssw=sum(np.sum((a-np.mean(a))**2) for a in arrays)
            if ssw<=0: r=row('',None,None,None,'Eta squared')
            else:
                f=(ssb/(k-1))/(ssw/(N-k)); r=row('',f,stats.f.sf(f,k-1,N-k),ssb/(ssb+ssw),'Eta squared'); r['df']=f'{k-1}, {N-k}'
        else:
            h,p=stats.kruskal(*arrays); r=row('',h,p,max(0,(h-k+1)/(N-k)),'Epsilon squared'); r['df']=k-1
        # Planned pairwise contrasts calculated regardless of omnibus result; no gatekeeping claim.
        for i,j in combinations(range(k),2):
            pr=t_test(arrays[i],arrays[j],True) if method=='anova' else mw(arrays[i],arrays[j]); pr['label']=f'{selected[i]} vs {selected[j]}'; result['posthoc'].append(pr)
        holm(result['posthoc']); result['notes'].append('Pairwise '+('pooled-variance t-tests' if method=='anova' else 'Mann–Whitney tests')+' form a separate Holm family; calculated regardless of omnibus significance. Classical ANOVA and pooled tests assume equal variances.')
    r['label']=outcome; result['rows']=[r]; holm(result['rows']); return result

def display(v,digits=4):
    if v is None: return 'N/A'
    if isinstance(v,str): return v
    return f'{v:.{digits}f}'

def p_display(v):
    return 'N/A' if v is None else '<0.0001' if v<.0001 else f'{v:.4f}'

def decision(r):
    return 'Undefined' if r['adjusted'] is None else 'Below 0.05' if r['adjusted']<.05 else 'Not below 0.05'

def result_rows(rows):
    return [[r['label'],display(r['statistic']),display(r.get('df'),2) if not isinstance(r.get('df'),(float,int)) or r.get('df')%1 else str(int(r['df'])),p_display(r['p']),p_display(r['adjusted']),f"{r['effect_label']}: {display(r['effect'])}", ' to '.join(display(v) for v in r['ci']) if r['ci'] else 'N/A',decision(r)] for r in rows]

RESULT_HEADERS=['Comparison','Statistic','df','Raw p','Holm p','Effect','95% CI','Decision']


def interpretation(result):
    rows=result['rows']; defined=sum(r['adjusted'] is not None for r in rows); below=sum(r['adjusted'] is not None and r['adjusted']<.05 for r in rows)
    return f'{below} of {len(rows)} planned primary comparisons have Holm p-values below 0.05; {len(rows)-defined} are undefined. These are exploratory statistical decisions, not evidence that a research hypothesis is proven. For synthetic data they describe simulation behaviour only.'

def csv_rows(rows):
    return [[r['label'],r['statistic'],r.get('df'),r['p'],r['adjusted'],r['effect_label'],r['effect'],*(r['ci'] or [None,None]),decision(r)] for r in rows]

CSV_HEADERS=['Comparison','Statistic','df','Raw p','Holm p','Effect type','Effect estimate','95% CI lower','95% CI upper','Decision']
