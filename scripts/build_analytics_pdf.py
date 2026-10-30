"""Build the current analytics Linear handoff from its versioned Markdown source."""
from html import escape
from datetime import date
import argparse
from pathlib import Path
import re
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]

def build(source=None,output=None,report_date='2026-10-28'):
    output=Path(output) if output else ROOT/'output/pdf/OLISTCORE_Analytics_Handoff_2026-10-28.pdf'
    source=Path(source) if source else ROOT/'docs/10_live_analytics.md'
    label=date.fromisoformat(report_date).strftime('%B %d, %Y')
    output.parent.mkdir(parents=True,exist_ok=True)
    body=ParagraphStyle('Body',fontName='Helvetica',fontSize=9,leading=13,spaceAfter=7,textColor=colors.HexColor('#283e45'))
    heading=ParagraphStyle('Heading',parent=body,fontName='Helvetica-Bold',fontSize=13,leading=17,spaceBefore=13,spaceAfter=8,keepWithNext=True,textColor=colors.HexColor('#bd6900'))
    title=ParagraphStyle('Title',parent=heading,fontSize=23,leading=28,spaceBefore=5,spaceAfter=15)
    code=ParagraphStyle('Code',parent=body,fontName='Courier',fontSize=7.4,leading=11,leftIndent=10,backColor=colors.HexColor('#f6f3ed'),borderPadding=5,spaceAfter=6)
    def rich(text):
        text=text.replace(chr(8211),'-').replace(chr(8212),'-').replace(chr(8804),'<=')
        text=escape(text)
        text=re.sub(r'`([^`]+)`',r'<font name="Courier">\1</font>',text)
        return re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',text)
    story=[Paragraph('OLISTCORE',title),Paragraph('Analytics integration - Linear documentation handoff',heading),Paragraph(label+' | Local implementation and verified boundaries',body)]
    paragraph=[];table=[];in_code=False
    def flush():
        if paragraph:story.append(Paragraph(rich(' '.join(paragraph)),body));paragraph.clear()
    def flush_table():
        if table:
            rows=[[Paragraph(rich(value),body) for value in row] for row in table]
            item=Table(rows,colWidths=[365,130],repeatRows=1,hAlign='LEFT')
            item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#fff0db')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#bd6900')),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
            story.extend([item,Spacer(1,8)]);table.clear()
    for line in source.read_text(encoding='utf-8').splitlines():
        if line.startswith('# '):continue
        if line.startswith('```'):
            flush();flush_table();in_code=not in_code;continue
        if in_code:
            story.append(Paragraph(escape(line),code));continue
        if line.startswith('|'):
            flush()
            if not re.fullmatch(r'[| :\-]+',line):table.append([v.strip() for v in line.strip('|').split('|')])
            continue
        flush_table()
        if line.startswith('## '):flush();story.append(Paragraph(rich(line[3:]),heading))
        elif line.startswith('- '):flush();story.append(Paragraph('- '+rich(line[2:]),body))
        elif not line.strip():flush()
        else:paragraph.append(line.strip())
    flush();flush_table()
    def footer(canvas,doc):
        canvas.saveState();canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#7e7264'))
        canvas.drawString(45,27,'OLISTCORE | Actual analytics change record | '+label)
        canvas.drawRightString(A4[0]-45,27,f'Page {doc.page}');canvas.restoreState()
    SimpleDocTemplate(str(output),pagesize=A4,leftMargin=45,rightMargin=45,topMargin=38,bottomMargin=45,title='OLISTCORE Analytics Handoff - '+report_date,author='OLISTCORE Engineering').build(story,onFirstPage=footer,onLaterPages=footer)
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path);parser.add_argument('--output',type=Path)
    parser.add_argument('--date',default='2026-10-28');args=parser.parse_args()
    print(build(args.source,args.output,args.date))
