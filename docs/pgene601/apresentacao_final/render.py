import json, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
spec=json.load(open('spec.json'))
prs=Presentation(); prs.slide_width=Inches(10); prs.slide_height=Inches(5.625)
blank=prs.slide_layouts[6]
def rgb(h): h=h.lstrip('#'); return RGBColor.from_string(h.upper())
AL={'START':PP_ALIGN.LEFT,'CENTER':PP_ALIGN.CENTER,'END':PP_ALIGN.RIGHT}
def fill_text(tf,e,anchor=None):
    tf.word_wrap=True
    for m in ('margin_left','margin_right'): setattr(tf,m,Inches(0.08))
    tf.margin_top=Inches(0.04); tf.margin_bottom=Inches(0.04)
    if anchor: tf.vertical_anchor=anchor
    lines=e['text'].split('\n')
    for i,l in enumerate(lines):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.alignment=AL.get(e.get('align','START'))
        if e.get('space_below'): p.space_after=Pt(e['space_below'])
        r=p.add_run(); r.text=l
        f=r.font; f.name='Courier New' if e.get('mono') else 'Arial'; f.size=Pt(e.get('size',16)); f.bold=bool(e.get('bold')); f.color.rgb=rgb(e.get('color','#1F2937'))
        if e.get('bullets') and l.strip():
            pPr=p._p.get_or_add_pPr(); pPr.set('marL',str(Inches(0.28))); pPr.set('indent',str(-Inches(0.22)))
            bf=etree.SubElement(pPr,qn('a:buFont')); bf.set('typeface','Arial')
            bc=etree.SubElement(pPr,qn('a:buChar')); bc.set('char','•')
def border(cell,side,color='D9DDE3',w=12700):
    tcPr=cell._tc.get_or_add_tcPr()
    tag={'B':'a:lnB','T':'a:lnT','L':'a:lnL','R':'a:lnR'}[side]
    for old in tcPr.findall(qn(tag)): tcPr.remove(old)
    ln=etree.SubElement(tcPr,qn(tag)); ln.set('w',str(w))
    if color is None: etree.SubElement(ln,qn('a:noFill'))
    else:
        sf=etree.SubElement(ln,qn('a:solidFill')); c=etree.SubElement(sf,qn('a:srgbClr')); c.set('val',color)
for s in spec['slides']:
    sl=prs.slides.add_slide(blank)
    for e in s['elements']:
        x,y,w=Inches(e['x']),Inches(e['y']),Inches(e['w'])
        t=e['type']
        if t=='text':
            tb=sl.shapes.add_textbox(x,y,w,Inches(e['h'])); fill_text(tb.text_frame,e)
        elif t in ('rect','round_rect','ellipse'):
            shp=sl.shapes.add_shape({'rect':MSO_SHAPE.RECTANGLE,'round_rect':MSO_SHAPE.ROUNDED_RECTANGLE,'ellipse':MSO_SHAPE.OVAL}[t],x,y,w,Inches(e['h']))
            if t=='round_rect': shp.adjustments[0]=0.06
            shp.fill.solid(); shp.fill.fore_color.rgb=rgb(e.get('fill','#FFFFFF')); shp.line.fill.background(); shp.shadow.inherit=False
            if e.get('text'):
                ee=dict(e); 
                if t=='rect' and e['id'].endswith('code'): ee['mono']=True
                fill_text(shp.text_frame,ee,MSO_ANCHOR.MIDDLE)
        elif t=='table':
            rows=e['rows']; nr,nc=len(rows),len(rows[0])
            gt=sl.shapes.add_table(nr,nc,x,y,w,Inches(0.4*nr)); tbl=gt.table
            tblPr=tbl._tbl.tblPr
            for a in ('firstRow','bandRow'): tblPr.set(a,'0')
            sid=tblPr.find(qn('a:tableStyleId'))
            if sid is None: sid=etree.SubElement(tblPr,qn('a:tableStyleId'))
            sid.text='{2D5ABB26-0587-4C30-8999-92F81FD0307C}'
            cw=e.get('col_widths') or [e['w']/nc]*nc
            for j,c in enumerate(cw): tbl.columns[j].width=Inches(c)
            for i,row in enumerate(rows):
                tbl.rows[i].height=Inches(0.36)
                for j,val in enumerate(row):
                    cell=tbl.cell(i,j); cell.fill.background()
                    cell.margin_left=cell.margin_right=Inches(0.08); cell.margin_top=cell.margin_bottom=Inches(0.03)
                    cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                    tf=cell.text_frame; tf.word_wrap=True; p=tf.paragraphs[0]
                    p.alignment=AL[(e.get('col_align') or ['START']*nc)[j]]
                    r=p.add_run(); r.text=val; f=r.font; f.name='Arial'; f.size=Pt(e.get('size',14)); f.color.rgb=rgb('#1F2937')
                    f.bold = (i==0 and e.get('header')) or (j==0 and i>0)
                    for sd in 'TLR': border(cell,sd,None)
                    border(cell,'B','9CA3AF' if i==0 else 'E0E3E8', 12700)
                    if e['id']=='s05_tb' and i==nr-1:
                        cell.fill.solid(); cell.fill.fore_color.rgb=rgb('#E8EEF5')
    if s['id']=='s06_pg':
        sl.shapes.add_picture('/home/fernanda/mestrado/llm_esbmc/docs/pgene601/artigo/pipeline.png',Inches(0.5),Inches(1.45),width=Inches(6.2))
prs.save('apresentacao_final.pptx'); print('salvo', len(prs.slides),'slides')
