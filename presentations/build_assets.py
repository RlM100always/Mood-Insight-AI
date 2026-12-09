# Reproducible Mood Insight AI presentation builder.
# On GitHub Actions, screenshot inputs are downloaded from the exact recorded workflow artifacts.
from pathlib import Path
import os, re, requests, zipfile
from io import BytesIO

asset_dir = Path(os.environ.get("ASSET_DIR", "/mnt/data/mood_insight_build"))
asset_dir.mkdir(parents=True, exist_ok=True)
required_assets = [
    "android-today.png", "android-activities.png", "android-journal.png",
    "android-patterns.png", "android-progress.png", "android-privacy.png",
    "android-edit-return.png", "android-activities-qa.png", "android-journal-qa.png",
    "android-progress-qa.png", "android-backup-export.png", "android-backup-restore.png"
]
if not all((asset_dir / name).exists() for name in required_assets):
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY", "RlM100always/Mood-Insight-AI")
    if not token:
        raise RuntimeError("Screenshot assets are missing and GITHUB_TOKEN is not available.")
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    artifacts = [
        (16200459289, "android-emulator-diagnostics")
    ]
    for artifact_id, artifact_name in artifacts:
        url = f"https://api.github.com/repos/{repo}/actions/artifacts/{artifact_id}/zip"
        response = requests.get(url, headers=headers, timeout=90)
        response.raise_for_status()
        with zipfile.ZipFile(BytesIO(response.content)) as archive:
            archive.extractall(asset_dir)
    missing = [name for name in required_assets if not (asset_dir / name).exists()]
    if missing:
        raise RuntimeError("Missing required screenshot evidence: " + ", ".join(missing))

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.dml import MSO_THEME_COLOR
from PIL import Image, ImageDraw, ImageFilter
from docx import Document
from docx.shared import Inches as DInches, Pt as DPt, RGBColor as DRGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(os.environ.get("ASSET_DIR", "/mnt/data/mood_insight_build"))
TEMPLATE=os.environ.get("TEMPLATE_PATH", "")
OUTPUT_DIR=Path(os.environ.get("OUTPUT_DIR", "/mnt/data"))
OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
PPT_OUT=str(OUTPUT_DIR/"Mood_Insight_AI_Thesis_Progress_Presentation.pptx")
DOC_OUT=str(OUTPUT_DIR/"Mood_Insight_AI_Presentation_Speech.docx")
FONT="Times New Roman"

# Palette adapted from the real Mood Insight mobile interface
NAVY="17263D"
INK="1C2B3A"
TEAL="2F625B"
MINT="D9EEE7"
LAV="EEE7F8"
CREAM="F5F6F1"
WHITE="FFFFFF"
MUTED="637487"
CORAL="D96F63"
GOLD="D9A441"
PALE="F8FAF7"
LINE="D8E4DF"
DARK_TEAL="214A46"

def rgb(h):
    h=h.lstrip("#")
    return RGBColor(int(h[0:2],16),int(h[2:4],16),int(h[4:6],16))

def make_gradient(path, c1, c2, accent, seed=0):
    w,h=1200,900
    c1=tuple(int(c1[i:i+2],16) for i in (0,2,4))
    c2=tuple(int(c2[i:i+2],16) for i in (0,2,4))
    ac=tuple(int(accent[i:i+2],16) for i in (0,2,4))
    im=Image.new("RGB",(w,h))
    px=im.load()
    for y in range(h):
        for x in range(w):
            t=min(1,max(0,0.58*(y/h)+0.42*(x/w)))
            px[x,y]=tuple(int(c1[k]*(1-t)+c2[k]*t) for k in range(3))
    overlay=Image.new("RGBA",(w,h),(0,0,0,0))
    d=ImageDraw.Draw(overlay)
    # quiet, soft geometry; no text baked into the background
    d.ellipse((790,-220,1370,360),fill=(*ac,34))
    d.ellipse((-220,620,360,1200),fill=(*ac,22))
    d.ellipse((850,600,1320,1070),outline=(*ac,35),width=7)
    d.arc((650,90,1170,610),start=20,end=230,fill=(*ac,28),width=5)
    d.line((0,790,1200,790),fill=(*ac,18),width=2)
    im=Image.alpha_composite(im.convert("RGBA"),overlay).convert("RGB")
    im.save(path,quality=92)

def set_bg(slide, path, sw, sh):
    slide.shapes.add_picture(str(path),0,0,width=sw,height=sh)

def add_rect(slide,x,y,w,h,fill, radius=True, line=None, transparency=0):
    shape=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                 Inches(x),Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb=rgb(fill)
    if transparency:
        shape.fill.transparency=transparency
    if line:
        shape.line.color.rgb=rgb(line)
        shape.line.width=Pt(1)
    else:
        shape.line.fill.background()
    return shape

def add_circle(slide,x,y,d,fill,line=None):
    shape=slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shape.fill.solid(); shape.fill.fore_color.rgb=rgb(fill)
    if line:
        shape.line.color.rgb=rgb(line); shape.line.width=Pt(1.2)
    else:
        shape.line.fill.background()
    return shape

def add_text(slide,x,y,w,h,text,size=22,color=INK,bold=False,align=PP_ALIGN.LEFT,
             valign=MSO_ANCHOR.MIDDLE,italic=False,margin=0.04,tracking=None):
    box=slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf=box.text_frame
    tf.clear()
    tf.word_wrap=True
    tf.margin_left=Inches(margin); tf.margin_right=Inches(margin)
    tf.margin_top=Inches(margin); tf.margin_bottom=Inches(margin)
    tf.vertical_anchor=valign
    lines=str(text).split("\n")
    for idx,line in enumerate(lines):
        p=tf.paragraphs[0] if idx==0 else tf.add_paragraph()
        p.alignment=align
        p.space_after=Pt(0)
        p.space_before=Pt(0)
        p.line_spacing=1.02
        r=p.add_run(); r.text=line
        r.font.name=FONT; r.font.size=Pt(size); r.font.bold=bold; r.font.italic=italic
        r.font.color.rgb=rgb(color)
    return box

def add_bullets(slide,x,y,w,h,items,size=20,color=INK,bullet_color=None,gap=9):
    box=slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf=box.text_frame; tf.clear(); tf.word_wrap=True
    tf.margin_left=Inches(.08); tf.margin_right=Inches(.04)
    tf.margin_top=Inches(.04); tf.margin_bottom=Inches(.02)
    tf.vertical_anchor=MSO_ANCHOR.TOP
    for i,item in enumerate(items):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.level=0
        p.space_after=Pt(gap)
        p.line_spacing=1.02
        p.alignment=PP_ALIGN.LEFT
        r=p.add_run(); r.text="•  "+item
        r.font.name=FONT; r.font.size=Pt(size); r.font.color.rgb=rgb(color)
    return box

HEADER_COLORS=["17263D","2F625B","214A46","5D567F","35525B","315B69"]

def add_title(slide,title,kicker,dark=False,slide_no=1):
    header=HEADER_COLORS[(slide_no-1)%len(HEADER_COLORS)]
    add_rect(slide,0,0,10,1.22,header,False)
    if kicker:
        add_text(slide,.62,.12,8.70,.25,kicker.upper(),12,"D9EEE7",True,valign=MSO_ANCHOR.MIDDLE)
    add_text(slide,.60,.43,8.85,.68,title,32,WHITE,True,valign=MSO_ANCHOR.MIDDLE)

def add_footer(slide,n,dark=False):
    add_text(slide,9.05,7.03,.40,.32,f"{n:02d}",18,"65756F",True,align=PP_ALIGN.RIGHT)

def add_pill(slide,x,y,w,text,fill=TEAL,color=WHITE,size=15):
    add_rect(slide,x,y,w,.42,fill,True)
    add_text(slide,x+.05,y+.01,w-.10,.38,text,size,color,True,align=PP_ALIGN.CENTER)

def add_screenshot(slide,path,x,y,w,h,caption,dark=False):
    # White frame and a small caption; screenshot itself is unaltered
    add_rect(slide,x-.06,y-.06,w+.12,h+.12,WHITE,True,line="DCE5E1")
    with Image.open(path) as im:
        iw, ih = im.size
    scale=min(w/iw,h/ih)
    pw,ph=iw*scale,ih*scale
    slide.shapes.add_picture(str(path), Inches(x+(w-pw)/2), Inches(y+(h-ph)/2), width=Inches(pw), height=Inches(ph))
    add_text(slide,x-.04,y+h+.08,w+.08,.52,caption,18,MUTED,False,align=PP_ALIGN.CENTER)

def add_arrow(slide,x1,y1,x2,y2,color=TEAL,width=2):
    line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb=rgb(color); line.line.width=Pt(width)
    line.line.end_arrowhead=True
    return line

# All slides use an understated black academic layout.

prs=Presentation()
# Clear placeholders and use a standard 16:9 widescreen layout.
sld_ids=prs.slides._sldIdLst
for sld_id in list(sld_ids):
    rId=sld_id.rId
    prs.part.drop_rel(rId)
    sld_ids.remove(sld_id)
prs.slide_width=Inches(40/3)
prs._element.sldSz.set("type","screen16x9")
prs.slide_height=Inches(7.5)
blank=prs.slide_layouts[6]
SW,SH=prs.slide_width,prs.slide_height

# Editorial dark academic layout: varied composition, editable diagrams, measured results.
BG="111315"
HEADER="1C2023"
PANEL="232A2E"
PANEL2="1B2527"
BODY="F1F3F3"
MUTED_LIGHT="C5CECE"
ACC="93D9C7"
GOLD2="EAC58A"
WHITE="FFFFFF"
from pptx.oxml.xmlchemy import OxmlElement as PptxElement

def tx(s,x,y,w,h,t,size=24,color=BODY,bold=False,align=PP_ALIGN.LEFT,valign=MSO_ANCHOR.TOP):
    return add_text(s,x,y,w,h,t,size,color,bold,align=align,valign=valign,margin=.035)
def box(s,x,y,w,h,fill=PANEL):
    return add_rect(s,x,y,w,h,fill,False)
nav_return=[]
nav_targets=[]
# Keep image and pictogram geometry intact while widening surrounding layout.
WIDE=4/3
preserved={}
def preserve_cluster(s,start):
    shapes=list(s.shapes)[start:]
    if not shapes: return
    left=min(q.left for q in shapes)
    right=max(q.left+q.width for q in shapes)
    dx=round((left+right)/2*(WIDE-1))
    for q in shapes: preserved[q._element]=dx
def slide(n,title):
    s=prs.slides.add_slide(blank)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb=rgb(BG)
    box(s,0,0,10,1.12,HEADER)
    tx(s,.48,.16,8.54,.79,title,34,WHITE,True,valign=MSO_ANCHOR.MIDDLE)
    marker=tx(s,9.0,.32,.53,.44,f"{n:02d}",24,ACC,True,PP_ALIGN.RIGHT)
    nav_return.append(marker)
    # Native PowerPoint click-to-advance fade; no autoplay or excessive effects.
    transition=PptxElement("p:transition");transition.set("spd","med");transition.set("advClick","1")
    transition.append(PptxElement("p:fade"));s._element.append(transition)
    return s
def bullets(s,items,x=.65,y=1.65,w=8.65,h=4.8,size=26,gap=13):
    shape=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=shape.text_frame;tf.clear();tf.word_wrap=True
    tf.margin_left=Inches(.02);tf.margin_right=Inches(.02);tf.margin_top=Inches(.025);tf.margin_bottom=Inches(.025)
    for i,t in enumerate(items):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.space_before=Pt(0);p.space_after=Pt(gap);p.line_spacing=1.07
        pPr=p._p.get_or_add_pPr();pPr.set("marL",str(Inches(.33)));pPr.set("indent",str(-Inches(.30)))
        bc=PptxElement("a:buChar");bc.set("char","•");pPr.append(bc)
        run=p.add_run();run.text=t;run.font.name=FONT;run.font.size=Pt(size);run.font.color.rgb=rgb(BODY)
    return shape
def foot(s,t,color=MUTED_LIGHT,y=6.66):
    tx(s,.55,y,8.9,.52,t,24,color,False)
def line(s,x1,y1,x2,y2,color=ACC,width=2.4):
    q=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2))
    q.line.color.rgb=rgb(color);q.line.width=Pt(width);return q
def circle(s,x,y,d,color=PANEL2):
    return add_circle(s,x,y,d,color)
def glyph(s,x,y,d,kind):
    # Editable, custom pictograms (not third-party logos).
    start=len(s.shapes)
    circle(s,x,y,d,PANEL2);cx=x+d/2;cy=y+d/2
    if kind=="track":
        for i,h in enumerate([.20,.39,.56]):
            box(s,cx-.29+i*.22,cy+.28-h,.14,h,ACC)
    elif kind=="insight":
        pts=[(cx-.30,cy+.20),(cx-.13,cy-.10),(cx+.07,cy+.02),(cx+.30,cy-.25)]
        for i in range(len(pts)-1):line(s,*pts[i],*pts[i+1],ACC,2.7)
        for px,py in pts:circle(s,px-.045,py-.045,.09,ACC)
    elif kind=="act":
        q=s.shapes.add_shape(MSO_SHAPE.HEART,Inches(cx-.30),Inches(cy-.26),Inches(.60),Inches(.53));q.fill.solid();q.fill.fore_color.rgb=rgb(ACC);q.line.fill.background()
    elif kind=="lock":
        q=s.shapes.add_shape(MSO_SHAPE.ARC,Inches(cx-.18),Inches(cy-.34),Inches(.36),Inches(.40));q.fill.background();q.line.color.rgb=rgb(ACC);q.line.width=Pt(3);q.rotation=180
        box(s,cx-.28,cy-.08,.56,.34,ACC);circle(s,cx-.04,cy+.01,.08,BG)
    elif kind=="check":
        line(s,cx-.27,cy,cx-.06,cy+.18,ACC,3.5);line(s,cx-.06,cy+.18,cx+.28,cy-.22,ACC,3.5)
    elif kind=="data":
        q=s.shapes.add_shape(MSO_SHAPE.CAN,Inches(cx-.27),Inches(cy-.29),Inches(.54),Inches(.58));q.fill.solid();q.fill.fore_color.rgb=rgb(ACC);q.line.fill.background()
    else:
        tx(s,x+.08,y+.16,d-.16,d-.22,kind,32,ACC,True,PP_ALIGN.CENTER,MSO_ANCHOR.MIDDLE)
    preserve_cluster(s,start)
def phone(s,name,x,y,w,h):
    start=len(s.shapes)
    path=ROOT/name
    with Image.open(path) as im: iw,ih=im.size
    sc=min(w/iw,h/ih);pw,ph=iw*sc,ih*sc
    # Neutral black device surround, not a coloured outline.
    add_rect(s,x+(w-pw)/2-.045,y+(h-ph)/2-.045,pw+.09,ph+.09,"333A3C",True)
    s.shapes.add_picture(str(path),Inches(x+(w-pw)/2),Inches(y+(h-ph)/2),width=Inches(pw),height=Inches(ph))
    preserve_cluster(s,start)
def logo(s,key,x,y,w=.64,h=.64):
    start=len(s.shapes)
    # Devicon project marks; version pinned. Keep their original artwork.
    import cairosvg
    names={"react":"react/react-original.svg","typescript":"typescript/typescript-original.svg","python":"python/python-original.svg","android":"android/android-original.svg","github":"github/github-original.svg","expo":"expo/expo-original.svg","sqlite":"sqlite/sqlite-original.svg","scikit":"scikitlearn/scikitlearn-original.svg","flask":"flask/flask-original.svg"}
    path=ROOT/f"devicon-{key}.png"
    if not path.exists():
        url="https://cdn.jsdelivr.net/gh/devicons/devicon@v2.17.0/icons/"+names[key]
        response=requests.get(url,timeout=15);response.raise_for_status()
        cairosvg.svg2png(bytestring=response.content,write_to=str(path),output_width=160,output_height=160)
    if key in ("expo","github","flask"):
        add_rect(s,x-.035,y-.035,w+.07,h+.07,"E8ECEB",True)
    s.shapes.add_picture(str(path),Inches(x),Inches(y),width=Inches(w),height=Inches(h))
    preserve_cluster(s,start)
def metric(s,x,y,w,value,label):
    box(s,x,y,w,1.93,PANEL)
    tx(s,x+.20,y+.12,w-.4,.78,value,40,ACC,True)
    tx(s,x+.20,y+1.03,w-.4,.76,label,24,BODY)
def heading(s,x,y,w,t):
    tx(s,x,y,w,.57,t,26,ACC,True)
def jump(s,x,y,w,h,label,target=None,url=None):
    q=box(s,x,y,w,h,PANEL2)
    labelshape=tx(s,x+.06,y+.035,w-.12,h-.07,label,24,ACC,True,PP_ALIGN.CENTER,MSO_ANCHOR.MIDDLE)
    for shape in (q,labelshape):
        if url: shape.click_action.hyperlink.address=url
        elif target is not None: nav_targets.append((shape,target))
    return labelshape

def arrow(s,x,y,w=.45,h=.32):
    q=s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,Inches(x),Inches(y),Inches(w),Inches(h));q.fill.solid();q.fill.fore_color.rgb=rgb(ACC);q.line.fill.background()
    return q

s=slide(1,"Mood Insight AI")
tx(s,.53,1.48,5.95,2.60,"Explainable, privacy-preserving mood pattern detection and activity recommendation",32,WHITE,True)
box(s,.53,4.23,5.87,1.75,PANEL)
tx(s,.74,4.34,5.45,1.60,"Dihan Hossain Rudro\nStudent number: 2410356\nSupervisor: Reza moasei",24,BODY)
phone(s,"android-today.png",6.67,1.44,2.80,4.90)
tx(s,.55,6.43,8.9,.53,"CPS6001  |  December 2026",24,ACC,True)

s=slide(2,"Project overview")
for i,(ic,h,d) in enumerate([("track","Track","Mood, sleep, movement and stress"),("insight","Understand","Personal patterns from recorded days"),("act","Act","Wellbeing activities with reasons")]):
    x=.55+i*3.03
    glyph(s,x+.86,1.51,1.13,ic)
    tx(s,x,2.81,2.84,.61,h,30,WHITE,True,PP_ALIGN.CENTER)
    tx(s,x+.12,3.58,2.60,1.40,d,26,BODY,False,PP_ALIGN.CENTER)
    if i<2:arrow(s,x+2.60,2.02,.55,.30)
tx(s,.55,5.25,8.9,.52,"Explore the presentation",26,WHITE,True)
for i,(label,target) in enumerate([("Research",4),("Method",6),("Results",8),("App demo",11)]):
    jump(s,.55+i*2.27,5.88,2.10,.76,label,target=target)
foot(s,"Click a section; click slide number to return.",y=6.85)

s=slide(3,"Background & motivation")
tx(s,.57,1.45,8.86,.59,"National mental health statistics (ABS)",26,WHITE,True)
for i,(v,label) in enumerate([(42.9,"Lifetime mental disorder"),(21.5,"12-month mental disorder"),(17.2,"12-month anxiety disorder")]):
    y=2.18+i*1.12
    tx(s,.57,y,1.78,.69,f"{v:.1f}%",31,ACC,True)
    tx(s,2.51,y+.01,6.72,.53,label,24,BODY)
    box(s,2.54,y+.62,6.60,.18,PANEL)
    box(s,2.54,y+.62,6.60*v/100,.18,ACC)
tx(s,.57,5.78,8.84,.56,"Need: personal relevance and privacy.",26,WHITE,True)
foot(s,"ABS 2020–2022 • Ages 16–85 • Population statistics")

s=slide(4,"Research questions & gap")
for i,(n,h,d) in enumerate([("RQ1","Prediction","Can interpretable models predict next-day mood from daily logs?"),("RQ2","Explanation","Are personal explanations more useful than generic advice?")]):
    y=1.54+i*2.38
    box(s,.55,y,8.90,2.12,PANEL)
    tx(s,.77,y+.18,1.36,.71,n,34,ACC,True)
    tx(s,2.25,y+.14,6.95,.60,h,28,WHITE,True)
    tx(s,2.25,y+.88,6.95,1.10,d,26,BODY)
foot(s,"Evaluate with approved participant data")

s=slide(5,"Aim & objectives")
box(s,.55,1.47,8.90,1.15,PANEL2)
tx(s,.78,1.62,8.44,.88,"Aim: explain personal mood patterns and recommend activities.",28,ACC,True)
bullets(s,["Review literature and ethics","Collect consented daily logs","Compare interpretable ML models","Generate explainable recommendations","Evaluate with 30+ participants (planned)"],y=2.92,h=3.87,size=26,gap=12)

s=slide(6,"Methodology & scope")
tx(s,.55,1.43,8.9,.57,"Research-to-prototype workflow",26,WHITE,True)
for i,(n,ic,h,d) in enumerate([("01","data","Review","Literature & ethics"),("02","track","Prepare","Consented records"),("03","insight","Build","Features & ML"),("04","check","Evaluate","App & user study")]):
    x=.55+i*2.27
    glyph(s,x+.52,2.14,1.05,ic)
    tx(s,x,3.35,2.10,.51,n,24,ACC,True,PP_ALIGN.CENTER)
    tx(s,x,3.96,2.10,.60,h,28,WHITE,True,PP_ALIGN.CENTER)
    tx(s,x+.05,4.68,2.00,1.26,d,24,BODY,False,PP_ALIGN.CENTER)
    if i<3:arrow(s,x+1.92,2.52,.42,.27)
box(s,.55,6.28,8.9,.75,PANEL2)
tx(s,.72,6.40,8.56,.50,"External benchmark complete; user study planned.",24,ACC,True,PP_ALIGN.CENTER)

s=slide(7,"System architecture")
# App-local trust boundary and separately labelled optional research API.
tx(s,.60,1.39,5.65,.52,"On-device",26,ACC,True)
for i,(key,title) in enumerate([("react","React Native / Expo"),("typescript","TypeScript insights"),("sqlite","SQLCipher + SecureStore")]):
    y=2.01+i*1.13
    box(s,.60,y,5.80,.93,PANEL)
    logo(s,key,.78,y+.15,.62,.62)
    if key=="react":logo(s,"expo",5.59,y+.15,.58,.58)
    tx(s,1.58,y+.14,3.91 if key=="react" else 4.60,.68,title,24,WHITE,True,valign=MSO_ANCHOR.MIDDLE)
    if i<2:line(s,3.50,y+.93,3.50,y+1.13,ACC,2)
box(s,6.70,2.63,2.75,2.50,PANEL2)
logo(s,"flask",6.90,2.83,.63,.63)
tx(s,7.71,2.86,1.53,.54,"Flask",25,ACC,True)
tx(s,6.90,3.64,2.32,1.25,"Optional API\nExplicit consent",24,BODY)
line(s,6.4,3.50,6.70,3.50,MUTED_LIGHT,1.8)
box(s,.60,5.77,8.85,.94,PANEL)
logo(s,"python",.77,5.92,.62,.62)
logo(s,"scikit",1.58,5.92,.62,.62)
tx(s,2.40,5.99,6.80,.55,"Separate research pipeline",26,WHITE,True)
foot(s,"Local vault stays on the phone.",y=6.87)

s=slide(8,"Real data & feature engineering")
tx(s,.55,1.43,8.9,.57,"PMData (2020) • 16 real participants",26,WHITE,True)
# Data filtering funnel: observed counts, not illustrative numbers.
for i,(v,lab) in enumerate([("1,747","Raw reports"),("1,728","Valid days"),("1,420","Next-day pairs")]):
    x=.55+i*3.03
    box(s,x,2.07,2.85,1.30,PANEL)
    tx(s,x+.13,2.15,2.59,.60,v,32,ACC,True,PP_ALIGN.CENTER)
    tx(s,x+.10,2.84,2.65,.47,lab,24,BODY,False,PP_ALIGN.CENTER)
    if i<2:arrow(s,x+2.78,2.57,.37,.24)
heading(s,.56,3.67,8.89,"Target mood distribution (n = 1,420)")
for i,(m,count) in enumerate([(1,13),(2,102),(3,890),(4,391),(5,24)]):
    y=4.33+i*.42
    tx(s,.57,y,1.22,.40,f"Mood {m}",24,BODY)
    box(s,1.95,y+.09,5.81,.17,PANEL)
    box(s,1.95,y+.09,5.81*count/890,.17,ACC if m==3 else MUTED_LIGHT)
    tx(s,7.92,y,1.5,.40,str(count),24,WHITE,True,PP_ALIGN.RIGHT)
tx(s,.56,6.55,6.74,.60,"Class imbalance • External cohort",24,GOLD2,True)
jump(s,7.43,6.53,2.02,.64,"Data source",url="https://datasets.simula.no/pmdata/")

s=slide(9,"Real-data model results")
# Four model rows and one persistence baseline, aligned numeric columns.
box(s,.54,1.42,8.92,.72,PANEL2)
for x,w,t in [(.70,4.0,"Model"),(4.75,2.18,"Unseen user"),(7.02,2.25,"Time split")]:
    tx(s,x,1.53,w,.50,t,24,ACC,True,PP_ALIGN.LEFT if x<1 else PP_ALIGN.CENTER)
for i,(m,g,t) in enumerate([("Logistic regression","63.52%","74.91%"),("Decision tree","67.18%","73.88%"),("Random forest","67.46%","73.88%"),("MLP","66.41%","73.88%"),("Previous mood","68.80%","72.16%")]):
    y=2.16+i*.58
    if i%2==0:box(s,.54,y,8.92,.56,PANEL)
    tx(s,.70,y+.04,4.0,.50,m,24,BODY)
    tx(s,4.75,y+.04,2.18,.50,g,24,GOLD2 if i==4 else BODY,i==4,PP_ALIGN.CENTER)
    tx(s,7.02,y+.04,2.25,.50,t,24,ACC if i==0 else BODY,i==0,PP_ALIGN.CENTER)
# Two measured horizontal bars (0–100%, same scale).
for i,(name,val,col) in enumerate([("App model",75.83,ACC),("Baseline",76.25,GOLD2)]):
    y=5.25+i*.61
    tx(s,.58,y,2.24,.50,name,24,BODY)
    box(s,2.95,y+.08,4.66,.26,PANEL)
    box(s,2.95,y+.08,4.66*val/100,.26,col)
    tx(s,7.78,y,1.62,.50,f"{val:.2f}%",24,col,True,PP_ALIGN.RIGHT)
tx(s,.55,6.64,6.67,.70,"App below baseline; 80% target unmet.",24,GOLD2,True)
jump(s,7.43,6.59,2.02,.64,"ML evidence",url="https://github.com/RlM100always/Mood-Insight-AI/blob/main/research/PMDATA_EXTERNAL_RESULTS.json")

s=slide(10,"Explainability & recommendations")
tx(s,.56,1.44,8.89,.54,"Local reasoning and recommendation loop",26,WHITE,True)
for i,(ic,h,d) in enumerate([("track","Observe","Recorded mood, sleep and movement"),("insight","Explain","Personal patterns; enough history required"),("act","Recommend","Activity ranking by context and time")]):
    x=.55+i*3.03
    glyph(s,x+.87,2.07,1.10,ic)
    tx(s,x,3.36,2.85,.57,h,26,ACC,True,PP_ALIGN.CENTER)
    tx(s,x+.12,4.05,2.61,1.47,d,24,BODY,False,PP_ALIGN.CENTER)
    if i<2:arrow(s,x+2.61,2.48,.55,.29)
box(s,.55,5.78,8.90,.90,PANEL2)
glyph(s,.75,5.88,.66,"check")
tx(s,1.62,5.98,7.57,.55,"Feedback is stored locally for future ranking.",24,WHITE,True)
foot(s,"No diagnosis or causal claim.",y=6.88)

s=slide(11,"Android: saved check-in")
phone(s,"android-edit-return.png",.65,1.45,3.56,5.18)
heading(s,4.62,1.69,4.78,"Observed QA output")
bullets(s,["One saved mood: 3/5","One-day streak","Encrypted journal entry editable"],x=4.62,y=2.44,w=4.78,h=2.84,size=26,gap=13)
box(s,4.60,5.46,4.80,.82,PANEL2)
tx(s,4.78,5.58,4.43,.60,"Controlled emulator test",24,ACC,True)
foot(s,"QA input only; not participant research.")

s=slide(12,"Android: activities & journal")
# Two side-by-side evidence sections with a phone and a concise explanatory caption.
box(s,.55,1.45,4.35,5.19,PANEL)
box(s,5.10,1.45,4.35,5.19,PANEL)
phone(s,"android-activities-qa.png",.67,1.62,2.12,4.77)
phone(s,"android-journal-qa.png",5.22,1.62,2.12,4.77)
tx(s,2.87,1.90,1.88,.91,"Activity suggestion",26,ACC,True)
bullets(s,["Context-aware activity","Guided steps"],x=2.87,y=3.05,w=1.88,h=2.64,size=24,gap=12)
tx(s,7.42,1.90,1.88,.91,"Saved mood record",26,ACC,True)
bullets(s,["Recorded QA mood","Private journal"],x=7.42,y=3.05,w=1.88,h=2.64,size=24,gap=12)
foot(s,"Real app output from controlled test input.",y=6.86)

s=slide(13,"Android: insights & progress")
phone(s,"android-patterns.png",.52,1.47,3.27,4.74)
phone(s,"android-progress-qa.png",3.81,1.47,3.27,4.74)
box(s,7.19,1.75,2.26,3.92,PANEL2)
tx(s,7.35,1.96,1.93,1.03,"30",43,ACC,True,PP_ALIGN.CENTER)
tx(s,7.36,3.03,1.92,2.33,"Eligible daily pairs needed",24,BODY,False,PP_ALIGN.CENTER)
tx(s,.59,6.30,3.12,.53,"Prediction withheld",24,WHITE,True,PP_ALIGN.CENTER)
tx(s,3.89,6.30,3.12,.53,"QA progress",24,WHITE,True,PP_ALIGN.CENTER)
foot(s,"No live prediction; controlled QA only.",y=6.92)

s=slide(14,"Android: encrypted backup")
phone(s,"android-backup-export.png",.59,1.43,3.37,4.71)
phone(s,"android-backup-restore.png",4.00,1.43,3.37,4.71)
glyph(s,7.86,1.53,1.08,"lock")
tx(s,7.52,2.82,1.86,.79,"Protected vault",24,ACC,True,PP_ALIGN.CENTER)
tx(s,7.52,3.76,1.86,1.83,"Wrong passphrase rejected",24,BODY,False,PP_ALIGN.CENTER)
tx(s,.62,6.22,3.31,.54,"Export prepared",24,ACC,True,PP_ALIGN.CENTER)
tx(s,4.03,6.22,3.31,.54,"Restore complete",24,ACC,True,PP_ALIGN.CENTER)
foot(s,"Real backup QA output; test records only.",y=6.88)

s=slide(15,"Progress & verification")
logo(s,"android",.62,1.55,.74,.74)
heading(s,1.59,1.67,7.75,"Verified Android emulator tests")
bullets(s,["Check-in save and restart persistence","Activity completion and backup restore","Wrong passphrase / corruption rejected"],x=.70,y=2.55,h=2.18,size=25,gap=9)
box(s,.55,5.12,8.90,1.31,PANEL)
tx(s,.76,5.24,2.01,.63,"Open items",25,GOLD2,True)
tx(s,2.98,5.23,6.19,1.04,"Tab-bar overlap; iOS acceptance; security checks",24,BODY)
logo(s,"github",.62,6.60,.57,.57)
tx(s,1.38,6.68,5.70,.50,"Android run 48133411793",24,MUTED_LIGHT)
jump(s,7.38,6.57,2.07,.65,"Test logs",url="https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793")

s=slide(16,"Challenges & limitations")
for i,(h,d) in enumerate([("Data access","Target cohort approval"),("iOS","Functional and device checks"),("Security","Dependency audit remediation"),("Research","80% accuracy target not met")]):
    x=.55+(i%2)*4.55;y=1.51+(i//2)*2.32
    box(s,x,y,4.34,2.06,PANEL)
    tx(s,x+.24,y+.18,3.86,.66,h,28,ACC,True)
    tx(s,x+.24,y+.95,3.86,.94,d,24,BODY)
foot(s,"Research validation remains open",GOLD2)

s=slide(17,"Next steps & timeline")
tx(s,.56,1.42,8.88,.57,"Planned research schedule",26,WHITE,True)
# Gantt-style visual, month-level dates match the proposal's stated ranges.
for i,month in enumerate(["Dec","Jan","Feb","Mar","Apr","May"]):
    tx(s,4.04+i*.89,2.16,.85,.48,month,24,MUTED_LIGHT,True,PP_ALIGN.CENTER)
for i,(label,start,end) in enumerate([("Ethics & data access",0,2),("ML evaluation",1,3),("App integration",2,4),("User study & report",4,5)]):
    y=2.83+i*.87
    tx(s,.56,y,3.42,.64,label,25,BODY,True)
    for j in range(6):box(s,4.04+j*.89,y+.12,.84,.38,PANEL)
    for j in range(start,end+1):box(s,4.04+j*.89,y+.12,.84,.38,ACC if i<3 else GOLD2)
foot(s,"Proposal schedule • December 2026 – May 2027")

s=slide(18,"Conclusion & discussion")
for i,(ic,h,d) in enumerate([("check","Built","Native tracking, journal and activities"),("lock","Private","Encrypted data and opt-in sharing"),("insight","Next","Cohort validation and user study")]):
    y=1.45+i*1.32
    glyph(s,.58,y,.95,ic)
    tx(s,1.74,y+.05,2.15,.63,h,28,ACC,True)
    tx(s,3.98,y+.05,5.45,.98,d,25,BODY)
box(s,.55,5.72,8.90,1.06,PANEL2)
tx(s,.76,5.90,8.48,.76,"Can private insights improve usefulness?",28,WHITE,True,PP_ALIGN.CENTER)
# Resolve internal slide links after all slides exist.
for marker in nav_return:
    marker.click_action.target_slide=prs.slides[1]
for shape,target in nav_targets:
    shape.click_action.target_slide=prs.slides[target-1]


# Reflow every editable component into the 13.333 x 7.5 inch canvas.
# Original images and multi-shape icons keep their exact proportions.
for page in prs.slides:
    for q in page.shapes:
        if q._element in preserved:
            q.left=int(q.left+preserved[q._element])
        else:
            q.left=round(q.left*WIDE)
            q.width=round(q.width*WIDE)

# Metadata and save
prs.core_properties.title="Mood Insight AI — Thesis Progress Presentation"
prs.core_properties.subject="CPS6001 thesis progress presentation based on supplied proposal and repository implementation"
prs.core_properties.author="Student"
prs.core_properties.keywords="Mood Insight AI, explainable AI, privacy, mood tracking, wellbeing"
prs.save(PPT_OUT)
print("PPTX saved",PPT_OUT,os.path.getsize(PPT_OUT),"slides",len(prs.slides))
speech = [
("Slide 1 — Title", "0:35", """Good morning. Today I am presenting my thesis progress project, Mood Insight AI. The project explores how a mobile wellbeing application can use explainable machine learning to identify personal mood patterns and suggest relevant activities. The main design priorities are personal relevance, understandable recommendations and privacy. I will first explain the research problem and objectives, then show the system architecture and the parts already implemented in the mobile application. I will also separate current software progress from the research work that is still planned. This distinction matters because a working prototype does not, by itself, prove model accuracy or user benefit."""),
("Slide 2 — Project overview", "0:55", """Mood Insight AI follows a simple cycle. First, a person records a mood check-in and may add details such as sleep, movement and stress. Second, the application looks for patterns in the entries that the person has actually recorded. Third, it can offer a small set of wellbeing activities with a reason, a difficulty level and an estimated duration. The current mobile app is designed to work locally by default. This means a user can use the main tracking, journal and insight features without creating an account or sending their records to a server. The system is a wellbeing support tool, not a diagnostic application."""),
("Slide 3 — Background and motivation", "1:05", """The project addresses the proposal's concern that generic wellbeing advice may not suit individual needs. For verified population-level context, the National Study of Mental Health and Wellbeing 2020–2022 reports that 42.9 per cent of people aged 16 to 85 had experienced a mental disorder during their lifetime, 21.5 per cent had experienced one in the preceding 12 months, and 17.2 per cent had experienced an anxiety disorder in that period. These figures were published by ABS in 2023. They describe the population, not users of this application, and cannot train or validate a daily mood model. Our research focuses on personal relevance, understandable recommendations and privacy."""),
("Slide 4 — Research questions and gap", "0:55", """The study is guided by two research questions. The first asks how accurately interpretable models can identify personal mood patterns and predict next-day mood using self-reported sleep, exercise and stress information. The proposal also includes a less interpretable neural network as a comparison baseline. The second question asks whether on-device, pattern-based explanations are more helpful and reliable for activity recommendations than generic explanations. The gap identified in the proposal is that technical prediction performance is often discussed separately from explanation usefulness and privacy. This project aims to consider those aspects together. These questions still need to be tested with suitable real participant data and a user evaluation."""),
("Slide 5 — Aim and objectives", "0:55", """The overall aim is to build an explainable AI tool that detects personal mood patterns and recommends wellbeing exercises based on those patterns. The proposal sets out five main objectives. First, review research on mood modelling, explainable AI and privacy-preserving systems. Second, collect authentic mood records from volunteers who have given informed consent, subject to ethics approval. Third, engineer features and compare the selected machine-learning models. Fourth, create a recommendation system that returns three activities with a reason, difficulty and duration. Finally, integrate the module into the mobile application and evaluate technical performance and user perception with at least 30 participants. These are research objectives; several still depend on approvals and data access."""),
("Slide 6 — Methodology and project scope", "1:00", """The project combines software development with a planned research evaluation. The proposal uses two-week agile development sprints, with a working increment and code review at the end of each sprint. The work is organised around literature and requirements, data preparation, model development, recommendation design, application integration and evaluation. The current codebase uses React Native and Expo for the native mobile application, TypeScript for on-device logic, SQLCipher for encrypted local storage, and an optional Flask service. Python and scikit-learn are used in the separate research model pipeline. GitHub is used for version control and automated checks. A key scope decision is that the optional Flask service is not required for normal offline use."""),
("Slide 7 — System architecture", "1:05", """The architecture has changed as the prototype has developed. In the current implementation, the React Native application handles the user interface and local workflows. TypeScript modules calculate personal summaries and rank activities. Mood entries and activity records are stored in a local SQLite database protected by SQLCipher, with the database key held through the device's secure storage. There is also an optional Flask API. It is a separate developer-operated service, not a server that can directly read the phone's encrypted database. The mobile user must open the optional bridge and choose to send a numerical entry. Journal notes and context tags are not automatically uploaded. Research model training remains a separate process using approved data in a controlled environment."""),
("Slide 8 — Data and feature engineering", "1:00", """I used PMData, a published non-commercial research dataset from Thambawita and colleagues in 2020. It includes real daily observations collected over roughly five months from sixteen people. The successful run retrieved forty-eight source files from a pinned mirror because selective access to the original archive was unavailable. From 1,747 wellness reports, the pipeline excluded three invalid mood or date rows and sixteen repeated calendar-day rows, leaving 1,728 unique days. There were 1,420 complete next-day pairs. The target mood distribution is highly imbalanced: 13 in class one, 102 in class two, 890 in class three, 391 in class four and 24 in class five. This is why accuracy must be interpreted alongside macro F1. Mood and sleep came from the wellness reports. The stress rating was reversed to match the app scale, and Fitbit moderate plus vigorous activity minutes were used as a movement proxy, not as self-reported exercise. Missing predictors were not invented. This external cohort is not the target population proposed for validation."""),
("Slide 9 — Machine-learning strategy", "1:15", """The table reports real held-out accuracies from the benchmark run on 9 December 2026. Leave-one-participant-out testing gave 63.52 per cent for logistic regression, 67.18 for decision tree, 67.46 for random forest and 66.41 for MLP. The previous-mood baseline was 68.80 per cent, higher than each learned model. In the within-participant chronological split, logistic regression reached 74.91 per cent versus 72.16 per cent for persistence, but its macro F1 was lower, 0.289 versus 0.351. I also ran the actual TypeScript model used in the app against these real histories outside the native interface. Twelve people had evaluable histories and provided 240 held-out pairs. Its accuracy was 75.83 per cent versus 76.25 per cent for its majority baseline; its mean absolute error was 0.25 versus 0.2375. Two histories passed the app's gate, ten did not and four lacked variation. These results are exploratory; no population model is being deployed."""),
("Slide 10 — Explainability and recommendations", "0:55", """The recommendation system is designed to make each suggestion understandable. It can return three activities and show why an option may fit, how difficult it is and how long it may take. The current activity library contains guided routines for situations such as overthinking, stress, low motivation, loneliness, sleep difficulty, conflict and money worries. Ranking can consider the user's selected focus, available time, recent check-ins and earlier feedback. The app can also record whether an activity was helpful and, optionally, a mood score after completing it. These records can inform future ranking. The explanations are descriptive. A pattern in a person's entries does not prove that one factor caused a mood change, and the application does not diagnose a condition."""),
("Slide 11 — Prototype: daily check-in", "0:50", """This is a genuine Android emulator capture after a controlled check-in, rather than an invented mockup. The test saved a mood of three out of five and the dashboard shows one recorded day. The native test also confirmed that the journal entry was editable and persisted across a process restart. These are software QA inputs, not participant research."""),
("Slide 12 — Prototype: activities and journal", "0:55", """These two screenshots come from the same native emulator run. The activity screen shows a suggested small action, and the journal shows the recorded QA mood. The test logs separately confirm that the guided activity was completed and that the feedback control accepted a tap. A tap does not by itself establish that feedback persisted or that the recommendation was effective. The inputs are controlled test records, not research data."""),
("Slide 13 — Prototype: insights and progress", "0:55", """The Patterns screen deliberately withholds a prediction when there is insufficient personal history. The current app requires at least thirty eligible consecutive-day pairs, sufficient variation and an improvement over a baseline. The Progress screenshot shows a single QA check-in. The native app has not yet displayed a validated prediction for a real participant. The external benchmark ran the exact personal model code offline and should be presented separately."""),
("Slide 14 — Privacy, security and optional backend", "1:05", """These native screenshots show encrypted backup creation and successful restore using controlled test records. The log also confirms wrong-passphrase and tampered-backup rejection and preservation of an existing same-day record. The application uses SQLCipher and a key protected by the platform's secure storage. These functional tests do not substitute for an independent cryptographic audit or physical-device and iOS acceptance."""),
("Slide 15 — Progress and verification", "1:15", """The screenshots and functional evidence are from Android run 48133411793, artifact 16200459289, on 8 December 2026. The original PNGs were matched by SHA-256 to the embedded presentation images. The run verified check-in save, journal editing, restart persistence, activity completion, native storage diagnostics and backup export and restoration. The visual review identified Android navigation overlap, so the screenshots are authentic but not full visual acceptance. iOS functional verification remains incomplete and the security checks require release-level verification. The PMData real-data experiment is independent of these QA inputs."""),
("Slide 16 — Challenges and limitations", "1:05", """The external real-data experiment is complete, but its small sports-logging cohort does not establish validity for the target population or clinical use. Most next-day observations fall in mood classes three and four. The app model did not beat its baseline in aggregate, and the pooled models did not outperform persistence in unseen-person accuracy. A suitable approved target cohort is still needed for the planned research. The physical-device checks, independent security assessment and user study remain separate requirements. No clinical benefit or causal effect of recommendations has been established."""),
("Slide 17 — Next steps and timeline", "1:00", """The proposal schedules the project from December 2026 to May 2027. The immediate work is to refine the research protocol and ethics application. From December to February, the plan is to secure consented data access and prepare the cleaning pipeline. From January to March, feature engineering and model comparison are planned. The recommendation and explanation engine is scheduled from late February to early April, followed by application integration and security checks through April. The proposal then allows time from mid-April to May for a user study with at least 30 participants, analysis and the final report. In parallel, the current software blockers need attention: full iOS functional testing, dependency remediation and physical-device checks."""),
("Slide 18 — Conclusion and discussion", "0:45", """Mood Insight AI has a native mobile prototype with mood tracking, personal summaries, activities, a journal and encrypted local storage. The external PMData benchmark provides actual research measurements and shows where prediction remains limited. The app's own learner did not beat its simple baseline overall. That is a useful negative result, not evidence of a validated forecast. The next stage is target-cohort validation and a user study under the appropriate approval and consent conditions. Thank you.""")
]

references = [
"Screenshot evidence audit: https://github.com/RlM100always/Mood-Insight-AI/blob/main/presentations/THESIS_EVIDENCE_AUDIT.md",
"Android evidence: https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793/artifacts/16200459289",
"Technology logos: Devicon v2.17.0 (https://github.com/devicons/devicon), including React, Expo, TypeScript, SQLite, Flask, Python, scikit-learn, Android and GitHub. SQLite logo identifies the database technology family, not a SQLCipher brand mark.",
"Thambawita, V. et al. (2020). PMData: A Sports Logging Dataset. ACM MMSys. https://doi.org/10.1145/3339825.3394926 (CC BY-NC 4.0).",
"External benchmark evidence, 9 December 2026: https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48224807985",
"Baumel, A., Muench, F., Edan, S. and Kane, J.M. (2019). ‘Objective user engagement with mental health apps: systematic search and panel-based usage analysis’. Journal of Medical Internet Research, 21(9), e14567.",
"Breiman, L. (2001). ‘Random forests’. Machine Learning, 45(1), pp. 5–32.",
"Doshi-Velez, F. and Kim, B. (2017). ‘Towards a rigorous science of interpretable machine learning’. arXiv:1702.08608.",
"Graham, S. et al. (2019). ‘Artificial intelligence for mental health and mental illnesses: an overview’. Current Psychiatry Reports, 21(11), p. 116.",
"Lundberg, S.M. and Lee, S.-I. (2017). ‘A unified approach to interpreting model predictions’. Advances in Neural Information Processing Systems, 30, pp. 4765–4774.",
"McMahan, B. et al. (2017). ‘Communication-efficient learning of deep networks from decentralized data’. Proceedings of AISTATS, 54, pp. 1273–1282.",
"Mohr, D.C., Zhang, M. and Schueller, S.M. (2017). ‘Personal sensing: understanding mental health using ubiquitous sensors and machine learning’. Annual Review of Clinical Psychology, 13, pp. 23–47.",
"Pedregosa, F. et al. (2011). ‘Scikit-learn: machine learning in Python’. Journal of Machine Learning Research, 12, pp. 2825–2830.",
"Ribeiro, M.T., Singh, S. and Guestrin, C. (2016). ‘Why should I trust you?: explaining the predictions of any classifier’. Proceedings of the 22nd ACM SIGKDD Conference, pp. 1135–1144.",
"Rudin, C. (2019). ‘Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead’. Nature Machine Intelligence, 1(5), pp. 206–215.",
"Torous, J. et al. (2021). ‘The growing field of digital psychiatry: current evidence and the future of apps, social media, chatbots, and virtual reality’. World Psychiatry, 20(3), pp. 318–335.",
"ABS (2023). National Study of Mental Health and Wellbeing, 2020–2022. https://www.abs.gov.au/statistics/health/mental-health/national-study-mental-health-and-wellbeing/2020-2022"
]

doc=Document()
sec=doc.sections[0]
sec.top_margin=DInches(.72); sec.bottom_margin=DInches(.72)
sec.left_margin=DInches(.85); sec.right_margin=DInches(.85)
# default style
style=doc.styles["Normal"]
style.font.name="Times New Roman"; style.font.size=DPt(12); style.font.color.rgb=DRGBColor(35,45,55)
style._element.rPr.rFonts.set(qn("w:eastAsia"),"Times New Roman")
style.paragraph_format.space_after=DPt(7)
style.paragraph_format.line_spacing=1.12
for stylename in ["Title","Heading 1","Heading 2"]:
    st=doc.styles[stylename]
    st.font.name="Times New Roman"
    st._element.rPr.rFonts.set(qn("w:eastAsia"),"Times New Roman")
doc.styles["Title"].font.size=DPt(26); doc.styles["Title"].font.bold=True
doc.styles["Heading 1"].font.size=DPt(18); doc.styles["Heading 1"].font.bold=True
doc.styles["Heading 1"].font.color.rgb=DRGBColor(35,83,77)
doc.styles["Heading 2"].font.size=DPt(14); doc.styles["Heading 2"].font.bold=True
doc.styles["Heading 2"].font.color.rgb=DRGBColor(35,83,77)

# Title page
p=doc.add_paragraph()
p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("MOOD INSIGHT AI"); r.bold=True; r.font.name="Times New Roman"; r.font.size=DPt(28); r.font.color.rgb=DRGBColor(31,62,76)
p=doc.add_paragraph()
p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("Thesis Progress Presentation — Speaker Script"); r.font.name="Times New Roman"; r.font.size=DPt(18); r.font.color.rgb=DRGBColor(47,98,91)
doc.add_paragraph("")
p=doc.add_paragraph()
p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("CPS6001"); r.bold=True; r.font.size=DPt(14); r.font.name="Times New Roman"
p=doc.add_paragraph()
p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("Target speaking time: approximately 15–20 minutes"); r.font.size=DPt(12); r.font.name="Times New Roman"
doc.add_paragraph("")
for line in ["Student: Dihan Hossain Rudro","Student number: 2410356","Supervisor: Reza moasei","Presentation date: December 2026"]:
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(line); r.font.name="Times New Roman"; r.font.size=DPt(12)
doc.add_page_break()

# Short presenter guidance
doc.add_heading("Before presenting", level=1)
p=doc.add_paragraph("The screenshots are actual Android emulator captures from run 48133411793, artifact 16200459289, on 8 December 2026. Empty-state and controlled QA screenshots are explicitly distinguished. They contain no participant research records and are not model prediction results. Android tab-bar overlap is a known visual defect.")
p=doc.add_paragraph("Keep the distinction between implemented software and planned research clear. The population figures are from the ABS 2020–2022 study, published in 2023. The PMData benchmark reports real external-cohort measurements from run 48224807985, not target-cohort validation or a user-study result. The app model did not outperform its baseline. No clinical benefit is claimed.")
doc.add_page_break()

for heading, timing, body in speech:
    doc.add_heading(heading, level=1)
    p=doc.add_paragraph()
    r=p.add_run("Suggested time: "+timing)
    r.bold=True; r.font.name="Times New Roman"; r.font.size=DPt(11); r.font.color.rgb=DRGBColor(47,98,91)
    p=doc.add_paragraph(body)
    p.paragraph_format.keep_together=True
    # emphasize key caveat words only where present
    for run in p.runs:
        run.font.name="Times New Roman"; run.font.size=DPt(12)
    doc.add_paragraph("")

doc.add_page_break()
doc.add_heading("References", level=1)
for ref in references:
    p=doc.add_paragraph(ref, style="Normal")
    p.paragraph_format.left_indent=DInches(.25)
    p.paragraph_format.first_line_indent=DInches(-.25)
    p.paragraph_format.space_after=DPt(6)
# Add page number field to footer
for section in doc.sections:
    footer=section.footer
    p=footer.paragraphs[0]
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run=p.add_run("Mood Insight AI  •  CPS6001  |  Page ")
    run.font.name="Times New Roman"; run.font.size=DPt(9); run.font.color.rgb=DRGBColor(100,110,120)
    fldChar1=OxmlElement('w:fldChar'); fldChar1.set(qn('w:fldCharType'),'begin')
    instrText=OxmlElement('w:instrText'); instrText.set(qn('xml:space'),'preserve'); instrText.text=' PAGE '
    fldChar2=OxmlElement('w:fldChar'); fldChar2.set(qn('w:fldCharType'),'end')
    run._r.append(fldChar1); run._r.append(instrText); run._r.append(fldChar2)

doc.core_properties.title="Mood Insight AI — Presentation Speech"
doc.core_properties.subject="Slide-by-slide speaker script for CPS6001 thesis progress presentation"
doc.core_properties.author="Student"
doc.save(DOC_OUT)
total_words=sum(len(re.findall(r"\b[\w’'-]+\b",b)) for _,_,b in speech)
print("DOCX saved",DOC_OUT,os.path.getsize(DOC_OUT),"slides speech sections",len(speech),"speech words",total_words)

# Final black-layout build: caption separation verified.
