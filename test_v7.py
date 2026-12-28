"""Local regression suite: uses temporary SQLite databases and synthetic fixtures only.
Run: python -m unittest -v test_v7
"""
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone
import importlib.util
from scoring import analyse, demo_csv, make_csv, ITEM_COLUMNS, sha256, parse_responses
from provenance import known_synthetic
from report_engine import build_report, render_pdf, render_docx, LABELS
import storage
from docx import Document

HERE=Path(__file__).resolve().parent
RAW=(HERE/'CyberEmpath_SYNTHETIC_140.csv').read_bytes()
FIXED=datetime(2026,1,1,tzinfo=timezone.utc)

def report_text(report):
    return str([(title,[(kind,value) for kind,value in blocks if kind!='figure']) for title,blocks in report[1]])

def word_text(raw):
    doc=Document(io.BytesIO(raw)); return '\n'.join([p.text for p in doc.paragraphs]+[p.text for p in doc.sections[0].header.paragraphs]+[c.text for t in doc.tables for r in t.rows for c in r.cells])

class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=analyse(RAW,'PRIVATE_PERSON.csv','Synthetic demo')
        cls.report=build_report(cls.data,FIXED)

    def test_v6_scoring_and_ml(self):
        d=self.data; self.assertEqual(d['count'],140); self.assertEqual(len(d['domains']),6); self.assertEqual(len(d['scenarios']),6); self.assertEqual(sum(d['statistics']['ratings']),140*42)
        self.assertEqual(d['statistics']['summary'][0]['items'],12)
        self.assertEqual(d['statistics']['summary'][1]['items'],6)
        self.assertTrue(d['ml']['available']); self.assertEqual(sum(g['count'] for g in d['ml']['groups']),140); self.assertTrue(all(g['count']>=5 for g in d['ml']['groups']))
        self.assertEqual(d['sha256'],sha256(RAW)); self.assertEqual(d['ml']['k'],2)
        self.assertEqual(analyse(RAW,'other.csv','Synthetic demo')['ml'],d['ml'])

    def test_pdf_and_word(self):
        pdf=render_pdf(self.report); docx=render_docx(self.report)
        self.assertTrue(pdf.startswith(b'%PDF')); self.assertTrue(zipfile.is_zipfile(io.BytesIO(docx)))
        text=word_text(docx); self.assertIn(LABELS['Synthetic demo'],text); self.assertIn(self.data['sha256'],text); self.assertIn('Cronbach alpha',text); self.assertIn('Cluster profiles',text); self.assertNotIn('PRIVATE_PERSON',text)
        self.assertGreaterEqual(len(Document(io.BytesIO(docx)).inline_shapes),6)

    def test_legacy_snapshot(self):
        d={k:v for k,v in self.data.items() if k not in ('statistics','ml','demographics','suppressed')}; r=build_report(d,FIXED); t=report_text(r)
        self.assertIn('older snapshot',t); self.assertTrue(render_pdf(r).startswith(b'%PDF')); self.assertTrue(render_docx(r).startswith(b'PK'))

    def test_single_response_and_undefined_stats(self):
        raw=make_csv([ITEM_COLUMNS,[4]*42]).encode(); d=analyse(raw,'one.csv','Synthetic demo'); self.assertIsNone(d['statistics']['summary'][0]['alpha']); self.assertIsNone(d['statistics']['correlation'][0][0]); self.assertFalse(d['ml']['available']); r=build_report(d,FIXED); self.assertIn('N/A',report_text(r)); self.assertTrue(render_pdf(r).startswith(b'%PDF'))
        d['dataset_type']='Pilot'; r=build_report(d,FIXED); self.assertIn('Withheld',report_text(r)); self.assertFalse(any(kind=='figure' for _,blocks in r[1] for kind,_ in blocks))

    def test_classification_and_privacy(self):
        for raw in (RAW,demo_csv()): self.assertTrue(known_synthetic(sha256(raw)))
        d=dict(self.data,dataset_type='Main study'); r=build_report(d,FIXED); self.assertEqual(r[0],LABELS['Synthetic demo'])
        # Fictional fixture changed in memory only, to exercise the privacy code path.
        d=analyse(RAW+b'\n','SECRET_FILENAME.csv','Main study'); d['demographics']=[{'nationality':'PRIVATE_PERSON','age':'18–24','count':5,'sums':[20]*6},{'nationality':'Private small cell','age':'Under 18','count':1,'sums':[4]*6}]; d['export']='PRIVATE_RAW_ROW'; d['ml']['plot']=[{'x':123456789,'y':0}]
        for kind in ('Pilot','Main study'):
            d['dataset_type']=kind; r=build_report(d,FIXED); t=word_text(render_docx(r)); self.assertIn(LABELS[kind],t); self.assertIn('Other / unrecognized',t)
            for secret in ('PRIVATE_PERSON','Private small cell','SECRET_FILENAME','PRIVATE_RAW_ROW','123456789'): self.assertNotIn(secret,t)
        self.assertEqual(len(d['ml']['plot']),1) # no mutation by renderer

    def test_storage_compatibility(self):
        with tempfile.TemporaryDirectory() as td, patch.object(storage,'DB',Path(td)/'private_data'/'workspace.sqlite3'):
            storage.initialize(); storage.configure('Test-password-2026'); self.assertTrue(storage.check('Test-password-2026')); self.assertFalse(storage.check('incorrect')); key=storage.save(self.data); storage.set_active(key); storage.initialize(); self.assertEqual(storage.active(),key); self.assertEqual(storage.load(key)['sha256'],self.data['sha256']); self.assertEqual(storage.history()[0]['id'],key); storage.delete(key); self.assertIsNone(storage.load(key))

    def test_input_validation(self):
        for raw in (b'',make_csv([ITEM_COLUMNS,[8]*42]).encode(),make_csv([ITEM_COLUMNS,[4]*41]).encode()):
            with self.assertRaises(ValueError): parse_responses(raw)

@unittest.skipUnless(importlib.util.find_spec('flask'),'Flask not installed; run launcher then repeat on Windows')
class RouteTests(unittest.TestCase):
    def test_routes(self):
        with tempfile.TemporaryDirectory() as td, patch.object(storage,'DB',Path(td)/'workspace.sqlite3'):
            import app as module
            storage.initialize()
            module.app.config.update(TESTING=True,SECRET_KEY=storage.get('secret'))
            storage.configure('Test-password-2026'); c=module.app.test_client()
            self.assertEqual(c.get('/').status_code,200); self.assertEqual(c.get('/researcher').status_code,302); self.assertEqual(c.post('/download/report/pdf').status_code,302)
            c.get('/login')
            with c.session_transaction() as sess: csrf=sess['csrf']
            self.assertEqual(c.post('/login',data={'csrf':csrf,'password':'wrong'}).status_code,200)
            self.assertEqual(c.post('/login',data={'csrf':csrf,'password':'Test-password-2026'}).status_code,302)
            self.assertIn(b'Automated research reports',c.get('/researcher').data)
            with c.session_transaction() as sess: csrf=sess['csrf']
            self.assertEqual(c.post('/import',data={'csrf':csrf,'dataset_type':'Main study','dataset':(io.BytesIO(RAW),'renamed.csv')}).status_code,400)
            self.assertEqual(c.post('/import',data={'csrf':csrf,'dataset_type':'Synthetic demo','dataset':(io.BytesIO(RAW),'renamed.csv')}).status_code,302)
            with c.session_transaction() as sess: active=sess['active']
            form={'csrf':csrf,'digest':sha256(RAW),'dataset_type':'Synthetic demo','snapshot':str(active)}
            self.assertEqual(c.post('/download/report/pdf',data={**form,'csrf':'wrong'}).status_code,400)
            self.assertEqual(c.post('/download/report/pdf',data={**form,'digest':'wrong'}).status_code,409)
            for kind,signature in [('pdf',b'%PDF'),('docx',b'PK')]:
                r=c.post('/download/report/'+kind,data=form); self.assertEqual(r.status_code,200); self.assertTrue(r.data.startswith(signature)); self.assertIn('synthetic-demo',r.headers['Content-Disposition']); self.assertEqual(r.headers['Cache-Control'],'no-store')
            for path in ('/download/statistics','/download/ml','/download/demo','/download/template'): self.assertEqual(c.get(path).status_code,200)
            self.assertIn(b'Hash matches',c.post('/verify',data={'csrf':csrf,'reference':sha256(RAW),'dataset':(io.BytesIO(RAW),'renamed.csv')}).data)
            self.assertEqual(c.post('/demo',data={'csrf':csrf}).status_code,302)
            self.assertEqual(c.post(f'/dataset/{active}/load',data={'csrf':csrf}).status_code,302)
            self.assertEqual(c.post('/logout',data={'csrf':csrf}).status_code,302)
            self.assertEqual(c.post('/download/report/pdf',data=form).status_code,302)
            c.get('/login')
            with c.session_transaction() as sess: csrf=sess['csrf']
            c.post('/login',data={'csrf':csrf,'password':'Test-password-2026'}); self.assertIn(b'renamed.csv',c.get('/researcher').data)
            with c.session_transaction() as sess: csrf=sess['csrf']
            self.assertEqual(c.post(f'/dataset/{active}/delete',data={'csrf':csrf}).status_code,302)
            self.assertIsNone(storage.load(active))

if __name__=='__main__': unittest.main(verbosity=2)
