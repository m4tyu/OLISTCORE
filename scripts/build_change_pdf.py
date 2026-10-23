"""Build the Linear handoff PDF from the versioned Markdown change record.
Install requirements-docs.txt or use the bundled document runtime.
"""
import re
from pathlib import Path
from html import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle,getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether

ROOT=Path(__file__).resolve().parents[1]
NAVY=colors.HexColor('#102D43')
TEAL=colors.HexColor('#007F82')
PALE=colors.HexColor('#EFF5F8')
MUTED=colors.HexColor('#526573')

def rich(text):
    text=escape(text).replace('\u2014',' - ').replace('\u2013','-').replace('\u2011','-')
    text=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',text)
    text=re.sub(r'`([^`]+)`',r'<font name="Courier" size="8">\1</font>',text)
    return text

def build():
    output=ROOT/'output/pdf/OLISTCORE_Change_Report_2026-10-23.pdf'
    output.parent.mkdir(parents=True,exist_ok=True)
    styles=getSampleStyleSheet()
    body=ParagraphStyle('ReportBody',fontName='Helvetica',fontSize=9.2,leading=13.3,textColor=NAVY,spaceAfter=7)
    heading=ParagraphStyle('ReportHeading',parent=body,fontName='Helvetica-Bold',fontSize=14,leading=18,textColor=TEAL,spaceBefore=16,spaceAfter=9,keepWithNext=True)
    small=ParagraphStyle('Small',parent=body,fontSize=8,leading=11,textColor=MUTED)
    cell=ParagraphStyle('Cell',parent=body,fontSize=8.5,leading=11,spaceAfter=0,wordWrap='CJK')
    title=ParagraphStyle('CoverTitle',parent=body,fontName='Helvetica-Bold',fontSize=32,leading=37,spaceAfter=22)
    subtitle=ParagraphStyle('CoverSubtitle',parent=body,fontSize=16,leading=22,textColor=TEAL,spaceAfter=22)
    story=[]
    story.extend([Spacer(1,35),Paragraph('OLISTCORE',title),Paragraph('Engineering changes<br/>and documentation handoff',subtitle),
        Paragraph('October 23, 2026 | Asia/Manila<br/>Change reference: OLISTCORE-2026-10-23',body),Spacer(1,20)])
    metrics=[['54 tests passed','98,067 orders','0 duplicate rows'],['PostgreSQL + HTTP regression suite','Full validated dataset loaded','Full-dataset insert-only rerun']]
    t=Table([[Paragraph(v,cell) for v in row] for row in metrics],colWidths=[168,168,168])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PALE),('BOX',(0,0),(-1,-1),.5,colors.HexColor('#D2E2E9')),('TOPPADDING',(0,0),(-1,-1),12),('BOTTOMPADDING',(0,0),(-1,-1),12),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.extend([t,Spacer(1,24),Paragraph('Implemented and verified locally',heading),
        Paragraph('Checkout/API contract repair, signed buyer authentication, strict payload validation, deterministic canonical identities, durable quarantine, exact financial reconciliation, cancellation audit, pending-liability voiding, retention guards, forward migrations, tests and operational tooling.',body),
        Paragraph('Acceptance boundary',heading),
        Paragraph('Profile lookup meets the local 10 ms execution target. Seller analytics improved but still exceeds 200 ms. The final local create/restore/verify drill completed in 12.534 seconds. Production migration, credential rotation, identity configuration and unattended backup scheduling remain deployment work.',body),
        Spacer(1,15),Paragraph('Prepared for manual attachment to Linear. No project secrets, passwords or JWTs are included. Existing working-database contents were not changed.',small),PageBreak()])
    lines=(ROOT/'docs/07_change_log_2026-10-23.md').read_text(encoding='utf-8').splitlines()
    paragraph=[]; table=[]
    def flush():
        if paragraph:
            story.append(Paragraph(rich(' '.join(paragraph)),body));paragraph.clear()
    def flush_table():
        if table:
            data=[[Paragraph(rich(value),cell) for value in row] for row in table]
            widths=[330,174] if len(data[0])==2 else [504/len(data[0])]*len(data[0])
            t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PALE),('LINEBELOW',(0,0),(-1,0),.6,TEAL),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F8FAFB')]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
            story.extend([t,Spacer(1,10)]); table.clear()
    for line in lines:
        if line.startswith('# '): continue
        if line.startswith('|'):
            flush()
            if not re.fullmatch(r'[| :\-]+',line): table.append([part.strip() for part in line.strip('|').split('|')])
            continue
        flush_table()
        if line.startswith('## '):
            flush()
            if line=='## File-level change manifest': story.append(PageBreak())
            story.append(Paragraph(rich(line[3:]),heading))
        elif line.startswith('- '):
            flush(); story.append(Paragraph('- '+rich(line[2:]),body))
        elif re.match(r'^\d+\. ',line):
            flush(); story.append(Paragraph(rich(line),body))
        elif not line.strip(): flush()
        else: paragraph.append(line.strip())
    flush();flush_table()
    def page(canvas,doc):
        width,height=A4
        canvas.saveState()
        canvas.setStrokeColor(TEAL);canvas.setLineWidth(2);canvas.line(45,height-38,width-45,height-38)
        canvas.setFont('Helvetica-Bold',8);canvas.setFillColor(NAVY);canvas.drawString(45,height-29,'OLISTCORE | IMPLEMENTATION CHANGE RECORD')
        canvas.setFont('Helvetica',7);canvas.setFillColor(MUTED);canvas.drawRightString(width-45,29,f'October 23, 2026  |  Page {doc.page}')
        canvas.drawString(45,29,'Linear handoff - local verification evidence and deployment boundaries')
        canvas.restoreState()
    document=SimpleDocTemplate(str(output),pagesize=A4,rightMargin=45,leftMargin=45,topMargin=58,bottomMargin=47,
        title='OLISTCORE - Engineering Changes and Documentation Handoff - 2026-10-23',author='OLISTCORE Engineering',subject='Implementation changes, tests, ingestion, migrations and recovery evidence')
    document.build(story,onFirstPage=page,onLaterPages=page)
    return output

if __name__=='__main__': print(build())
