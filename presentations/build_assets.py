# Reproducible Mood Insight AI presentation builder.
# On GitHub Actions, screenshot inputs are downloaded from the exact recorded workflow artifacts.
from pathlib import Path
import os, re, requests, zipfile
from io import BytesIO

asset_dir = Path(os.environ.get("ASSET_DIR", "/mnt/data/mood_insight_build"))
asset_dir.mkdir(parents=True, exist_ok=True)
required_assets = [
    "android-today.png", "android-activities.png", "android-journal.png",
    "android-patterns.png", "android-progress.png", "android-privacy.png"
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

# All slides use a clean white canvas with a coloured title band.

prs=Presentation()
# Clear the 8 placeholder slides while retaining the supplied 4:3 page size and theme
sld_ids=prs.slides._sldIdLst
for sld_id in list(sld_ids):
    rId=sld_id.rId
    prs.part.drop_rel(rId)
    sld_ids.remove(sld_id)
prs.slide_width=Inches(10)
prs.slide_height=Inches(7.5)
blank=prs.slide_layouts[6]
SW,SH=prs.slide_width,prs.slide_height

# Navy visual system; editable 4:3 slides and genuine app screenshots.
BG="0F2747"
PANEL="193B5F"
PANEL2="153454"
HEADER="0A1D35"
BODY="F3F6FA"
ACCENT="72E0E0"
GOLD_LIGHT="F1CD87"
RULE="365774"
def tx(s,x,y,w,h,t,size=24,color=BODY,bold=False,align=PP_ALIGN.LEFT,valign=MSO_ANCHOR.MIDDLE):
    return add_text(s,x,y,w,h,t,size,color,bold,align=align,valign=valign,margin=.035)
def rect(s,x,y,w,h,color=PANEL):
    return add_rect(s,x,y,w,h,color,False)
def new_slide(n,title):
    s=prs.slides.add_slide(blank)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb=rgb(BG)
    rect(s,0,0,10,1.13,HEADER)
    rect(s,.0,.0,.12,1.13,ACCENT)
    tx(s,.52,.14,8.6,.83,title,32,WHITE,True)
    rect(s,.55,1.24,8.9,.035,ACCENT)
    rect(s,.55,7.12,8.9,.025,RULE)
    tx(s,8.6,7.14,.85,.33,f"{n:02d}",24,ACCENT,True,PP_ALIGN.RIGHT)
    return s
def note(s,t,y=6.4,color=ACCENT):
    rect(s,.55,y,.075,.53,color)
    tx(s,.78,y,8.67,.53,t,24,color,True)
def panel(s,x,y,w,h,head,body):
    rect(s,x,y,w,h,PANEL)
    rect(s,x,y,w,.055,ACCENT)
    tx(s,x+.23,y+.18,w-.46,.84,head,26,ACCENT,True)
    tx(s,x+.23,y+1.06,w-.46,h-1.22,body,24,BODY,False,PP_ALIGN.LEFT,MSO_ANCHOR.TOP)
def metric(s,x,y,w,num,label):
    rect(s,x,y,w,2.67,PANEL)
    rect(s,x,y,w,.06,ACCENT)
    tx(s,x+.1,y+.26,w-.2,.87,num,40,ACCENT,True,PP_ALIGN.CENTER)
    tx(s,x+.18,y+1.35,w-.36,1.08,label,24,BODY,False,PP_ALIGN.CENTER)
def phone(s,name,x,y,w,h,label):
    path=ROOT/name
    with Image.open(path) as im: iw,ih=im.size
    scale=min((w-.18)/iw,(h-.18)/ih)
    pw,ph=iw*scale,ih*scale
    px,py=x+(w-pw)/2,y+(h-ph)/2
    add_rect(s,px-.08,py-.08,pw+.16,ph+.16,"F3F6FA",True)
    s.shapes.add_picture(str(path), Inches(px), Inches(py), width=Inches(pw),height=Inches(ph))
    tx(s,x,y+h+.08,w,.55,label,24,BODY,True,PP_ALIGN.CENTER)
def row_item(s,y,num,text):
    rect(s,.58,y,.65,.58,PANEL)
    tx(s,.6,y,.61,.58,num,24,ACCENT,True,PP_ALIGN.CENTER)
    tx(s,1.46,y,7.92,.58,text,24,BODY)
    rect(s,1.46,y+.66,7.93,.02,RULE)

s=new_slide(1,"Mood Insight AI")
rect(s,.58,1.77,.09,2.25,ACCENT)
tx(s,.84,1.56,8.55,2.35,"Explainable, privacy-preserving mood pattern detection and activity recommendation",36,WHITE,True)
rect(s,.60,4.18,8.8,1.86,PANEL)
tx(s,.86,4.35,8.24,1.50,"Student: [Insert name]\nRegistration: [Insert]\nSupervisor: [Insert]",24,BODY)
tx(s,.61,6.30,8.72,.53,"CPS6001  |  December 2026",24,ACCENT,True)

s=new_slide(2,"Project overview")
for i,(head,body) in enumerate([("Track","Mood, sleep, movement and stress"),("Understand","Personal patterns from recorded days"),("Act","Wellbeing activities with reasons")]):
    y=1.58+i*1.48
    rect(s,.60,y,8.8,1.25,PANEL)
    tx(s,.82,y+.19,.65,.85,f"0{i+1}",28,ACCENT,True)
    tx(s,1.64,y+.15,2.55,.90,head,28,WHITE,True)
    tx(s,4.2,y+.12,4.94,.96,body,24,BODY)
note(s,"Local-first • non-clinical")

s=new_slide(3,"Background & motivation")
for i,(n,label) in enumerate([("42.9%","Lifetime mental disorder"),("21.5%","12-month mental disorder"),("17.2%","12-month anxiety disorder")]):
    metric(s,.55+i*3.02,1.76,2.85,n,label)
tx(s,.65,4.78,8.7,1.13,"ABS 2020–2022, ages 16–85.\nAustralian population statistics only.",24,BODY)
note(s,"Need: personal relevance and privacy")

s=new_slide(4,"Research questions & gap")
panel(s,.57,1.62,4.32,4.37,"RQ1 — Prediction","Can interpretable models predict next-day mood from daily logs?")
panel(s,5.11,1.62,4.32,4.37,"RQ2 — Explanation","Are personal explanations more useful than generic advice?")
note(s,"Evaluate with approved participant data")

s=new_slide(5,"Aim & objectives")
tx(s,.61,1.51,8.78,1.00,"Aim: explain personal mood patterns and recommend activities.",28,ACCENT,True)
for i,t in enumerate(["Review literature and ethics","Collect consented daily logs","Compare interpretable ML models","Generate explainable recommendations","Evaluate with 30+ participants (planned)"]):
    row_item(s,2.73+i*.80,f"0{i+1}",t)

s=new_slide(6,"Methodology & scope")
for i,(h,d) in enumerate([("01  Review","Literature and ethics"),("02  Prepare","Consented data and cleaning"),("03  Build","Features and model tests"),("04  Evaluate","App and user study")]):
    panel(s,.57+(i%2)*4.53,1.57+(i//2)*2.30,4.31,2.11,h,d)
note(s,"React Native • Python • SQLCipher")

s=new_slide(7,"System architecture")
for i,t in enumerate(["React Native / Expo interface","TypeScript insights + activity ranking","SQLCipher database + SecureStore key"]):
    y=1.58+i*1.19
    rect(s,.58,y,5.57,.99,PANEL)
    tx(s,.8,y+.09,5.13,.81,t,24,BODY,True)
    if i<2: add_arrow(s,3.36,y+.99,3.36,y+1.19,ACCENT,2)
panel(s,6.39,1.58,3.04,3.38,"Optional API","Flask bridge\nExplicit consent only")
rect(s,.58,5.27,8.85,.78,PANEL2)
tx(s,.8,5.31,8.41,.70,"Separate research pipeline: Python / scikit-learn",24,BODY)
note(s,"Local vault stays on the phone")

s=new_slide(8,"Real data & feature engineering")
for i,(n,label) in enumerate([("16","Participants"),("1,728","Valid mood days"),("1,420","Complete next-day pairs")]):
    metric(s,.55+i*3.02,1.71,2.85,n,label)
tx(s,.63,4.69,8.71,1.12,"PMData (2020): published real participant records.\nMood, sleep, activity and stress.",24,BODY)
note(s,"External cohort • CC BY-NC 4.0")

s=new_slide(9,"Real-data model results")
rect(s,.55,1.56,8.90,.69,HEADER)
tx(s,.72,1.59,4.12,.62,"Model",24,ACCENT,True)
tx(s,4.83,1.59,2.22,.62,"Unseen user",24,ACCENT,True,PP_ALIGN.CENTER)
tx(s,7.10,1.59,2.18,.62,"Time split",24,ACCENT,True,PP_ALIGN.CENTER)
for i,(name,group,temporal) in enumerate([("Logistic regression","63.52%","74.91%"),("Decision tree","67.18%","73.88%"),("Random forest","67.46%","73.88%"),("MLP","66.41%","73.88%"),("Previous mood","68.80%","72.16%")]):
    y=2.27+i*.58
    rect(s,.55,y,8.9,.56,PANEL if i%2==0 else PANEL2)
    tx(s,.72,y+.005,4.05,.55,name,24,BODY)
    tx(s,4.83,y+.005,2.22,.55,group,24,GOLD_LIGHT if i==4 else BODY,i==4,PP_ALIGN.CENTER)
    tx(s,7.10,y+.005,2.18,.55,temporal,24,ACCENT if i==0 else BODY,i==0,PP_ALIGN.CENTER)
rect(s,.55,5.44,8.9,.79,HEADER)
tx(s,.73,5.49,8.54,.67,"App model: 75.83%   |   Baseline: 76.25%",24,WHITE,True,PP_ALIGN.CENTER)
note(s,"PMData: app model did not beat baseline",color=GOLD_LIGHT)

s=new_slide(10,"Explainability & recommendations")
for i,(head,body) in enumerate([("Personal pattern","Requires enough real history"),("Rank options","Focus, time and preferences"),("Feedback","Record activity feedback locally")]):
    y=1.60+i*1.48
    rect(s,.58,y,8.84,1.26,PANEL)
    tx(s,.80,y+.12,3.45,.99,head,26,ACCENT,True)
    tx(s,4.4,y+.12,4.78,.99,body,24,BODY)
note(s,"No diagnosis or causal claim")

s=new_slide(11,"Prototype: daily check-in")
phone(s,"android-today.png",.58,1.46,3.65,4.35,"Actual app")
panel(s,4.43,1.65,4.98,4.17,"Check-in controls","Mood, sleep, movement and stress.\n\nScreenshot captured before QA entry.")
note(s,"No participant result claimed")

s=new_slide(12,"Prototype: activities & journal")
phone(s,"android-activities.png",.58,1.47,2.75,4.35,"Activities")
phone(s,"android-journal.png",3.43,1.47,2.75,4.35,"Journal")
panel(s,6.37,1.65,3.05,4.17,"App features","Guided activities\n\nPrivate journal")
note(s,"Actual Android screens")

s=new_slide(13,"Prototype: insights & progress")
phone(s,"android-patterns.png",.58,1.47,2.75,4.35,"Patterns")
phone(s,"android-progress.png",3.43,1.47,2.75,4.35,"Progress")
panel(s,6.37,1.65,3.05,4.17,"No history","Personal model needs 30 eligible daily pairs.")
note(s,"No fabricated prediction")

s=new_slide(14,"Privacy & security")
phone(s,"android-privacy.png",.58,1.47,3.40,4.35,"Privacy")
panel(s,4.19,1.62,5.23,2.03,"Encrypted vault","SQLCipher + SecureStore key")
panel(s,4.19,3.83,5.23,2.03,"Backup & optional API","Encrypted backup; sharing opt-in.")
note(s,"Notes and context remain local")

s=new_slide(15,"Progress & verification")
for i,(state,t) in enumerate([("PASS","Android APK and E2E"),("PASS","Backup restore / rejection tests"),("PASS","React Native and CodeQL"),("OPEN","iOS functional acceptance"),("OPEN","Dependency remediation")]):
    y=1.55+i*.95
    rect(s,.58,y,8.84,.81,PANEL)
    tx(s,.76,y+.05,1.45,.71,state,24,ACCENT if state=="PASS" else GOLD_LIGHT,True)
    tx(s,2.41,y+.05,6.78,.71,t,24,BODY)
note(s,"GitHub Actions • 8 December 2026")

s=new_slide(16,"Challenges & limitations")
for i,(h,d) in enumerate([("Data access","Australian cohort approval"),("iOS","Functional and device checks"),("Security","Dependency audit remediation"),("Research","External results need replication")]):
    panel(s,.57+(i%2)*4.53,1.57+(i//2)*2.30,4.31,2.11,h,d)
note(s,"Research validation remains open",color=GOLD_LIGHT)

s=new_slide(17,"Next steps & timeline")
for i,(m,t) in enumerate([("Dec–Feb","Ethics, consent, data access"),("Jan–Mar","Feature engineering and model evaluation"),("Feb–Apr","Recommendations and app integration"),("Apr–May","User study and final report")]):
    y=1.62+i*1.14
    rect(s,.60,y,2.0,.94,PANEL)
    tx(s,.69,y+.06,1.82,.82,m,24,ACCENT,True,PP_ALIGN.CENTER)
    tx(s,2.84,y+.07,6.55,.80,t,24,BODY)
    rect(s,2.85,y+1.0,6.54,.025,RULE)
note(s,"Proposal schedule • 2026–2027")

s=new_slide(18,"Conclusion & discussion")
for i,(head,body) in enumerate([("Built","Native tracking, journal and activities"),("Private","Encrypted local data; opt-in sharing"),("Next","Australian validation and user study")]):
    y=1.57+i*1.48
    rect(s,.60,y,8.80,1.26,PANEL)
    tx(s,.82,y+.12,2.9,1.0,head,28,ACCENT,True)
    tx(s,3.88,y+.12,5.28,1.0,body,24,BODY)
note(s,"Can private insights improve usefulness?")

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
("Slide 3 — Background and motivation", "1:05", """The project addresses the proposal's concern that generic wellbeing advice may not suit individual needs. For verified Australian context, the National Study of Mental Health and Wellbeing 2020–2022 reports that 42.9 per cent of people aged 16 to 85 had experienced a mental disorder during their lifetime, 21.5 per cent had experienced one in the preceding 12 months, and 17.2 per cent had experienced an anxiety disorder in that period. These figures were published by the Australian Bureau of Statistics in 2023. They describe the population, not users of this application, and cannot train or validate a daily mood model. Our research focuses on personal relevance, understandable recommendations and privacy."""),
("Slide 4 — Research questions and gap", "0:55", """The study is guided by two research questions. The first asks how accurately interpretable models can identify personal mood patterns and predict next-day mood using self-reported sleep, exercise and stress information. The proposal also includes a less interpretable neural network as a comparison baseline. The second question asks whether on-device, pattern-based explanations are more helpful and reliable for activity recommendations than generic explanations. The gap identified in the proposal is that technical prediction performance is often discussed separately from explanation usefulness and privacy. This project aims to consider those aspects together. These questions still need to be tested with suitable real participant data and a user evaluation."""),
("Slide 5 — Aim and objectives", "0:55", """The overall aim is to build an explainable AI tool that detects personal mood patterns and recommends wellbeing exercises based on those patterns. The proposal sets out five main objectives. First, review research on mood modelling, explainable AI and privacy-preserving systems. Second, collect authentic mood records from volunteers who have given informed consent, subject to ethics approval. Third, engineer features and compare the selected machine-learning models. Fourth, create a recommendation system that returns three activities with a reason, difficulty and duration. Finally, integrate the module into the mobile application and evaluate technical performance and user perception with at least 30 participants. These are research objectives; several still depend on approvals and data access."""),
("Slide 6 — Methodology and project scope", "1:00", """The project combines software development with a planned research evaluation. The proposal uses two-week agile development sprints, with a working increment and code review at the end of each sprint. The work is organised around literature and requirements, data preparation, model development, recommendation design, application integration and evaluation. The current codebase uses React Native and Expo for the native mobile application, TypeScript for on-device logic, SQLCipher for encrypted local storage, and an optional Flask service. Python and scikit-learn are used in the separate research model pipeline. GitHub is used for version control and automated checks. A key scope decision is that the optional Flask service is not required for normal offline use."""),
("Slide 7 — System architecture", "1:05", """The architecture has changed as the prototype has developed. In the current implementation, the React Native application handles the user interface and local workflows. TypeScript modules calculate personal summaries and rank activities. Mood entries and activity records are stored in a local SQLite database protected by SQLCipher, with the database key held through the device's secure storage. There is also an optional Flask API. It is a separate developer-operated service, not a server that can directly read the phone's encrypted database. The mobile user must open the optional bridge and choose to send a numerical entry. Journal notes and context tags are not automatically uploaded. Research model training remains a separate process using approved data in a controlled environment."""),
("Slide 8 — Data and feature engineering", "1:00", """I used PMData, a published non-commercial research dataset from Thambawita and colleagues in 2020. It includes real daily observations collected over roughly five months from sixteen people. The successful run retrieved forty-eight source files from a pinned mirror because selective access to the original archive was unavailable. From 1,747 wellness reports, the pipeline excluded three invalid mood or date rows and sixteen repeated calendar-day rows, leaving 1,728 unique days. There were 1,420 complete next-day pairs. Mood and sleep came from the wellness reports. The stress rating was reversed to match the app scale, and Fitbit moderate plus vigorous activity minutes were used as a movement proxy, not as self-reported exercise. Missing predictors were not invented. This is an external cohort and not an Australian sample."""),
("Slide 9 — Machine-learning strategy", "1:15", """The table reports real held-out accuracies from the benchmark run on 9 December 2026. Leave-one-participant-out testing gave 63.52 per cent for logistic regression, 67.18 for decision tree, 67.46 for random forest and 66.41 for MLP. The previous-mood baseline was 68.80 per cent, higher than each learned model. In the within-participant chronological split, logistic regression reached 74.91 per cent versus 72.16 per cent for persistence, but its macro F1 was lower, 0.289 versus 0.351. I also ran the actual TypeScript model used in the app against these real histories outside the native interface. Twelve people had evaluable histories and provided 240 held-out pairs. Its accuracy was 75.83 per cent versus 76.25 per cent for its majority baseline; its mean absolute error was 0.25 versus 0.2375. Two histories passed the app's gate, ten did not and four lacked variation. These results are exploratory; no population model is being deployed."""),
("Slide 10 — Explainability and recommendations", "0:55", """The recommendation system is designed to make each suggestion understandable. It can return three activities and show why an option may fit, how difficult it is and how long it may take. The current activity library contains guided routines for situations such as overthinking, stress, low motivation, loneliness, sleep difficulty, conflict and money worries. Ranking can consider the user's selected focus, available time, recent check-ins and earlier feedback. The app can also record whether an activity was helpful and, optionally, a mood score after completing it. These records can inform future ranking. The explanations are descriptive. A pattern in a person's entries does not prove that one factor caused a mood change, and the application does not diagnose a condition."""),
("Slide 11 — Prototype: daily check-in", "0:50", """This screenshot was captured from the actual Android app before any QA records were entered. It shows the real Today screen and the controls available for a user to record mood, sleep, movement and stress. There is no participant data in this capture. I am using it to demonstrate the implemented interface only, not to claim a user outcome or model result."""),
("Slide 12 — Prototype: activities and journal", "0:55", """These are genuine screenshots of the Activities and Journal screens from the actual Android app, captured before any QA record was entered. The Activities screen contains focus-based options, guided steps, timers and feedback controls. The Journal screen is in its empty state because no participant records have been added. These screenshots verify that the screens render and can be navigated. They do not represent participant feedback or evidence that an activity improves mental health."""),
("Slide 13 — Prototype: insights and progress", "0:55", """These screenshots show the actual Patterns and Progress screens before participant records are added. The Patterns screen correctly reports that the history is not yet sufficient for personal learning. The current on-device model requires at least 30 consecutive day-to-day pairs with the required earlier-day inputs. The Progress screen is also in its empty state. This is a genuine app response to missing history. No prediction, accuracy score or wellbeing improvement is being claimed."""),
("Slide 14 — Privacy, security and optional backend", "1:05", """Privacy is a central part of the design. The mobile application stores mood entries and activity records in a SQLCipher-encrypted database using AES-256. The database key is protected through the device's SecureStore or Keychain mechanism. The application does not require an account for local use and does not automatically synchronise journal records to a server. The optional backup feature uses a passphrase-based process with PBKDF2-SHA256 and AES-256-GCM. The optional Flask bridge is separate and requires the user to enable it and explicitly send a numerical check-in. Journal notes and context tags remain local. The repository also contains an administrative console for the optional backend. It is designed around operational metadata and aggregates rather than exposing decrypted journal content. This is an engineering design and still needs independent review."""),
("Slide 15 — Progress and verification", "1:15", """The current verification evidence comes from GitHub Actions on 8 December 2026. The React Native checks passed and CodeQL completed successfully. The Android release APK was built and its signature was verified. The native emulator run 48133411793 passed. It verified application launch, consent, saving a check-in, journal editing, persistence after a full restart, guided activities, feedback controls, progress, storage diagnostics, encrypted backup export and restore, and rejection of wrong passwords and corrupted backups. These are functional software tests using controlled inputs, not real participant research. An earlier iOS build and launch passed on commit 52eeaa84, but the newer iOS run was cancelled and full iOS functional verification remains incomplete. Earlier dependency audit findings also remain open until remediation is verified."""),
("Slide 16 — Challenges and limitations", "1:05", """The external real-data experiment is complete, but its small sports-logging cohort does not establish Australian or clinical validity. Most next-day observations fall in mood classes three and four. The app model did not beat its baseline in aggregate, and the pooled models did not outperform persistence in unseen-person accuracy. A suitable approved Australian cohort is still needed for the planned Australian research. The physical-device checks, independent security assessment and user study remain separate requirements. No clinical benefit or causal effect of recommendations has been established."""),
("Slide 17 — Next steps and timeline", "1:00", """The proposal schedules the project from December 2026 to May 2027. The immediate work is to refine the research protocol and ethics application. From December to February, the plan is to secure consented data access and prepare the cleaning pipeline. From January to March, feature engineering and model comparison are planned. The recommendation and explanation engine is scheduled from late February to early April, followed by application integration and security checks through April. The proposal then allows time from mid-April to May for a user study with at least 30 participants, analysis and the final report. In parallel, the current software blockers need attention: full iOS functional testing, dependency remediation and physical-device checks."""),
("Slide 18 — Conclusion and discussion", "0:45", """Mood Insight AI has a native mobile prototype with mood tracking, personal summaries, activities, a journal and encrypted local storage. The external PMData benchmark provides actual research measurements and shows where prediction remains limited. The app's own learner did not beat its simple baseline overall. That is a useful negative result, not evidence of a validated forecast. The next stage is Australian cohort validation and a user study under the appropriate approval and consent conditions. Thank you.""")
]

references = [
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
"Australian Bureau of Statistics (2023). National Study of Mental Health and Wellbeing, 2020–2022. https://www.abs.gov.au/statistics/health/mental-health/national-study-mental-health-and-wellbeing/2020-2022"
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
for line in ["Student: [Insert name]","Registration number: [Insert]","Supervisor: [Insert]","Presentation date: December 2026"]:
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(line); r.font.name="Times New Roman"; r.font.size=DPt(12)
doc.add_page_break()

# Short presenter guidance
doc.add_heading("Before presenting", level=1)
p=doc.add_paragraph("Replace the student, registration number and supervisor fields on the title slide. The screenshots are actual Android emulator captures from run 48133411793, artifact 16200459289, on 8 December 2026. They were captured before QA check-ins were entered. They contain no participant data and are not model results.")
p=doc.add_paragraph("Keep the distinction between implemented software and planned research clear. The Australian population figures are from the ABS 2020–2022 study, published in 2023. The PMData benchmark reports real external-cohort measurements from run 48224807985, not Australian-cohort validation or a user-study result. The app model did not outperform its baseline. No clinical benefit is claimed.")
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
