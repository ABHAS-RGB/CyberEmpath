"""Exploratory unsupervised models on six CVPEJQ domain means only."""
import warnings
import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

MIN_N = 20
MIN_CLUSTER = 5
SEED = 42
COLORS = ['#137d73','#a64b00','#5251a2','#be456f','#2969a5','#65752a']


def calculate_ml(domain_columns, synthetic=False):
    x = np.asarray(domain_columns, dtype=float).T
    n = len(x)
    if n < MIN_N:
        return {'available': False, 'reason': f'At least {MIN_N} complete responses are needed for this exploratory module.'}
    if np.unique(x, axis=0).shape[0] < 2:
        return {'available': False, 'reason': 'All response profiles are identical; clustering and PCA are not informative.'}
    # Equalize feature scales, dropping constant features from model fitting.
    mask = np.ptp(x, axis=0) > 1e-12
    z = StandardScaler().fit_transform(x[:, mask])
    distinct = np.unique(z, axis=0).shape[0]
    candidates, models = [], {}
    rng = np.random.default_rng(SEED)
    sample = np.sort(rng.choice(n, min(n, 1000), replace=False))
    with threadpool_limits(limits=1), warnings.catch_warnings():
        warnings.simplefilter('ignore', ConvergenceWarning)
        for k in range(2, min(6, distinct, n-1)+1):
            model = KMeans(n_clusters=k, random_state=SEED, n_init=10, max_iter=300).fit(z)
            labels = model.labels_
            counts = np.bincount(labels, minlength=k)
            # Small groups excluded for both demo and real data. Don't expose their counts.
            valid = bool(np.min(counts) >= MIN_CLUSTER)
            r = None
            if valid and 2 <= np.unique(labels[sample]).size < len(sample):
                r = float(silhouette_score(z[sample], labels[sample]))
            candidates.append({'k':k, 'inertia':float(model.inertia_), 'silhouette':r,
                               'eligible': r is not None})
            if r is not None:
                models[k] = (labels, r)
        if not models:
            return {'available':False, 'reason':'No candidate partition had sufficient group sizes and a defined silhouette score.'}
        k = max(models, key=lambda i:(models[i][1], -i))
        labels, score = models[k]
        # Stable display order by first domain mean, then old label; not a ranking.
        order = sorted(range(k), key=lambda i:(float(x[labels==i,0].mean()), i))
        remap = {old:new for new,old in enumerate(order)}
        labels = np.array([remap[int(i)] for i in labels])
        components = min(2, np.linalg.matrix_rank(z))
        pca = PCA(n_components=components, svd_solver='full')
        coords = pca.fit_transform(z)
        explained = [float(v*100) for v in pca.explained_variance_ratio_]
        if components == 1:
            coords = np.column_stack([coords[:,0], np.zeros(n)])
            explained.append(0.0)
        forest = IsolationForest(n_estimators=100, contamination='auto', random_state=SEED, n_jobs=1)
        unusual = int(np.count_nonzero(forest.fit_predict(z)==-1))
    groups=[]
    for i in range(k):
        part=x[labels==i]
        groups.append({'label':f'Cluster {i+1}', 'count':len(part), 'means':part.mean(axis=0).tolist(), 'color':COLORS[i]})
    # Synthetic-only individual projection. Real datasets get no individual coordinates.
    plot = []
    if synthetic:
        sample_plot = np.sort(rng.choice(n, min(n, 500), replace=False))
        for j in sample_plot:
            plot.append({'x':float(coords[j,0]), 'y':float(coords[j,1]), 'cluster':int(labels[j])+1, 'color':COLORS[labels[j]]})
    bound = [max(float(np.max(np.abs(coords[:,i])))*1.08, 0.1) for i in range(2)]
    return {'available':True,'n':n,'k':k,'silhouette':score,'candidates':candidates,
            'groups':groups,'explained':explained,'plot':plot,'bounds':bound if synthetic else [],
            'silhouette_n':len(sample),'feature_count':int(mask.sum()),
            'unusual':unusual if synthetic or (unusual>=5 and n-unusual>=5) else None,
            'synthetic':synthetic}
