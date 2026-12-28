"""Descriptive statistics for complete CVPEJQ responses; no inferential claims."""
from statistics import mean, median, stdev, variance, correlation

def calculate(responses, domains, domain_columns):
    n=len(responses)
    summary=[]
    for (label, offsets), scores in zip(domains, domain_columns):
        indices=[start+offset for start in range(0,42,7) for offset in offsets]
        k=len(indices)
        alpha=None
        if n>=2:
            total_variance=variance([sum(row[i] for i in indices) for row in responses])
            if total_variance>0:
                alpha=k/(k-1)*(1-sum(variance([row[i] for row in responses]) for i in indices)/total_variance)
        summary.append(dict(domain=label,n=n,items=k,mean=mean(scores),median=median(scores),sd=stdev(scores) if n>=2 else None,alpha=alpha))
    matrix=[]
    for a in domain_columns:
        matrix.append([correlation(a,b) if n>=2 and min(a)!=max(a) and min(b)!=max(b) else None for b in domain_columns])
    return dict(summary=summary,correlation=matrix,ratings=[sum(row.count(i) for row in responses) for i in range(1,8)])
