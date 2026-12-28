from functools import lru_cache
import hmac
import re
import secrets
import time
from datetime import timedelta
from getpass import getpass

from flask import Flask, Response, render_template, request, session, redirect, url_for, abort
import storage
import inference_engine as infer
from provenance import known_synthetic
from report_engine import build_report, render_pdf, render_docx
from scoring import DATASET_TYPES, DOMAINS, ITEM_COLUMNS, MAX_FILE_BYTES, SCENARIOS, analyse, demo_csv, make_csv, sha256

app = Flask(__name__)
storage.initialize()
app.config.update(SECRET_KEY=storage.get('secret'), MAX_CONTENT_LENGTH=MAX_FILE_BYTES+64*1024,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict',
                  PERMANENT_SESSION_LIFETIME=timedelta(minutes=30))
# Local single-user prototype: do not expose over a network.
failed = []

@app.before_request
def protect():
    if request.endpoint not in ('home','login','static') and not session.get('researcher'):
        return redirect(url_for('login'))
    if request.method == 'POST':
        token = session.get('csrf','')
        if not token or not hmac.compare_digest(token, request.form.get('csrf','')):
            abort(400, 'Invalid form token. Refresh the page and retry.')

@app.context_processor
def csrf_context():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(32)
    return {'csrf':session['csrf']}

@app.after_request
def headers(response):
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='no-referrer'
    return response

@app.route('/login', methods=['GET','POST'])
def login():
    if session.get('researcher'):
        return redirect(url_for('index'))
    error=None
    if request.method=='POST':
        now=time.monotonic()
        failed[:]=[t for t in failed if now-t<300]
        if len(failed)>=5:
            return render_template('login.html',error='Too many attempts. Try again in five minutes.'),429
        if storage.check(request.form.get('password','')):
            failed.clear()
            session.clear()
            session['researcher']=True
            session['active']=storage.active()
            session.permanent=True
            return redirect(url_for('index'))
        failed.append(now)
        error='Incorrect password.'
    return render_template('login.html',error=error)

@app.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

def uploaded_csv():
    upload=request.files.get('dataset')
    if not upload or not upload.filename.lower().endswith('.csv'):
        raise ValueError('Choose a .csv file.')
    raw=upload.stream.read(MAX_FILE_BYTES+1)
    if len(raw)>MAX_FILE_BYTES:
        raise ValueError('Choose a CSV file of 2 MB or less.')
    return raw, upload.filename.replace('\\','/').rsplit('/',1)[-1]

@lru_cache(maxsize=1)
def default_demo():
    return analyse(demo_csv(),'cyberempath-demo.csv',DATASET_TYPES[0])

def current():
    return storage.load(session.get('active')) or default_demo()

def dashboard(error=None, verification=None):
    data=current()
    return render_template('dashboard.html',data=data,error=error,verification=verification,
        inference=storage.load_inference(session.get('active'),data['sha256'],data['dataset_type']),
        scenarios=SCENARIOS,domains=DOMAINS,dataset_types=DATASET_TYPES,history=storage.history(),active=session.get('active'),known_synthetic=known_synthetic)

@app.get('/')
def home():
    return render_template('home.html',scenarios=SCENARIOS)

@app.get('/researcher')
def index():
    return dashboard()

@app.post('/demo')
def demo():
    session.pop('active',None)
    storage.set_active(None)
    return redirect(url_for('index'))

@app.post('/import')
def import_dataset():
    try:
        dataset_type=request.form.get('dataset_type')
        if dataset_type not in DATASET_TYPES:
            raise ValueError('Choose a dataset type before importing.')
        raw,filename=uploaded_csv()
        if (filename.upper().startswith('CYBEREMPATH_SYNTHETIC') or known_synthetic(sha256(raw))) and dataset_type != DATASET_TYPES[0]:
            raise ValueError('The supplied synthetic test dataset must be labelled Synthetic demo.')
        data=analyse(raw,filename,dataset_type)
        session['active']=storage.save(data)
        storage.set_active(session['active'])
        return redirect(url_for('index'))
    except ValueError as error:
        return dashboard(error=str(error)),400

@app.post('/dataset/<int:id>/load')
def load_dataset(id):
    if storage.load(id) is None: abort(404)
    session['active']=id
    storage.set_active(id)
    return redirect(url_for('index'))

@app.post('/dataset/<int:id>/delete')
def delete_dataset(id):
    storage.delete(id)
    if session.get('active')==id: session.pop('active',None)
    if storage.active()==id: storage.set_active(None)
    return redirect(url_for('index'))

@app.post('/verify')
def verify_dataset():
    try:
        reference=request.form.get('reference','').strip().lower()
        if not re.fullmatch(r'[a-f0-9]{64}',reference): raise ValueError('Enter a 64-character SHA-256 hash.')
        raw,filename=uploaded_csv()
        digest=sha256(raw)
        return dashboard(verification={'matched':hmac.compare_digest(digest,reference),'digest':digest,'filename':filename})
    except ValueError as error:
        return dashboard(error=str(error)),400

@app.errorhandler(413)
def file_too_large(_error):
    return dashboard(error='Choose a CSV file of 2 MB or less.'),413

@app.post('/download/report/<kind>')
def download_report(kind):
    if kind not in ('pdf','docx'): abort(404)
    data=current()
    if (request.form.get('digest') != data['sha256'] or
            request.form.get('dataset_type') != data['dataset_type'] or
            request.form.get('snapshot') != str(session.get('active') or 'demo')):
        return dashboard(error='Active dataset changed. Review the current dataset and retry.'),409
    try:
        result=storage.load_inference(session.get('active'),data['sha256'],data['dataset_type']) if request.form.get('include_inference')=='yes' else None
        if request.form.get('include_inference')=='yes' and (not result or request.form.get('inference_revision')!=result.get('revision')):
            return dashboard(error='Saved statistical results changed. Refresh and retry.'),409
        report=build_report(data,inference=result)
        content=render_pdf(report) if kind=='pdf' else render_docx(report)
    except Exception:
        # Avoid exposing source data or internal exceptions in browser/logs.
        app.logger.error('Research report generation failed (%s).',kind)
        return dashboard(error='Report generation failed. Check installed dependencies and try reimporting the original CSV.'),500
    dtype='synthetic-demo' if known_synthetic(data['sha256']) else data['dataset_type'].lower().replace(' ','-')
    filename=f'CyberEmpath_8_{dtype}_{data["sha256"][:12]}.{kind}'
    mime='application/pdf' if kind=='pdf' else 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    return Response(content,mimetype=mime,headers={'Content-Disposition':f'attachment; filename="{filename}"'})

def inference_page(error=None, status=200):
    data=current(); result=storage.load_inference(session.get('active'),data['sha256'],data['dataset_type'])
    return render_template('inference.html',data=data,active=session.get('active'),error=error,result=result,
        methods=infer.METHODS,domain_choices=list(zip(infer.SHORT,[label for label,_ in DOMAINS])),
        groups=infer.choices(data),headers=infer.RESULT_HEADERS,result_rows=infer.result_rows,display=infer.display,
        p_display=infer.p_display,limitations=infer.LIMITATIONS,interpretation=infer.interpretation),status

def check_snapshot(data):
    if (request.form.get('digest')!=data['sha256'] or request.form.get('dataset_type')!=data['dataset_type'] or
        request.form.get('snapshot')!=str(session.get('active') or 'demo')):
        raise ValueError('Active dataset changed. Review the current dataset and retry.')

@app.get('/inference')
def inference_view():
    return inference_page()

@app.post('/inference')
def inference_run():
    try:
        data=current(); check_snapshot(data)
        raw,_=uploaded_csv()
        method=request.form.get('method'); factor=request.form.get('factor'); domain=request.form.get('domain')
        if request.form.get('acknowledge')!='yes': raise ValueError('Confirm the exploratory-analysis acknowledgement.')
        selected=request.form.getlist('groups_'+str(factor))
        result=infer.run(raw,data,method,domain,factor,selected)
        result['revision']=secrets.token_hex(16)
        storage.save_inference(session.get('active'),result)
        return redirect(url_for('inference_view')+'#results')
    except ValueError as error: return inference_page(str(error),400)
    except Exception:
        app.logger.error('Inferential analysis failed.')
        return inference_page('Analysis failed. Check the input and dependencies.',500)

@app.post('/inference/clear')
def inference_clear():
    try: check_snapshot(current())
    except ValueError as error: return inference_page(str(error),409)
    storage.clear_inference(session.get('active'))
    return redirect(url_for('inference_view'))

@app.get('/download/inference')
def download_inference():
    data=current(); result=storage.load_inference(session.get('active'),data['sha256'],data['dataset_type'])
    if not result: abort(404)
    rows=[['Dataset type',result['dataset_type']],['SHA-256',result['digest']],['Method',result['title']],['Created UTC',result['created']],['Outcome',result['domain'] or 'All domain pairs'],['Factor',result['factor'] or 'None'],['Alpha',result['alpha']],['Null hypothesis',result['null']],['Included responses',result['used']],['Active dataset responses',result['n']],['Group ordering','A minus B follows listed comparison order'],['Two-sided','Yes'],['Exploratory only',infer.LIMITATIONS],[],['Primary tests'],infer.CSV_HEADERS,*infer.csv_rows(result['rows'])]
    if result['groups']:
        rows += [[],['Group','N','Mean','SD','Median','Shapiro p'],*[[g[k] for k in ('label','n','mean','sd','median','shapiro')] for g in result['groups']],['Levene p',result.get('levene')]]
    if result['posthoc']: rows += [[],['Pairwise tests (separate Holm family)'],infer.CSV_HEADERS,*infer.csv_rows(result['posthoc'])]
    rows += [[],*[[note] for note in result['notes']]]
    # Prevent spreadsheet formula interpretation of displayed p-values/text.
    rows=[["'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v for v in r] for r in rows]
    return csv_attachment(make_csv(rows),'cyberempath-inference.csv')

@app.get('/download/statistics')
def download_statistics():
    data=current()
    stats=data.get('statistics')
    if not stats: abort(404)
    rows=[['Dataset type', 'Dataset SHA-256', 'Domain', 'N', 'Items', 'Mean', 'Median', 'Sample SD', 'Cronbach alpha']]
    for d in stats['summary']:
        rows.append([data['dataset_type'],data['sha256'],*[d[k] for k in ('domain','n','items','mean','median','sd','alpha')]])
    rows += [[],['Pearson r',*[label for label,_ in DOMAINS]]]
    rows += [[label,*row] for (label,_),row in zip(DOMAINS,stats['correlation'])]
    rows += [[],['Scenario',*[label for label,_ in DOMAINS]]]
    rows += [[name,*[col[i] for col in data['scenarios']]] for i,name in enumerate(SCENARIOS)]
    rows += [[],['Rating','Count'],*[[i+1,v] for i,v in enumerate(stats['ratings'])]]
    return csv_attachment(make_csv(rows),'cyberempath-statistics.csv')

@app.get('/download/ml')
def download_ml():
    data=current()
    m=data.get('ml')
    if not m or not m.get('available'): abort(404)
    rows=[['Dataset type','Dataset SHA-256','N','Selected k','Silhouette','Silhouette sample N','PC1 variance %','PC2 variance %','Unusual count'],[data['dataset_type'],data['sha256'],m['n'],m['k'],m['silhouette'],m['silhouette_n'],*m['explained'],m['unusual'] if m['unusual'] is not None else 'Suppressed']]
    rows += [[],['Candidate k','Inertia','Silhouette','Eligible'],*[[r['k'],r['inertia'],r['silhouette'],r['eligible']] for r in m['candidates']]]
    rows += [[],['Cluster','N',*[label for label,_ in DOMAINS]],*[[g['label'],g['count'],*g['means']] for g in m['groups']]]
    rows += [[],['Exploratory only; synthetic data is not research evidence. No participant-level flags or coordinates.']]
    return csv_attachment(make_csv(rows),'cyberempath-ml-summary.csv')

@app.get('/download/template')
def download_template():
    return csv_attachment(make_csv([ITEM_COLUMNS]),'cyberempath-template.csv')

@app.get('/download/demo')
def download_demo():
    return csv_attachment(demo_csv(),'cyberempath-demo.csv')

def csv_attachment(content,filename):
    return Response(content,mimetype='text/csv',headers={'Content-Disposition':f'attachment; filename="{filename}"'})

if __name__=='__main__':
    if not storage.get('password'):
        print('First launch: create your researcher password (at least 12 characters).')
        while True:
            p=getpass('New password: ')
            if p!=getpass('Confirm password: '):
                print('Passwords do not match.'); continue
            try:
                storage.configure(p); break
            except ValueError as e: print(e)
    app.run(host='127.0.0.1',port=8501,debug=False)
