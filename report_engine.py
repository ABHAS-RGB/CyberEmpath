"""Aggregate-only, deterministic narrative and in-memory PDF/DOCX rendering."""
from collections import Counter
from datetime import datetime, timezone
from io import BytesIO
from math import isfinite
from xml.sax.saxutils import escape
import numpy as np
import pycountry
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import LinearSegmentedColormap
from scoring import DOMAINS, SCENARIOS, DATASET_TYPES
from provenance import known_synthetic
from inference_engine import RESULT_HEADERS, result_rows, LIMITATIONS, p_display, display, interpretation

TITLE = 'Cultural Orientation, Empathy, and Cybercrime Victim Perception: A Cross-Cultural Study of Social Judgement and Investigative Response.'
SHORT = ['PVS','VC','PS','OR','IR','EC']
TEAL, INK, LIGHT = '#137d73', '#102e36', '#eaf3f1'
LABELS = {'Synthetic demo':'SYNTHETIC DEMO - NOT RESEARCH EVIDENCE', 'Pilot':'PILOT - PRELIMINARY / NOT MAIN STUDY', 'Main study':'MAIN STUDY - UNREVIEWED'}
AGE = {'Under 18','18–24','25–34','35–44','45–54','55–64','65+','Not provided'}
# Never include arbitrary free-text nationality values in a report.
COUNTRIES = {v.casefold(): v for c in pycountry.countries for v in (c.name, getattr(c,'official_name',c.name),getattr(c,'common_name',c.name))}
COUNTRIES.update({v.casefold():v for v in ('Indian','American','British','Canadian','Australian','Japanese','German','Chinese','French','Pakistani','Bangladeshi','Nepali','Sri Lankan','Afghan','Russian','Brazilian','Nigerian','South African','Emirati','Italian','Spanish','Korean','Mexican','Indonesian','Filipino','Malaysian','Singaporean','Not provided','UK','USA','UAE')})

def fmt(v, digits=3):
    return f'{v:.{digits}f}' if v is not None and isfinite(v) else 'N/A'

def figure(kind, values, labels=None):
    f = Figure(figsize=(7.15, 3.05 if kind not in ('scenario','corr','cluster') else 3.45), layout='constrained', facecolor='white')
    FigureCanvasAgg(f)
    ax = f.add_subplot(111)
    ax.tick_params(labelsize=8, colors=INK)
    if kind in ('scenario','corr','cluster'):
        a = np.array(values,dtype=float)
        cmap = LinearSegmentedColormap.from_list('ce', ['#f3f7f6',TEAL] if kind!='corr' else ['#b75a21','#f3f7f6',TEAL]); cmap.set_bad('#e5e7eb')
        lo,hi = (1,7) if kind!='corr' else (-1,1)
        im=ax.imshow(a,vmin=lo,vmax=hi,cmap=cmap,aspect='auto')
        ax.set_xticks(range(6), SHORT); ax.set_yticks(range(len(labels)),labels)
        for i,j in np.ndindex(a.shape):
            v=a[i,j]; dark = (v>=5.2 if kind!='corr' else abs(v)>.65)
            ax.text(j,i,fmt(v,2),ha='center',va='center',fontsize=8,color='white' if dark else INK)
        f.colorbar(im,ax=ax,shrink=.8).ax.tick_params(labelsize=8)
    elif kind=='elbow':
        ax.plot(labels,values,marker='o',color=TEAL); ax.set_xticks(labels); ax.set_xlabel('Candidate k'); ax.set_ylabel('Within-cluster inertia'); ax.grid(axis='y',alpha=.2)
    elif kind=='ratings':
        ax.bar(range(1,8),values,color=TEAL); ax.set_xticks(range(1,8)); ax.set_xlabel('Likert rating'); ax.set_ylabel('Item rating count'); ax.grid(axis='y',alpha=.2)
    else:
        ax.bar(SHORT,values,color=TEAL); ax.set_ylim(0,7); ax.set_yticks(range(0,8)); ax.set_ylabel('Mean rating (1-7)'); ax.grid(axis='y',alpha=.2)
    for s in ax.spines.values(): s.set_color('#cbd9d7')
    out=BytesIO(); f.savefig(out,format='png',dpi=150); f.clear(); return out.getvalue()

def build_report(data, generated=None, inference=None):
    """Build exclusively from saved aggregates, never export, filename or PCA points."""
    declared=data['dataset_type']; digest=data['sha256']
    if declared not in DATASET_TYPES: raise ValueError('Unrecognized dataset classification.')
    dtype=DATASET_TYPES[0] if known_synthetic(digest) else declared
    if inference is not None and (inference['digest']!=digest or inference['dataset_type']!=dtype or inference['n']!=data['count']): raise ValueError('Saved analysis does not match active dataset.')
    status=LABELS[dtype]; n=int(data['count']); stats=data.get('statistics'); ml=data.get('ml'); sections=[]
    def section(title):
        blocks=[]; sections.append((f'{len(sections)+1:02d} / '+title.split(' / ',1)[1],blocks)); return blocks
    def p(b,t): b.append(('p',t))
    def table(b,headers,rows,widths): b.append(('table',(headers,rows,widths)))
    def chart(b,caption,kind,values,labels=None): b.append(('figure',(caption,figure(kind,values,labels))))
    private = dtype != DATASET_TYPES[0] and n<5
    b=section('01 / Executive summary')
    p(b,TITLE)
    p(b,status)
    p(b,{'Synthetic demo':'These simulated or researcher-labelled synthetic responses demonstrate software behaviour only. They do not represent participants or empirical findings.', 'Pilot':'This researcher-labelled pilot dataset supports preliminary instrument evaluation only. Do not combine with main-study findings without a documented protocol.', 'Main study':'This researcher-labelled main-study dataset has not been independently verified. The report describes the active sample only and requires researcher review.'}[dtype])
    if dtype!=declared: p(b,'A known bundled synthetic fingerprint overrides the saved dataset label. Reimport with the correct classification.')
    table(b,['Dataset field','Value'],[['Classification',dtype],['Complete responses',str(n)],['Core items / scenarios','42 / 6'],['Behavioural domains / scale','6 / 1-7'],['Original CSV size',f"{data['size']:,} bytes"],['Generated (UTC)',(generated or datetime.now(timezone.utc)).isoformat(timespec='seconds')]], [0.39,0.61])
    if private: p(b,'Analytical sections withheld because this non-synthetic dataset contains fewer than five responses.')
    else:
        vals=[v for _,v in data['domains']]; mx=max(vals); mn=min(vals)
        hi=', '.join(label for label,v in data['domains'] if fmt(v)==fmt(mx)); low=', '.join(label for label,v in data['domains'] if fmt(v)==fmt(mn))
        if fmt(mx)==fmt(mn): p(b,f'All domain means are equal at the reported precision ({fmt(mx)}).')
        else: p(b,f'The highest observed domain mean was {fmt(mx)} ({hi}); the lowest was {fmt(mn)} ({low}). These are descriptive values, not tested differences.')
        if ml and ml.get('available'): p(b,f'The exploratory K-means module selected k={ml["k"]} with silhouette {fmt(ml["silhouette"])}. This does not establish natural groups.')
        else: p(b,'Machine learning results are not available for this snapshot.')
    p(b,'Data provenance is researcher-declared except for exact known synthetic fingerprints. A changed or independently generated synthetic file cannot be reliably identified automatically.')
    b=section('02 / Dataset and demographics')
    p(b,'The questionnaire contains seven 1-7 agreement ratings per scenario. Imports require all 42 ratings in every accepted row; invalid or incomplete files are rejected, not imputed. The report uses the full active dataset, not dashboard filters.')
    if private: p(b,'Demographic breakdowns withheld (n < 5).')
    elif 'demographics' not in data: p(b,'Demographics were not stored in this older snapshot. Reimport the original CSV if available.')
    else:
        groups=[g for g in data['demographics'] if dtype==DATASET_TYPES[0] or g['count']>=5]
        total=sum(g['count'] for g in groups)
        p(b,f'Visible age-by-nationality cells cover {total} of {n} responses. {n-total} responses are omitted from these breakdowns. Percentages use the full dataset denominator. Non-synthetic cells below five are not shown.')
        for field,label in [('nationality','Nationality (reported labels)'),('age','Age group')]:
            counts=Counter()
            for g in groups:
                value=COUNTRIES.get(str(g[field]).casefold(),'Other / unrecognized') if field=='nationality' else (g[field] if g[field] in AGE else 'Not provided')
                counts[value]+=g['count']
            p(b,label)
            table(b,['Category','N','% of all'],[[k,str(v),f'{100*v/n:.1f}%'] for k,v in sorted(counts.items())] or [['No visible cells','-','-']],[.6,.2,.2])
        p(b,'Free-text nationality values not on the report allowlist are combined as Other / unrecognized. Missing demographic values may occur, including in the Q01-Q42 template. Nationality is not a measure of cultural orientation.')
    b=section('03 / Scenario and domain analysis')
    if private: p(b,'Withheld for privacy.')
    else:
        p(b,'Domain scores average the mapped items across all six scenarios. PVS uses two items per scenario; each other domain uses one. Higher values indicate greater agreement with the corresponding statements, not an overall diagnostic score.')
        matrix=list(map(list,zip(*data['scenarios'])))
        chart(b,'Figure 1. Scenario-domain mean ratings (fixed 1-7 scale).','scenario',matrix,['S1','S2','S3','S4','S5','S6'])
        table(b,['Scenario',*SHORT],[[f'S{i+1} {name}',*[fmt(v,2) for v in row]] for i,(name,row) in enumerate(zip(SCENARIOS,matrix))],[.38]+[.62/6]*6)
        p(b,'Domain key: '+'; '.join(f'{s} = {label}' for s,(label,_) in zip(SHORT,DOMAINS))+'.')
    b=section('04 / Descriptive statistics and reliability')
    if private: p(b,'Withheld for privacy.')
    else:
        chart(b,'Figure 2. Full-dataset domain means.','domain',[v for _,v in data['domains']])
        if not stats: p(b,'Statistics not stored in this older snapshot. Reimport the original CSV to calculate reliability and descriptive statistics.')
        else:
            table(b,['Domain','N','Items','Mean','Median','SD','Alpha'],[[s,str(d['n']),str(d['items']),*[fmt(d[k]) for k in ('mean','median','sd','alpha')]] for s,d in zip(SHORT,stats['summary'])],[.16,.12,.12,.15,.15,.15,.15])
            p(b,'SD is sample standard deviation of response-level domain means. Raw Cronbach alpha uses the original mapped items; N/A means undefined (insufficient observations or zero total-score variance, as applicable). Negative alpha is possible. Alpha alone does not establish reliability across populations, unidimensionality, or validity.')
    b=section('05 / Pearson correlation analysis')
    if private: p(b,'Withheld for privacy.')
    elif not stats: p(b,'Correlation and rating distribution unavailable. Reimport the original CSV.')
    else:
        p(b,'Pearson r between participant-level domain means. N/A denotes undefined correlation; no significance tests or causal interpretations are provided.')
        chart(b,'Figure 3. Pearson correlation heatmap (fixed -1 to +1 scale).','corr',stats['correlation'],SHORT)
        table(b,['Domain',*SHORT],[[s,*[fmt(v) for v in row]] for s,row in zip(SHORT,stats['correlation'])],[.16]+[.84/6]*6)
        b=section('06 / Item rating distribution')
        chart(b,'Figure 4. All item ratings combined.','ratings',stats['ratings'])
        table(b,['Rating','Count','% of ratings'],[[str(i+1),str(c),f'{c/(n*42)*100:.1f}%'] for i,c in enumerate(stats['ratings'])],[.33,.33,.34])
        p(b,f'The {n*42:,} ratings are repeated observations within responses, not independent participants.')
    b=section('07 / Exploratory machine learning')
    if private: p(b,'Withheld for privacy.')
    elif not ml: p(b,'ML results not stored in this older snapshot. Reimport the original CSV.')
    elif not ml.get('available'): p(b,ml['reason'])
    else:
        table(b,['Metric','Result'],[['Responses / nonconstant features',f"{ml['n']} / {ml['feature_count']}"],['Selected k / silhouette',f"{ml['k']} / {fmt(ml['silhouette'])}"],['Silhouette evaluation N',str(ml['silhouette_n'])],['PCA variance PC1 / PC2',f"{fmt(ml['explained'][0],1)}% / {fmt(ml['explained'][1],1)}%"],['Isolation Forest unusual count',str(ml['unusual']) if ml['unusual'] is not None else 'Suppressed']],[.60,.40])
        p(b,'K-means standardizes nonconstant domain means (no demographics). Fixed seed 42; 10 initializations per candidate; k=2-6 when feasible. Highest eligible silhouette selects k (minimum cluster size five; ties favour smaller k). Silhouette uses up to 1,000 responses. Inertia is a visual elbow heuristic.')
        chart(b,'Figure 5. Candidate K-means inertia (elbow plot).','elbow',[r['inertia'] for r in ml['candidates']],[r['k'] for r in ml['candidates']])
        table(b,['k','Inertia','Silhouette','Selection'],[[str(r['k']),fmt(r['inertia'],2),fmt(r['silhouette']),'Selected' if r['k']==ml['k'] else 'Eligible' if r['eligible'] else 'Not eligible'] for r in ml['candidates']],[.15,.3,.25,.3])
        b=section('08 / Cluster profiles')
        chart(b,'Figure 6. Cluster mean profiles (fixed 1-7 scale).','cluster',[g['means'] for g in ml['groups']],[g['label'] for g in ml['groups']])
        table(b,['Cluster','N',*SHORT],[[g['label'],str(g['count']),*[fmt(v,2) for v in g['means']]] for g in ml['groups']],[.19,.09]+[.72/6]*6)
        p(b,'Cluster labels are arbitrary and dataset-specific, not personality types or rankings. PCA reports explained variance only; no individual coordinates appear in either report format. A zero PC2 value may indicate rank-one data.')
        p(b,'Isolation Forest uses 100 trees and automatic threshold. Unusual means statistically rare, not invalid, fraudulent, or clinically abnormal. No records were excluded by the model. For research datasets, small flag counts or complements are suppressed.')
    b=section('09 / Integrity, limitations and conclusions')
    p(b,'Original CSV SHA-256 (saved at import):'); p(b,digest)
    p(b,'Use the dashboard Dataset integrity tool with the original CSV to compare hashes. This is a stored fingerprint, not a fresh verification, proof of authenticity, participant consent, or protection against database tampering.')
    p(b,'Limitations: researcher-developed instrument; validity and measurement invariance have not been established by this software. Self-report and hypothetical scenarios may not predict behaviour. Sampling, cultural orientation, translation, consent, missingness, and representativeness require independent study documentation. No causal estimates or cross-cultural equivalence tests are performed. Any included V8 inference is exploratory; ML is exploratory and sample-specific.')
    if private: p(b,'Conclusion: analytical results withheld; no substantive conclusion is supported by this report.')
    elif dtype==DATASET_TYPES[0]: p(b,'Conclusion: the observed patterns demonstrate software functionality on synthetic-labelled data only. No empirical conclusion about empathy, culture, victims, or investigative practice is supported.')
    elif dtype=='Pilot': p(b,'Conclusion: the observed means and available associations describe this pilot sample only. Review instrument performance and study procedures before main-study interpretation; no population-level conclusion is established.')
    else: p(b,'Conclusion: the observed means and available associations describe this active sample only. Compare them against the preregistered or approved analysis plan, check measurement properties, and review sampling and uncertainty before drawing substantive conclusions.')
    p(b,'Privacy: aggregate-only report; no names, timestamps, individual scores, individual PCA coordinates, raw CSV or source filename. Small-cell safeguards reduce but cannot eliminate re-identification risk. Review before sharing. This automated draft is not a completed academic research paper.')
    if inference and not private:
        b=section('10 / Exploratory hypothesis testing')
        p(b, inference['title']+' | '+inference['created']+' UTC')
        p(b, f"Dataset: {dtype}; active dataset N={n}. Outcome: {inference['domain'] or 'all domain pairs'}. Factor: {inference['factor'] or 'none'}. Two-sided alpha=0.05.")
        p(b, 'All results below are exploratory. Decisions compare the unrounded Holm p-value with 0.05. Not below 0.05 does not establish equivalence or no effect.')
        p(b, f"Statistical null: {inference['null']} Included responses: {inference['used']}.")
        p(b, interpretation(inference))
        for note in inference['notes']: p(b,note)
        if inference['groups']:
            table(b,['Group','N','Mean','SD','Median','Shapiro p'],[[g['label'],str(g['n']),display(g['mean']),display(g['sd']),display(g['median']),p_display(g['shapiro'])] for g in inference['groups']],[.30,.1,.15,.15,.15,.15])
            p(b,'Median-centred Levene p: '+p_display(inference.get('levene')))
        b=section('11 / Inferential results')
        widths=[.19,.10,.09,.10,.10,.17,.15,.10]
        table(b,RESULT_HEADERS,result_rows(inference['rows']),widths)
        p(b,'Primary family: '+str(len(inference['rows']))+' planned comparison(s). Effects use the listed group order (A minus B). Confidence intervals are unadjusted; N/A means unavailable or undefined.')
        if inference['posthoc']:
            b=section('12 / Pairwise contrasts')
            table(b,RESULT_HEADERS,result_rows(inference['posthoc']),widths)
            p(b,'Separate Holm family. Pairwise tests are computed regardless of the omnibus result; no gatekeeping procedure is claimed.')
        p(b,LIMITATIONS)
    return status,sections


def render_pdf(report):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image, PageBreak, KeepTogether
    status,sections=report; buf=BytesIO(); width=A4[0]-88
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=44,leftMargin=44,topMargin=72,bottomMargin=51,title='CyberEmpath 8.0 | Research report',author='CyberEmpath')
    styles=getSampleStyleSheet(); body=ParagraphStyle('CEBody',fontName='Helvetica',fontSize=10,leading=14,textColor=colors.HexColor(INK),spaceAfter=9,splitLongWords=True); heading=ParagraphStyle('CEHead',parent=body,fontName='Helvetica-Bold',fontSize=20,leading=24,spaceAfter=16,textColor=colors.HexColor(TEAL)); cell=ParagraphStyle('CECell',parent=body,fontSize=8.2,leading=10,spaceAfter=0); headcell=ParagraphStyle('CEHeader',parent=cell,fontName='Helvetica-Bold',textColor=colors.white); caption=ParagraphStyle('CECaption',parent=body,fontSize=9,leading=12,spaceAfter=8)
    def para(t,style=body): return Paragraph(escape(str(t)),style)
    story=[]
    for i,(name,blocks) in enumerate(sections):
        if i: story.append(PageBreak())
        story.append(para(name,heading))
        for kind,val in blocks:
            if kind=='p': story.append(para(val))
            elif kind=='table':
                headers,rows,widths=val
                t=Table([[para(h,headcell) for h in headers]]+[[para(c,cell) for c in row] for row in rows],colWidths=[width*w for w in widths],repeatRows=1,hAlign='LEFT')
                t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(TEAL)),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor(LIGHT)]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#cbd9d7'))])); story.extend([t,Spacer(1,10)])
            else:
                cap,png=val; im=Image(BytesIO(png)); im.drawWidth=width; im.drawHeight=width*im.imageHeight/im.imageWidth; story.append(KeepTogether([im,para(cap,caption)]))
    def page(c,d):
        w,h=A4; c.setFillColor(colors.HexColor(INK)); c.rect(0,h-52,w,52,fill=1,stroke=0); c.setFillColor(colors.white); c.setFont('Helvetica-Bold',12); c.drawString(44,h-20,'CYBEREMPATH  /  V8.0 RESEARCH REPORT'); c.setFont('Helvetica',9); c.drawString(44,h-36,status); c.setFillColor(colors.HexColor(TEAL)); c.line(44,40,w-44,40); c.setFont('Helvetica',8); c.drawString(44,27,'Automated research report | Researcher review required'); c.drawRightString(w-44,27,f'Page {d.page}')
    doc.build(story,onFirstPage=page,onLaterPages=page); return buf.getvalue()


def render_docx(report):
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.enum.table import WD_TABLE_ALIGNMENT
    status,sections=report; d=Document(); sec=d.sections[0]; sec.page_width=Inches(8.27); sec.page_height=Inches(11.69); sec.left_margin=sec.right_margin=Inches(.65); sec.top_margin=Inches(.95); sec.bottom_margin=Inches(.7)
    normal=d.styles['Normal']; normal.font.name='Calibri'; normal.font.size=Pt(10.5); normal.font.color.rgb=RGBColor.from_string('102E36'); normal.paragraph_format.space_after=Pt(7)
    h=d.styles['Heading 1']; h.font.name='Calibri'; h.font.size=Pt(21); h.font.color.rgb=RGBColor.from_string('137D73'); h.paragraph_format.space_after=Pt(12)
    hp=sec.header.paragraphs[0]; hp.add_run('CYBEREMPATH / V8.0 RESEARCH REPORT').bold=True; hp.add_run('\n'+status).font.size=Pt(9)
    fp=sec.footer.paragraphs[0]; fp.add_run('Automated research report | Researcher review required  •  Page ').font.size=Pt(9); fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); fp._p.append(fld)
    d.core_properties.title='CyberEmpath 8.0 | Research report'; d.core_properties.author='CyberEmpath'; d.core_properties.last_modified_by='CyberEmpath'
    width=6.97
    for i,(name,blocks) in enumerate(sections):
        h=d.add_heading(name,1); h.paragraph_format.page_break_before=bool(i)
        for kind,val in blocks:
            if kind=='p': d.add_paragraph(val)
            elif kind=='table':
                headers,rows,widths=val; t=d.add_table(rows=1,cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False
                for c,w in zip(t.columns,widths): c.width=Inches(width*w)
                for irow,row in enumerate([headers]+rows):
                    r=t.rows[0] if irow==0 else t.add_row(); trPr=r._tr.get_or_add_trPr(); trPr.append(OxmlElement('w:cantSplit'))
                    if irow==0: trPr.append(OxmlElement('w:tblHeader'))
                    for c,w,txt in zip(r.cells,widths,row):
                        c.width=Inches(width*w); p=c.paragraphs[0]; p.paragraph_format.space_after=Pt(4); p.paragraph_format.space_before=Pt(4); run=p.add_run(str(txt)); run.font.size=Pt(8.5); run.bold=irow==0; run.font.color.rgb=RGBColor.from_string('FFFFFF' if irow==0 else '102E36'); sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),'137D73' if irow==0 else 'EAF3F1' if irow%2==0 else 'FFFFFF'); c._tc.get_or_add_tcPr().append(sh)
                d.add_paragraph().paragraph_format.space_after=Pt(1)
            else:
                cap,png=val; pic=d.add_picture(BytesIO(png),width=Inches(6.85)); pic._inline.docPr.set('descr',cap); d.paragraphs[-1].paragraph_format.keep_with_next=True; p=d.add_paragraph(cap); p.runs[0].italic=True; p.runs[0].font.size=Pt(9)
    out=BytesIO(); d.save(out); return out.getvalue()
