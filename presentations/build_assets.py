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
    "android-backup-export.png", "ios-smoke.png"
]
if not all((asset_dir / name).exists() for name in required_assets):
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY", "RlM100always/Mood-Insight-AI")
    if not token:
        raise RuntimeError("Screenshot assets are missing and GITHUB_TOKEN is not available.")
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    artifacts = [
        (16007163761, "android-emulator-diagnostics"),
        (16007625413, "ios-simulator-screenshot")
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

def add_title(slide,title,kicker, dark=False):
    c=WHITE if dark else NAVY
    if kicker:
        add_text(slide,.58,.20,8.7,.28,kicker.upper(),18, MINT if dark else TEAL,True,valign=MSO_ANCHOR.MIDDLE)
    add_text(slide,.55,.50,8.95,.70,title,32,c,True,valign=MSO_ANCHOR.MIDDLE)

def add_footer(slide,n,dark=False):
    col="D8E6E1" if dark else "65756F"

    add_text(slide,9.05,7.03,.40,.32,f"{n:02d}",18,col,True,align=PP_ALIGN.RIGHT)

def add_pill(slide,x,y,w,text,fill=TEAL,color=WHITE,size=15):
    add_rect(slide,x,y,w,.42,fill,True)
    add_text(slide,x+.05,y+.01,w-.10,.38,text,size,color,True,align=PP_ALIGN.CENTER)

def add_screenshot(slide,path,x,y,w,h,caption,dark=False):
    # White frame and a small caption; screenshot itself is unaltered
    add_rect(slide,x-.06,y-.06,w+.12,h+.12,WHITE,True,line="DCE5E1")
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    add_text(slide,x-.04,y+h+.08,w+.08,.52,caption,18, "DCE6E2" if dark else MUTED,False,align=PP_ALIGN.CENTER)

def add_arrow(slide,x1,y1,x2,y2,color=TEAL,width=2):
    line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb=rgb(color); line.line.width=Pt(width)
    line.line.end_arrowhead=True
    return line

# Build slide backgrounds
bg_specs=[
    (NAVY,"244B54","78A99A"), (CREAM,"EAF3EE","83B7A7"), (DARK_TEAL,"183E45","9CCFC1"),
    (LAV,"E7E0F2","9D91C2"), (CREAM,"E7F0EB","8BB9A8"), (NAVY,"243F55","6DAA9B"),
    (MINT,"CDE6DE","7BAFA2"), (CREAM,"F2F4EF","A0B7AD"), (NAVY,"1E3D50","8DBDAF"),
    (MINT,"E2F0EA","9CC9BB"), (LAV,"E4DCF1","9C8DC2"), (MINT,"D4EAE2","7CAFA1"),
    (NAVY,"213E4B","85B9A8"), (CREAM,"F0F3EE","9ABBAE"), (LAV,"E6E1F0","A89BC7"),
    (DARK_TEAL,"183E45","9BC8B9"), (NAVY,"1E3D50","83B7A8"), (NAVY,"203F4C","9BC9B8")
]
bg_paths=[]
for i,(c1,c2,ac) in enumerate(bg_specs,1):
    p=ROOT/f"bg_{i:02d}.jpg"; make_gradient(p,c1,c2,ac,i); bg_paths.append(p)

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

def new_slide(n,title,kicker,dark=False):
    s=prs.slides.add_slide(blank)
    set_bg(s,bg_paths[n-1],SW,SH)
    add_title(s,title,kicker,dark)
    add_footer(s,n,dark)
    return s

# 1. Title
s=prs.slides.add_slide(blank); set_bg(s,bg_paths[0],SW,SH)
add_pill(s,.65,.58,2.55,"CPS6001  •  THESIS PROGRESS",TEAL,WHITE,18)
add_text(s,.65,1.48,6.25,1.45,"MOOD\nINSIGHT AI",42,WHITE,True,valign=MSO_ANCHOR.MIDDLE)
add_text(s,.70,3.25,6.15,1.15,"An explainable, privacy-preserving system for personal mood patterns and wellbeing activity recommendations",22,"DDEFE8",False,valign=MSO_ANCHOR.TOP)
add_rect(s,.70,5.12,5.75,1.08,"244C52",True)
add_text(s,.92,5.20,5.30,.92,"Student: [Insert name]   •   Reg. No.: [Insert]\nSupervisor: [Insert]   •   December 2026",18,WHITE,False)
add_circle(s,7.38,1.35,1.45,"D9EEE7")
add_circle(s,8.05,2.25,1.05,"9CCFC1")
add_circle(s,7.35,3.18,1.75,"EEE7F8")
add_text(s,7.03,5.28,2.35,.70,"NOTICE  •  UNDERSTAND  •  ACT",18,WHITE,True,align=PP_ALIGN.CENTER)
add_footer(s,1,True)

# 2. Overview
s=new_slide(2,"Project overview","A personal mood insight and activity support tool")
add_rect(s,.62,1.48,4.20,4.95,NAVY,True)
add_text(s,.92,1.78,3.58,.45,"THE CORE IDEA",18,MINT,True)
add_text(s,.92,2.32,3.55,2.25,"Turn everyday check-ins into personal patterns and practical next steps.",25,WHITE,True,valign=MSO_ANCHOR.TOP)
add_text(s,.92,4.88,3.50,1.05,"The app is designed to work locally by default. The user stays in control of their records.",18,"DCE9E4",False,valign=MSO_ANCHOR.TOP)
steps=[("01","TRACK","Mood, sleep,\nmovement, stress"),("02","UNDERSTAND","Patterns across\nrecorded days"),("03","ACT","Three small\nwellbeing options")]
for i,(num,head,desc) in enumerate(steps):
    y=1.58+i*1.52
    add_rect(s,5.15,y,4.15,1.25,WHITE,True,line=LINE)
    add_circle(s,5.38,y+.29,.62,TEAL)
    add_text(s,5.39,y+.31,.60,.58,num,18,WHITE,True,align=PP_ALIGN.CENTER)
    add_text(s,6.18,y+.15,2.75,.34,head,19,TEAL,True)
    add_text(s,6.18,y+.51,2.82,.62,desc,18,INK,False)
add_text(s,5.25,6.25,4.00,.38,"A non-clinical wellbeing companion",18,TEAL,True,align=PP_ALIGN.CENTER)

# 3. Background and motivation
s=new_slide(3,"Why this project?","The problem described in the proposal",True)
add_text(s,.70,1.40,8.60,.52,"Many mood apps track feelings but still offer generic advice.",24,WHITE,True)
metrics=[("35%","retained for two weeks"),("12%","daily active users"),("22%","found advice helpful")]
for i,(v,lbl) in enumerate(metrics):
    x=.72+i*3.05
    add_rect(s,x,2.30,2.72,2.15,WHITE,True)
    add_text(s,x+.12,2.55,2.48,.80,v,38,TEAL,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.18,3.47,2.35,.70,lbl,18,INK,False,align=PP_ALIGN.CENTER)
add_rect(s,.72,4.88,8.58,.90,"244C52",True)
add_text(s,.95,5.02,8.10,.62,"These are Mood Buster beta figures cited in the proposal — not results measured by this thesis prototype.",18,WHITE,False,align=PP_ALIGN.CENTER)
add_text(s,.80,6.08,8.30,.50,"Research motivation: personal relevance, understandable explanations and privacy.",20,"E0EFEA",True,align=PP_ALIGN.CENTER)

# 4. Research questions and gap
s=new_slide(4,"Research questions & gap","What the study is trying to find out")
for x,tag,q in [
    (.68,"RQ1","How accurately can interpretable models predict next-day mood from self-reported sleep, exercise and stress?"),
    (5.12,"RQ2","Are on-device, pattern-based explanations more helpful and reliable than generic recommendation explanations?")
]:
    add_rect(s,x,1.62,4.18,3.25,WHITE,True,line="DCD5E9")
    add_pill(s,x+.24,1.88,.88,tag,TEAL,WHITE,18)
    add_text(s,x+.28,2.48,3.62,2.08,q,21,NAVY,True,valign=MSO_ANCHOR.TOP)
add_rect(s,.70,5.18,8.60,1.08,NAVY,True)
add_text(s,.98,5.32,8.02,.78,"Research gap: evaluate prediction, explanation usefulness and privacy together — with real participant data.",20,WHITE,True,align=PP_ALIGN.CENTER)

# 5. Aim and objectives
s=new_slide(5,"Aim & objectives","The proposal's planned research outcomes")
add_rect(s,.68,1.48,8.64,.95,TEAL,True)
add_text(s,.94,1.58,8.10,.70,"Aim: build an explainable tool that detects personal mood patterns and recommends wellbeing activities.",21,WHITE,True,align=PP_ALIGN.CENTER)
objs=[
    ("01","Review research","Mood, XAI and privacy"),
    ("02","Collect real logs","Consent-based daily logs"),
    ("03","Compare models","RF, tree, LR and MLP"),
    ("04","Recommend","Top three + why, level, time"),
    ("05","User study","30+ participants")
]
positions=[(.72,2.82),(3.75,2.82),(6.78,2.82), (2.20,4.65),(5.30,4.65)]
for (num,head,desc),(x,y) in zip(objs,positions):
    add_rect(s,x,y,2.48,1.55,WHITE,True,line=LINE)
    add_text(s,x+.14,y+.10,.50,.42,num,18,TEAL,True)
    add_text(s,x+.14,y+.50,2.18,.36,head,18,NAVY,True)
    add_text(s,x+.14,y+.88,2.18,.60,desc,18,MUTED,False,valign=MSO_ANCHOR.TOP)

# 6. Methodology
s=new_slide(6,"Methodology & project scope","How the work is organised",True)
method=[
    ("1","REVIEW","Literature &\nethics plan"),
    ("2","PREPARE DATA","Consent &\ndata cleaning"),
    ("3","BUILD & TEST","Features &\nmodel tests"),
    ("4","INTEGRATE","App & user\nvalidation")
]
for i,(n,h,d) in enumerate(method):
    x=.60+i*2.36
    add_rect(s,x,1.75,2.08,2.45,WHITE,True)
    add_circle(s,x+.70,1.98,.68,TEAL)
    add_text(s,x+.70,2.00,.68,.62,n,18,WHITE,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.13,2.76,1.82,.60,h,18,TEAL,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.13,3.42,1.82,.60,d,18,INK,False,align=PP_ALIGN.CENTER)
    if i<3: add_arrow(s,x+2.08,2.85,x+2.30,2.85,"9BCBBC",2)
add_rect(s,.65,4.48,8.70,1.48,"244C52",True)
add_text(s,.90,4.62,8.15,.35,"TOOLS USED",18,MINT,True,align=PP_ALIGN.CENTER)
add_text(s,.92,5.05,8.12,.65,"React Native / Expo  •  TypeScript  •  SQLCipher  •  Flask  •  Python / scikit-learn  •  GitHub",18,WHITE,True,align=PP_ALIGN.CENTER)

# 7. Architecture
s=new_slide(7,"System architecture","Current implementation — local-first by default")
# Main local stack
add_rect(s,.66,1.48,5.50,3.90,WHITE,True,line=LINE)
add_pill(s,.94,1.72,1.95,"ON-DEVICE",TEAL,WHITE,18)
add_rect(s,1.00,2.34,4.82,.70,NAVY,True)
add_text(s,1.14,2.42,4.54,.54,"React Native / Expo mobile interface",19,WHITE,True,align=PP_ALIGN.CENTER)
add_arrow(s,3.40,3.05,3.40,3.40,TEAL,2)
add_rect(s,1.00,3.44,4.82,.70,"D9EEE7",True)
add_text(s,1.14,3.52,4.54,.54,"TypeScript insights + activity ranking",18,NAVY,True,align=PP_ALIGN.CENTER)
add_arrow(s,3.40,4.15,3.40,4.50,TEAL,2)
add_rect(s,1.00,4.54,4.82,.60,"EEE7F8",True)
add_text(s,1.12,4.59,4.58,.48,"SQLCipher AES-256 + SecureStore key",18,NAVY,True,align=PP_ALIGN.CENTER)
# Optional bridge
add_rect(s,6.52,1.48,2.82,2.22,NAVY,True)
add_pill(s,6.80,1.73,2.25,"OPTIONAL SERVER",TEAL,WHITE,18)
add_text(s,6.78,2.30,2.30,.88,"Flask API\nUser-initiated only",19,WHITE,True,align=PP_ALIGN.CENTER)
add_arrow(s,6.15,3.02,6.48,3.02,GOLD,2)
add_text(s,6.35,3.22,2.95,.45,"Explicit consent",18,MINT,True,align=PP_ALIGN.CENTER)
# Research pipeline
add_rect(s,6.52,4.08,2.82,1.30,"DCEAE4",True)
add_text(s,6.76,4.20,2.34,1.00,"Separate research pipeline\nPython + scikit-learn",18,NAVY,True,align=PP_ALIGN.CENTER)
add_text(s,.90,5.78,8.25,.58,"The proposal's original architecture was refined: Flask is optional, and the phone's encrypted vault is not queried by a remote server.",18,INK,False,align=PP_ALIGN.CENTER)

# 8. Data pipeline
s=new_slide(8,"Data & feature engineering","From daily entries to usable signals")
pipeline=[
    ("COLLECT","Mood 1–5\nSleep + movement\nStress 1–5"),
    ("VALIDATE","Dates + ranges\nMissing stays\nmissing"),
    ("ENGINEER","Weekday\nSleep × stress\nExercise × sleep"),
    ("LEARN","Daily pairs\nPersonal history\nSample threshold"),
    ("INSPECT","Patterns\nConfidence limits\nUser feedback")
]
for i,(h,d) in enumerate(pipeline):
    x=.50+i*1.91
    add_rect(s,x,1.95,1.70,2.55,WHITE,True,line=LINE)
    add_text(s,x+.10,2.20,1.50,.40,f"0{i+1}",18,TEAL,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.10,2.70,1.50,.50,h,18,NAVY,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.12,3.42,1.46,.90,d,18,MUTED,False,align=PP_ALIGN.CENTER)
    if i<4: add_arrow(s,x+1.70,3.13,x+1.87,3.13,TEAL,1.5)
add_rect(s,.72,4.82,8.55,1.10,NAVY,True)
add_text(s,.96,4.95,8.06,.80,"ABS Australian data is used for context only. It contains population aggregates, not individual daily mood sequences for model training.",18,WHITE,True,align=PP_ALIGN.CENTER)

# 9. ML approach
s=new_slide(9,"Machine-learning strategy","Research plan vs current app learner",True)
add_rect(s,.62,1.52,4.22,4.40,WHITE,True)
add_text(s,.90,1.78,3.64,.40,"RESEARCH COMPARISON PLAN",18,TEAL,True,align=PP_ALIGN.CENTER)
add_text(s,.92,2.32,3.60,.86,"Random Forest\nDecision Tree\nLogistic Regression",20,NAVY,True,align=PP_ALIGN.CENTER)
add_text(s,.92,3.37,3.60,.52,"MLP neural network baseline",18,MUTED,False,align=PP_ALIGN.CENTER)
add_text(s,.90,4.12,3.62,1.30,"80/20 split • 5-fold CV\nGrid search • Accuracy\nMacro-F1 • Inference time",18,INK,False,align=PP_ALIGN.CENTER)
add_rect(s,5.12,1.52,4.22,4.40,"D9EEE7",True)
add_text(s,5.40,1.78,3.64,.40,"CURRENT ON-DEVICE EXPERIMENT",18,TEAL,True,align=PP_ALIGN.CENTER)
add_text(s,5.42,2.32,3.60,.86,"Personal softmax\nLogistic Regression",21,NAVY,True,align=PP_ALIGN.CENTER)
add_text(s,5.42,3.37,3.60,.70,"30 eligible consecutive-day pairs\nChronological holdout",18,INK,False,align=PP_ALIGN.CENTER)
add_text(s,5.40,4.22,3.62,1.15,"Compared with majority baseline.\nEstimate is hidden if baseline wins.",18,INK,True,align=PP_ALIGN.CENTER)
add_text(s,.86,6.20,8.20,.42,"No real-participant accuracy or macro-F1 result is available yet.",19,"E8F1EC",True,align=PP_ALIGN.CENTER)

# 10. Explainability and recommendations
s=new_slide(10,"Explainability & activity recommendations","The output should be understandable and actionable")
add_rect(s,.68,1.52,3.96,4.75,NAVY,True)
add_text(s,.96,1.84,3.40,.44,"PERSONAL PATTERN",18,MINT,True,align=PP_ALIGN.CENTER)
add_text(s,1.00,2.48,3.30,1.28,"“Your mood is often lower after shorter sleep.”",24,WHITE,True,align=PP_ALIGN.CENTER)
add_text(s,1.00,4.12,3.30,1.45,"A pattern from recorded entries — not proof of cause and not a diagnosis.",18,"DCE9E4",False,align=PP_ALIGN.CENTER)
# right recommendations
recs=[("01","10-minute breathing reset","Easy  •  10 min"),
      ("02","Short walk outside","Easy  •  15 min"),
      ("03","Write one journal note","Easy  •  10 min")]
for i,(n,h,d) in enumerate(recs):
    y=1.72+i*1.40
    add_rect(s,5.05,y,4.24,1.13,WHITE,True,line=LINE)
    add_circle(s,5.28,y+.26,.56,TEAL)
    add_text(s,5.28,y+.28,.56,.52,n,18,WHITE,True,align=PP_ALIGN.CENTER)
    add_text(s,6.02,y+.13,3.02,.43,h,18,NAVY,True)
    add_text(s,6.02,y+.61,3.00,.32,d,18,TEAL,True)
add_text(s,5.18,6.04,4.02,.34,"22 activity blueprints • feedback-aware ranking",18,TEAL,True,align=PP_ALIGN.CENTER)

# 11. App screen - Today
s=new_slide(11,"Prototype: daily check-in","Real Android emulator capture")
add_text(s,.72,1.62,5.60,.60,"A simple entry point for daily self-reflection.",24,NAVY,True)
add_bullets(s,.82,2.52,5.45,2.90,[
    "Mood rating with optional sleep, movement and stress.",
    "A week-to-date summary and a small next step.",
    "Local-first by default; no account is required."
],21,INK,gap=14)
add_rect(s,.80,5.74,5.30,.65,TEAL,True)
add_text(s,1.02,5.80,4.86,.50,"Screenshot uses synthetic QA data",18,WHITE,True,align=PP_ALIGN.CENTER)
add_screenshot(s,ROOT/"android-today.png",6.72,1.46,2.55,4.55,"Android emulator • 6 Dec 2026")

# 12. Activities and journal
s=new_slide(12,"Prototype: activities & journal","Two working parts of the mobile workflow")
add_screenshot(s,ROOT/"android-activities.png",.72,1.56,2.42,4.28,"Activities • emulator QA")
add_screenshot(s,ROOT/"android-journal.png",3.38,1.56,2.42,4.28,"Journal • emulator QA")
add_rect(s,6.10,1.60,3.18,4.30,NAVY,True)
add_text(s,6.38,1.88,2.64,.44,"ACTIVITIES",18,MINT,True,align=PP_ALIGN.CENTER)
add_text(s,6.36,2.42,2.68,1.15,"Situation-aware suggestions, guided steps, timers and feedback.",19,WHITE,True,align=PP_ALIGN.CENTER)
add_text(s,6.38,3.88,2.64,.44,"JOURNAL",18,MINT,True,align=PP_ALIGN.CENTER)
add_text(s,6.36,4.40,2.68,1.18,"Search and filter by mood, context and notes; edit or delete entries.",18,WHITE,False,align=PP_ALIGN.CENTER)

# 13. Insights and progress
s=new_slide(13,"Prototype: insights & progress","Summaries use recorded entries only",True)
add_screenshot(s,ROOT/"android-patterns.png",.72,1.56,2.42,4.28,"Patterns • emulator QA")
add_screenshot(s,ROOT/"android-progress.png",3.38,1.56,2.42,4.28,"Progress • emulator QA")
add_rect(s,6.10,1.60,3.18,4.30,WHITE,True,line=LINE)
add_text(s,6.36,1.86,2.68,.44,"PERSONAL INSIGHTS",18,TEAL,True,align=PP_ALIGN.CENTER)
add_text(s,6.34,2.40,2.72,1.12,"7 / 30 / 90-day views, mood distribution, calendar and weekday patterns.",18,NAVY,True,align=PP_ALIGN.CENTER)
add_text(s,6.36,3.82,2.68,.44,"PROGRESS",18,TEAL,True,align=PP_ALIGN.CENTER)
add_text(s,6.34,4.36,2.72,1.20,"Weekly goals, check-in consistency and activity feedback.",18,NAVY,False,align=PP_ALIGN.CENTER)
add_text(s,6.25,6.08,2.92,.34,"Descriptive — not causal",18,MINT,True,align=PP_ALIGN.CENTER)

# 14. Privacy and optional backend
s=new_slide(14,"Privacy, security & optional backend","What stays on the phone — and what requires consent")
add_screenshot(s,ROOT/"android-privacy.png",.70,1.55,2.35,4.18,"Privacy screen • emulator QA")
add_screenshot(s,ROOT/"android-backup-export.png",3.25,1.55,2.35,4.18,"Encrypted backup • emulator QA")
add_rect(s,5.95,1.58,3.35,4.45,"244C52",True)
add_text(s,6.20,1.82,2.85,.42,"LOCAL PROTECTION",18,MINT,True,align=PP_ALIGN.CENTER)
add_text(s,6.18,2.30,2.90,1.05,"SQLCipher AES-256\nKey in SecureStore / Keychain",18,WHITE,True,align=PP_ALIGN.CENTER)
add_text(s,6.20,3.52,2.85,.42,"OPTIONAL BACKUP",18,MINT,True,align=PP_ALIGN.CENTER)
add_text(s,6.18,3.98,2.90,.90,"PBKDF2-SHA256 + AES-256-GCM",18,WHITE,True,align=PP_ALIGN.CENTER)
add_text(s,6.16,5.04,2.94,.72,"Flask bridge is off by default. Only a user-selected numerical check-in can be sent after consent.",18,"DDEBE5",False,align=PP_ALIGN.CENTER)

# 15. Progress and verification
s=new_slide(15,"Progress & verification","GitHub Actions evidence • main branch • 6 Dec 2026")
statuses=[
    ("PASS","React Native checks","Typecheck, unit tests and Android bundle export"),
    ("PASS","CodeQL","Automated security analysis completed"),
    ("PASS / FAIL","Android build / E2E","APK built; emulator flow failed at backup file-picker step"),
    ("PASS / ISSUE","iOS simulator","Build and launch job passed; screenshot shows SQLCipher entitlement error"),
    ("FAIL","Dependency audit","High-severity transitive npm advisories remain")
]
for i,(stt,head,desc) in enumerate(statuses):
    y=1.48+i*.92
    col=TEAL if stt=="PASS" else (GOLD if stt.startswith("PASS /") else CORAL)
    add_rect(s,.70,y,1.48,.66,col,True)
    add_text(s,.76,y+.05,1.36,.54,stt,18,WHITE,True,align=PP_ALIGN.CENTER)
    add_text(s,2.38,y+.01,2.52,.34,head,18,NAVY,True)
    add_text(s,4.90,y-.01,4.32,.60,desc,18,INK,False)
add_text(s,.88,6.22,8.20,.42,"Automated checks are useful evidence; they do not replace physical-device testing or independent review.",18,TEAL,True,align=PP_ALIGN.CENTER)

# 16. Challenges and limitations
s=new_slide(16,"Challenges & current limitations","Open items before research validation",True)
# show iOS actual error screenshot
add_screenshot(s,ROOT/"ios-smoke.png",.72,1.55,2.48,4.52,"iOS simulator capture • runtime issue",True)
cards=[
    ("DATA","No approved daily mood dataset is available."),
    ("PLATFORM","iOS secure vault issue; Android restore test needs repair."),
    ("SECURITY","Dependency audit and stable signing remain open."),
    ("EVIDENCE","No participant study, real-data score or clinical validation.")
]
for i,(h,d) in enumerate(cards):
    x=3.52+(i%2)*2.90; y=1.62+(i//2)*2.08
    add_rect(s,x,y,2.60,1.72,"244C52",True)
    add_text(s,x+.18,y+.16,2.24,.36,h,18,MINT,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.18,y+.62,2.24,.88,d,18,WHITE,False,align=PP_ALIGN.CENTER)

# 17. Next steps and timeline
s=new_slide(17,"Next steps & proposed timeline","Proposal schedule • December 2026 to May 2027",True)
months=["DEC","JAN","FEB","MAR","APR","MAY"]
x0=3.15; colw=.94
for j,m in enumerate(months):
    add_text(s,x0+j*colw,1.47,colw-.06,.34,m,18,MINT,True,align=PP_ALIGN.CENTER)
rows=[
    ("Literature / ethics",0,1),
    ("Consent + data",0,2),
    ("Feature + model work",1,2),
    ("Recommendations",2,2),
    ("App + security",3,1),
    ("User study + report",4,2)
]
for i,(label,start,duration) in enumerate(rows):
    y=1.95+i*.66
    add_text(s,.70,y,2.32,.42,label,18,WHITE,True)
    add_rect(s,x0,y+.04,5.55,.30,"35525B",True)
    add_rect(s,x0+start*colw,y+.04,duration*colw-.08,.30,TEAL if i%2==0 else "8BBEAF",True)
add_rect(s,.72,6.20,8.56,.54,"244C52",True)
add_text(s,.92,6.22,8.16,.48,"Immediate priorities: fix platform test blockers • obtain ethics/data access • prepare participant evaluation",18,WHITE,True,align=PP_ALIGN.CENTER)

# 18. Conclusion and selected references
s=new_slide(18,"Conclusion & discussion","A working prototype — research validation is still ahead",True)
conclusions=[
    ("01","BUILT","Native app: tracking,\ninsights and activities."),
    ("02","PRIVATE","Encrypted local data;\nsharing is opt-in."),
    ("03","NEXT","Real-data tests,\nuser study and QA.")
]
for i,(n,h,d) in enumerate(conclusions):
    x=.68+i*3.05
    add_rect(s,x,1.65,2.72,2.30,WHITE,True)
    add_circle(s,x+1.02,1.84,.66,TEAL)
    add_text(s,x+1.02,1.87,.66,.58,n,18,WHITE,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.20,2.62,2.32,.40,h,18,TEAL,True,align=PP_ALIGN.CENTER)
    add_text(s,x+.20,3.05,2.32,.78,d,18,NAVY,False,align=PP_ALIGN.CENTER)
add_rect(s,.72,4.35,8.56,1.52,"244C52",True)
add_text(s,.98,4.48,8.02,.35,"THE CENTRAL QUESTION",18,MINT,True,align=PP_ALIGN.CENTER)
add_text(s,.98,4.92,8.02,.78,"Can private, interpretable personal insights make wellbeing recommendations more useful?",22,WHITE,True,align=PP_ALIGN.CENTER)
add_text(s,.88,6.05,8.20,.72,"Selected sources: Mohr et al. (2017)  •  Graham et al. (2019)  •  Rudin (2019)\nDoshi-Velez & Kim (2017)  •  Pedregosa et al. (2011)",18,"DDEBE5",False,align=PP_ALIGN.CENTER)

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
("Slide 3 — Background and motivation", "1:05", """The proposal explains that many wellbeing applications collect mood information but still give users general advice. It cites beta figures from the Mood Buster context: 35 per cent of users remained after two weeks, 12 per cent were daily active users, and 22 per cent considered the advice helpful. I am presenting these as figures reported in the proposal, not as results from the current Mood Insight AI build. They help explain why the project is being explored. If an application can recognise a person's own patterns and explain why an activity may fit, the advice may feel more relevant. At the same time, mood records are sensitive, so the design must consider privacy from the beginning."""),
("Slide 4 — Research questions and gap", "0:55", """The study is guided by two research questions. The first asks how accurately interpretable models can identify personal mood patterns and predict next-day mood using self-reported sleep, exercise and stress information. The proposal also includes a less interpretable neural network as a comparison baseline. The second question asks whether on-device, pattern-based explanations are more helpful and reliable for activity recommendations than generic explanations. The gap identified in the proposal is that technical prediction performance is often discussed separately from explanation usefulness and privacy. This project aims to consider those aspects together. These questions still need to be tested with suitable real participant data and a user evaluation."""),
("Slide 5 — Aim and objectives", "0:55", """The overall aim is to build an explainable AI tool that detects personal mood patterns and recommends wellbeing exercises based on those patterns. The proposal sets out five main objectives. First, review research on mood modelling, explainable AI and privacy-preserving systems. Second, collect authentic mood records from volunteers who have given informed consent, subject to ethics approval. Third, engineer features and compare the selected machine-learning models. Fourth, create a recommendation system that returns three activities with a reason, difficulty and duration. Finally, integrate the module into the mobile application and evaluate technical performance and user perception with at least 30 participants. These are research objectives; several still depend on approvals and data access."""),
("Slide 6 — Methodology and project scope", "1:00", """The project combines software development with a planned research evaluation. The proposal uses two-week agile development sprints, with a working increment and code review at the end of each sprint. The work is organised around literature and requirements, data preparation, model development, recommendation design, application integration and evaluation. The current codebase uses React Native and Expo for the native mobile application, TypeScript for on-device logic, SQLCipher for encrypted local storage, and an optional Flask service. Python and scikit-learn are used in the separate research model pipeline. GitHub is used for version control and automated checks. A key scope decision is that the optional Flask service is not required for normal offline use."""),
("Slide 7 — System architecture", "1:05", """The architecture has changed as the prototype has developed. In the current implementation, the React Native application handles the user interface and local workflows. TypeScript modules calculate personal summaries and rank activities. Mood entries and activity records are stored in a local SQLite database protected by SQLCipher, with the database key held through the device's secure storage. There is also an optional Flask API. It is a separate developer-operated service, not a server that can directly read the phone's encrypted database. The mobile user must open the optional bridge and choose to send a numerical entry. Journal notes and context tags are not automatically uploaded. Research model training remains a separate process using approved data in a controlled environment."""),
("Slide 8 — Data and feature engineering", "1:00", """The proposal identifies mood, sleep hours, exercise, stress and day of the week as important inputs. The research feature pipeline also derives variables such as whether sleep meets a threshold, whether stress is high, sleep multiplied by stress, exercise multiplied by sleep, wellbeing and recovery. The mobile application supports optional measurements and records whether each field was actually entered. If a person skips sleep or stress, the app does not silently replace the missing value with zero or an average. This is important because missing information should not be treated as a real observation. The repository also includes published Australian population statistics from the ABS. Those figures are used for context and visualisation only; they are not individual daily mood records and cannot train a next-day personal mood model."""),
("Slide 9 — Machine-learning strategy", "1:15", """There are two machine-learning tracks to distinguish. The research proposal plans to compare Random Forest, Decision Tree and Logistic Regression, with a small neural network as a baseline. It describes an 80-20 split, five-fold cross-validation and grid search, with accuracy, macro F1 and inference time as evaluation measures. The repository's research pipeline adds participant-group separation so records from the same person do not leak between training and testing. Separately, the current app contains an exploratory personal learner. It uses a small softmax Logistic Regression model trained in memory from that user's own consecutive-day check-ins. It requires at least 30 eligible day-to-day pairs with the required earlier-day inputs, uses a chronological holdout and compares with a majority baseline. If the model does not beat the baseline, the app suppresses the estimate. There are no real-participant accuracy results to report yet."""),
("Slide 10 — Explainability and recommendations", "0:55", """The recommendation system is designed to make each suggestion understandable. It can return three activities and show why an option may fit, how difficult it is and how long it may take. The current activity library contains guided routines for situations such as overthinking, stress, low motivation, loneliness, sleep difficulty, conflict and money worries. Ranking can consider the user's selected focus, available time, recent check-ins and earlier feedback. The app can also record whether an activity was helpful and, optionally, a mood score after completing it. These records can inform future ranking. The explanations are descriptive. A pattern in a person's entries does not prove that one factor caused a mood change, and the application does not diagnose a condition."""),
("Slide 11 — Prototype: daily check-in", "0:50", """This is an actual Android emulator capture from the repository's automated test run on 6 December 2026. The Today screen gives the user a simple place to record a mood and, if they want, add sleep, movement and stress information. It also shows a week summary and a suggested small next step. The screenshot contains synthetic quality-assurance data used by the automated test, not a real participant record. I am showing it as evidence that the mobile interface has been built and captured in an emulator. The screen also communicates that suggestions are optional and are based on local check-ins and activity feedback."""),
("Slide 12 — Prototype: activities and journal", "0:55", """These two screenshots show the Activities and Journal areas from the Android emulator test artifact. The Activities screen lets a user choose a situation, such as overthinking or sleep difficulty, and view suggestions that match the selected focus. The user can open guided steps, use a timer and provide feedback. The Journal screen supports searching and filtering records by mood, context and notes, as well as editing or deleting entries. The repository documentation describes 22 activity blueprints. Again, the screenshots come from automated testing with synthetic QA entries. They demonstrate implemented interface flows; they do not show the outcome of a participant study or prove that the activities improve mental health."""),
("Slide 13 — Prototype: insights and progress", "0:55", """The Patterns and Progress screens turn recorded entries into summaries. The implemented analytics include seven-, thirty- and ninety-day views, mood distribution, a 28-day calendar, weekday profiles, context comparisons and signal-strength summaries. The Progress area includes check-in goals, activity goals, streaks and feedback history. The app is careful about missing data. It does not fill unlogged days with assumed mood values, and it labels differences as descriptive rather than causal. The screenshots are genuine Android emulator captures from the automated test artifact. They show the interface and some test-state values. They should not be interpreted as research findings, population statistics or evidence of a measured improvement in wellbeing."""),
("Slide 14 — Privacy, security and optional backend", "1:05", """Privacy is a central part of the design. The mobile application stores mood entries and activity records in a SQLCipher-encrypted database using AES-256. The database key is protected through the device's SecureStore or Keychain mechanism. The application does not require an account for local use and does not automatically synchronise journal records to a server. The optional backup feature uses a passphrase-based process with PBKDF2-SHA256 and AES-256-GCM. The optional Flask bridge is separate and requires the user to enable it and explicitly send a numerical check-in. Journal notes and context tags remain local. The repository also contains an administrative console for the optional backend. It is designed around operational metadata and aggregates rather than exposing decrypted journal content. This is an engineering design and still needs independent review."""),
("Slide 15 — Progress and verification", "1:15", """The repository's latest main-branch checks provide a mixed but useful progress picture. The React Native workflow passed its type check, automated tests and Android bundle export. CodeQL security analysis also passed. The Android release APK build completed, but the Android emulator end-to-end workflow failed during the backup restore file-picker part of the test; the diagnostic log could not find the expected Downloads accessibility label. The iOS simulator workflow completed its build and launch steps, but the captured screen shows a runtime SQLCipher entitlement error. The dependency audit also failed because high-severity transitive npm advisories remain. These results mean the source checks and some build steps are working, but the application is not ready to be described as fully verified or production-ready."""),
("Slide 16 — Challenges and limitations", "1:05", """The largest research limitation is data access. The repository does not contain an approved individual-level Australian dataset with repeated daily mood, sleep, movement and stress records. ABS data are population aggregates and cannot be used as individual next-day prediction examples. Ethics approval, participant consent and data-custodian permission are still needed before collecting or using suitable records. There are also engineering issues to resolve. The iOS simulator capture shows that the secure SQLCipher setup is not yet working in that environment. The Android automated test needs a reliable backup restore file-picker flow. The dependency audit and stable Android signing are additional release gates. Finally, no physical-device acceptance study, participant evaluation, clinical validation or real-data model score has been completed."""),
("Slide 17 — Next steps and timeline", "1:00", """The proposal schedules the project from December 2026 to May 2027. The immediate work is to refine the research protocol and ethics application. From December to February, the plan is to secure consented data access and prepare the cleaning pipeline. From January to March, feature engineering and model comparison are planned. The recommendation and explanation engine is scheduled from late February to early April, followed by application integration and security checks through April. The proposal then allows time from mid-April to May for a user study with at least 30 participants, analysis and the final report. In parallel, the current software blockers need attention: the Android backup restore test, the iOS secure database setup, dependency advisories and physical-device checks."""),
("Slide 18 — Conclusion and discussion", "0:45", """To conclude, Mood Insight AI has progressed beyond a concept into a native mobile prototype with mood tracking, personal summaries, activity recommendations, a journal and encrypted local storage. The codebase also contains a separate research pipeline and an optional Flask backend. However, the central research questions remain open. We still need approved participant-level data, a fair model comparison, a user study and complete device and security testing. The main question for discussion is whether private, interpretable personal insights can make wellbeing recommendations more useful without asking users to give up control of sensitive information. Thank you. I welcome your questions.""")
]

references = [
"Baumel, A., Muench, F., Edan, S. and Kane, J.M. (2019). ‘Objective user engagement with mental health apps: systematic search and panel-based usage analysis’. Journal of Medical Internet Research, 21(9), e14567.",
"Breiman, L. (2001). ‘Random forests’. Machine Learning, 45(1), pp. 5–32.",
"Doshi-Velez, F. and Kim, B. (2017). ‘Towards a rigorous science of interpretable machine learning’. arXiv:1702.08608.",
"Graham, S. et al. (2019). ‘Artificial intelligence for mental health and mental illnesses: an overview’. Current Psychiatry Reports, 21(11), p. 116.",
"Jordon, J. et al. (2022). ‘Synthetic data – what, why and how?’. arXiv:2205.03257.",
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
p=doc.add_paragraph("Replace the student, registration number and supervisor fields on the title slide. The screenshots are genuine Android/iOS simulator or emulator captures from the repository's automated test artifacts. The Android screenshots use synthetic quality-assurance records, not real participant data.")
p=doc.add_paragraph("Keep the distinction between implemented software and planned research clear. The proposal's beta engagement figures are background figures cited in the proposal. No real-participant model accuracy, macro-F1 score, user-study result or clinical benefit has been established.")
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
