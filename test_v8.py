import unittest, io, tempfile, json, importlib.util, zipfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scipy import stats
import storage
from scoring import analyse, make_csv, ITEM_COLUMNS, sha256
import inference_engine as inf
from report_engine import build_report, render_pdf, render_docx
from docx import Document
RAW=(Path(__file__).parent/'CyberEmpath_SYNTHETIC_140.csv').read_bytes()

class InferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.data=analyse(RAW,'test.csv','Synthetic demo')
    def test_correlations(self):
        for m in ('pearson','spearman'):
            r=inf.run(RAW,self.data,m); self.assertEqual(len(r['rows']),15); self.assertTrue(all(x['adjusted']>=x['p'] for x in r['rows'])); json.dumps(r,allow_nan=False)
        r=inf.run(RAW,self.data,'pearson'); self.assertAlmostEqual(r['rows'][0]['effect'],self.data['statistics']['correlation'][0][1]); self.assertEqual(len(r['rows'][0]['ci']),2)
    def test_holm(self):
        rows=[{'p':p,'adjusted':None} for p in [.01,.04,.03,None]]
        inf.holm(rows); self.assertEqual([r['adjusted'] for r in rows],[.04,.09,.09,None])
    def test_group_methods(self):
        for m in ('welch','student','mannwhitney','anova','kruskal'):
            groups=['American','Indian']+(['Japanese'] if m in ('anova','kruskal') else [])
            r=inf.run(RAW,self.data,m,'EC','nationality',groups); self.assertEqual(len(r['groups']),len(groups)); self.assertTrue(all(g['n']==20 for g in r['groups'])); self.assertIsNotNone(r['rows'][0]['p']); json.dumps(r,allow_nan=False)
            self.assertEqual(len(r['posthoc']),3 if len(groups)==3 else 0)
        a=np.array([1,2,3,4,5]); b=np.array([3,4,4,5,6]); self.assertAlmostEqual(inf.t_test(a,b,False)['p'],stats.ttest_ind(a,b,equal_var=False).pvalue); self.assertAlmostEqual(inf.t_test(a,b,True)['p'],stats.ttest_ind(a,b,equal_var=True).pvalue)
        self.assertAlmostEqual(inf.mw(a,b)['p'],stats.mannwhitneyu(a,b,method='asymptotic').pvalue)
    def test_guards(self):
        for raw,d,m,domain,factor,groups in [(RAW+b'\n',self.data,'pearson',None,None,()),(RAW,dict(self.data,dataset_type='Main study'),'pearson',None,None,()),(RAW,self.data,'welch','EC','nationality',['American','American']),(RAW,self.data,'welch','EC','nationality',['American','PRIVATE_NAME']),(RAW,self.data,'welch','EC','age',['18–24','65+'])]:
            with self.assertRaises(ValueError): inf.run(raw,d,m,domain,factor,groups)
        raw=make_csv([ITEM_COLUMNS,*[[4]*42 for _ in range(5)]]).encode(); d=analyse(raw,'constant.csv','Synthetic demo'); r=inf.run(raw,d,'pearson'); self.assertTrue(all(v['p'] is None for v in r['rows'])); json.dumps(r,allow_nan=False)
    def test_storage_and_report(self):
        r=inf.run(RAW,self.data,'anova','EC','nationality',['American','Indian','Japanese']); r['revision']='abc'
        with tempfile.TemporaryDirectory() as td, patch.object(storage,'DB',Path(td)/'db.sqlite3'):
            storage.initialize(); id=storage.save(self.data); storage.save_inference(id,r); self.assertEqual(storage.load_inference(id,self.data['sha256'],'Synthetic demo'),r); self.assertIsNone(storage.load_inference(id,'wrong','Synthetic demo')); storage.initialize(); self.assertEqual(storage.load_inference(id,self.data['sha256'],'Synthetic demo'),r); storage.delete(id); self.assertIsNone(storage.load_inference(id,self.data['sha256'],'Synthetic demo'))
        report=build_report(self.data,inference=r); pdf=render_pdf(report); word=render_docx(report); self.assertTrue(pdf.startswith(b'%PDF')); self.assertTrue(zipfile.is_zipfile(io.BytesIO(word))); doc=Document(io.BytesIO(word)); text=' '.join(p.text for p in doc.paragraphs); self.assertIn('Inferential results',text); self.assertIn('Pairwise contrasts',text); self.assertNotIn('test.csv',text)
        with self.assertRaises(ValueError): build_report(self.data,inference=dict(r,digest='wrong'))

@unittest.skipUnless(importlib.util.find_spec('flask'),'Flask not installed; run launcher and repeat on Windows')
class RouteTests(unittest.TestCase):
    def test_inference_routes(self):
        with tempfile.TemporaryDirectory() as td, patch.object(storage,'DB',Path(td)/'db.sqlite3'):
            import app as module
            storage.initialize(); storage.configure('Test-password-2026'); module.app.config.update(TESTING=True,SECRET_KEY=storage.get('secret')); c=module.app.test_client()
            self.assertEqual(c.get('/inference').status_code,302); c.get('/login')
            with c.session_transaction() as sess: token=sess['csrf']
            self.assertEqual(c.post('/login',data={'csrf':token,'password':'Test-password-2026'}).status_code,302); c.get('/researcher')
            with c.session_transaction() as sess: token=sess['csrf']
            self.assertEqual(c.post('/import',data={'csrf':token,'dataset_type':'Synthetic demo','dataset':(io.BytesIO(RAW),'test.csv')}).status_code,302)
            with c.session_transaction() as sess: active=sess['active']
            form={'csrf':token,'digest':sha256(RAW),'dataset_type':'Synthetic demo','snapshot':str(active),'method':'pearson','acknowledge':'yes'}
            self.assertEqual(c.get('/inference').status_code,200)
            self.assertEqual(c.post('/inference',data={**form,'dataset':(io.BytesIO(RAW+b'\n'),'test.csv')}).status_code,400)
            self.assertEqual(c.post('/inference',data={**form,'dataset':(io.BytesIO(RAW),'test.csv')}).status_code,302)
            self.assertIn(b'INFERENTIAL',c.get('/researcher').data); self.assertIn(b'PVS vs VC',c.get('/inference').data)
            self.assertEqual(c.get('/download/inference').status_code,200)
            r=storage.load_inference(active,sha256(RAW),'Synthetic demo'); form.update(include_inference='yes',inference_revision=r['revision'])
            self.assertEqual(c.post('/download/report/pdf',data={**form,'inference_revision':'bad'}).status_code,409)
            for kind,sig in [('pdf',b'%PDF'),('docx',b'PK')]: self.assertTrue(c.post('/download/report/'+kind,data=form).data.startswith(sig))
            self.assertEqual(c.post('/inference/clear',data=form).status_code,302); self.assertEqual(c.get('/download/inference').status_code,404)

if __name__=='__main__': unittest.main(verbosity=2)
