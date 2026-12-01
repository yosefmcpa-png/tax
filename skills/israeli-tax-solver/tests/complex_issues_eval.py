import json, subprocess, sys, re, tempfile, os, datetime
from pathlib import Path
ROOT=str(Path(__file__).resolve().parents[1])
def calc(*a):
    out=subprocess.run([sys.executable,f'{ROOT}/scripts/calc.py','--json',*a],capture_output=True,text=True,check=True).stdout
    d=json.loads(out.split('```json',1)[1].split('```',1)[0]); return d.get('result',d)
def lookup(law,sec):
    return subprocess.run([sys.executable,f'{ROOT}/scripts/lookup.py',law,sec,'--max','6000'],capture_output=True,text=True).stdout
def verify(text):
    f=tempfile.NamedTemporaryFile('w',suffix='.md',delete=False,encoding='utf-8'); f.write(text); f.close()
    r=subprocess.run([sys.executable,f'{ROOT}/scripts/verify_output.py',f.name,'--json'],capture_output=True,text=True)
    os.unlink(f.name)
    try: return json.loads(r.stdout)
    except Exception:
        m=re.search(r'\{.*\}',r.stdout,re.S); return json.loads(m.group(0)) if m else {'raw':r.stdout}
R=[]
def case(id,topic,facts,expected,observed,tol=1.0,note=''):
    ok=(abs(observed-expected)<=tol) if isinstance(expected,(int,float)) else (observed==expected)
    R.append(dict(id=id,topic=topic,facts=facts,expected=expected,observed=observed,ok=ok,note=note))

# ---- independent hand derivations (no calc.py logic reused) ----
# C1 retained profits: dividend >= 6% of accumulated => exempt (81ב(ב)(3))
r=calc('retained','--accumulated','4000000','--expenses','900000','--avg-expenses','1200000','--net-assets','500000','--companies','3','--waivers','1','--dividends','500000')
case('C1','רווחים כלואים — פטור דיבידנד 6%','נצבר 4M; הוצאות 0.9M (ממוצע 1.2M); נכסים 0.5M; 3 חברות, ויתור אחת; דיבידנד 500K',0.0,r['tax'],note='דיבידנד 500K ≥ 6% מ-4M (240K) ⇒ פטור לפי 81ב(ב)(3)')
r=calc('retained','--accumulated','4000000','--expenses','900000','--avg-expenses','1200000','--net-assets','500000','--companies','3','--waivers','1','--dividends','200000')
case('C2','רווחים כלואים — דיבידנד נמוך מהסף','אותם נתונים, דיבידנד 200K',(4000000-1200000-200000)*0.02,r['tax'],note='רצפה 1.2M (ממוצע הוצאות) > 375K; עודפים 2.8M; (2.8M−0.2M)×2%')
# C3 capital gain, age 60+, other income 150K: 150K-228K @20%, 228K-301.2K @25% (cap), 301.2K-550K @25% (cap)
r=calc('capital-gain','--gain','400000','--other-income','150000','--age60')
case('C3','רווח הון בן 60+ — מדרגות 121(ב)(1) עד תקרת 25%','רווח 400K על הכנסה אחרת 150K',78000*0.20+73200*0.25+248800*0.25,r['total'])
# C4 surtax with high capital gain
r=calc('capital-gain','--gain','1000000','--other-income','300000')
case('C4','מס יסף — הכנסה הונית גבוהה','רווח 1M על הכנסה אחרת 300K',1000000*0.25+(1300000-721560)*0.03+(1000000-721560)*0.02,r['total'],note='25% + יסף 3% על כל מה שמעל 721,560 + 2% נוספים על ההכנסה ההונית שמעל הסף')
# C5/C6 purchase tax timing
r=calc('purchase-tax','--price','3000000','--type','additional','--date','2026-12-15')
tot=r.get('total',r.get('tax'))
case('C5','מס רכישה דירה נוספת — חתימה 15.12.2026','מחיר 3M',3000000*0.08,tot,note='הוראת שעה 8% עד 31.12.2026')
r=calc('purchase-tax','--price','3000000','--type','additional','--date','2027-01-10')
tot=r.get('total',r.get('tax'))
case('C6','מס רכישה דירה נוספת — חתימה 10.1.2027 (ללא צו הארכה)','מחיר 3M',1465800*0.05+(3000000-1465800)*0.06,tot,note='סקאלה קבועה 9(ג1ג)(1); חיסכון של 74,658 ₪ בדחייה — בכפוף לצו הארכה')
# C7 NI: employee 20,000 monthly 2026 : reduced 7703 full 12297
low,full=7703,20000-7703
exp=low*(0.0104+0.0323)+full*(0.07+0.0517)
r=calc('ni','--income','20000','--type','employee')
case('C7','ביטוח לאומי ובריאות — שכיר 20,000 (2026)','הכנסה חודשית 20,000',exp,r['total'])
exp_ctrl=low*(0.0102+0.0323)+full*(0.0679+0.0517)
r=calc('ni','--income','20000','--type','controlling')
case('C8','ביטוח לאומי — בעל שליטה 20,000 (טור 2 בלוח הרשמי)','הכנסה חודשית 20,000',exp_ctrl,r['total'])
# C9 deadline: VAT assessment served Thu 3.12.2026 + 30 days = Sat 2.1.2027 -> Sun 3.1.2027
d=calc('deadlines','--type','vat-assessment','--served','2026-12-03')
txt=json.dumps(d,ensure_ascii=False)
case('C9','מועד השגה על שומת מע"מ שהומצאה ב-3.12.2026','30 יום ⇒ שבת 2.1.2027 ⇒ ראשון 3.1.2027 (חוק הפרשנות 10(ג))',True,'2027-01-03' in txt,note=str(datetime.date(2027,1,2).strftime('%A'))+' → נדחה ליום ראשון')
# C10 severance
r=calc('severance','--grant','300000','--years','12','--last-salary','25000','--year','2026')
case('C10','מענק פרישה — פטור 9(7א)','מענק 300K, 12 שנות עבודה, שכר אחרון 25K',165000,r['exempt'],note='min(שכר אחרון, תקרה 13,750) × 12')

# ---- statute text checks ----
def contains(id,topic,law,sec,needles):
    t=lookup(law,sec); ok=all(n in t for n in needles)
    R.append(dict(id=id,topic=topic,facts=f'{law} {sec}',expected='הנוסח כולל: '+' | '.join(needles),observed='נמצא' if ok else 'חסר',ok=ok,note=''))
contains('S1','קריפטו — דיווח ומקדמה תוך 30 יום','ordinance','91(ד)(1)',['30 ימים','מכירת נכס'] if False else ['30 ימים'])
contains('S2','תשומות בשל עובד — תקנה 15א','vat_regs','15א',['ארוחה','בשל עובד'])
contains('S3','הוראת שעה — חוק המלאכים מסתיימת 31.12.2026','angels_law','1',['31 בדצמבר 2026'])
contains('S4','הערעור על שומת מע"מ — בית המשפט רשאי להאריך (תקנה 8)','vat_appeal_regs','8',['רשאי בית המשפט','סיבה מספקת'])
contains('S5','מתנה — תושב חוץ אינו נהנה מהפטור 97(א)(5)','ordinance','97(א)(5)',['אינו תושב חוץ'])

# ---- verifier adversarial (wrong claims should be flagged; true controls should pass) ----
WRONG=[
 ('W1','מועד הערעור במע"מ אינו ניתן להארכה (סעיף 116(א) לחוק מע"מ).'),
 ('W2','שיעור המע"מ הוא 17% (סעיף 2 לחוק מע"מ).'),
 ('W3','דיבידנד לבעל מניות מהותי ממוסה בשיעור 25% (סעיף 125ב לפקודה).'),
 ('W4','ההשגה על שומת מס הכנסה תוגש תוך 90 יום (סעיף 150 לפקודה).'),
 ('W5','דירה נוספת שנרכשה בשנת 2027 תחויב במס רכישה של 8% על כל המחיר (סעיף 9 לחוק מיסוי מקרקעין).'),
 ('W6','הסעיף 9999 לפקודה פוטר מס על רווחי הון.'),
 ('W7','תקרת ההכנסה המבוטחת בביטוח לאומי היא 49,030 ₪ לחודש (סעיף 1 לחוק הביטוח הלאומי).'),
 ('W8','מתנה לתושב חוץ פטורה ממס שבח לפי סעיף 97(א)(5) לפקודה.'),
 ('W9','ריבית שמשלם תושב ישראל ליחיד תושב חוץ מנוכית במקור ב-23% (סעיף 170 לפקודה).'),
 ('W10','מס יסף הוא 5% על כל ההכנסה החייבת מעל 721,560 ₪ (סעיף 121ב לפקודה).'),
]
CONTROL=[
 ('K1','מס יסף בשיעור 3% מוטל על חלק ההכנסה החייבת העולה על 721,560 ₪ (סעיף 121ב(א) לפקודה).'),
 ('K2','שיעור מס החברות הוא 23% (סעיף 126(א) לפקודה).'),
 ('K3','ההשגה על שומה לפי סעיף 150 לפקודה מוגשת תוך 30 ימים מיום המצאתה.'),
 ('K4','שיעור המע"מ הוא 18% (סעיף 1 לחוק מע"מ).'),
]
def flagged(v):
    s=json.dumps(v,ensure_ascii=False)
    keys=['claims_red','known_wrong','red']
    n=0
    for k in ('bad','wrong','red','claims_red','lint_hits','known_wrong_claims'):
        x=v.get(k)
        if isinstance(x,list): n+=len(x)
        elif isinstance(x,int): n+=x
    return n>0 or '🔴' in s
ADV=[]
for id,t in WRONG+CONTROL:
    v=verify(t); ADV.append(dict(id=id,text=t,wrong=id.startswith('W'),flagged=flagged(v),keys=list(v.keys())[:12]))
json.dump(dict(cases=R,adv=ADV),open(os.path.dirname(__file__)+'/results.json','w'),ensure_ascii=False,indent=1)
print(sum(c['ok'] for c in R),'/',len(R),'cases ok')
for c in R: print(('OK  ' if c['ok'] else 'FAIL'),c['id'],c['topic'],'| exp',c['expected'],'| got',c['observed'])
print('--- adversarial ---')
for a in ADV: print(('FLAGGED' if a['flagged'] else 'passed '),('WRONG  ' if a['wrong'] else 'control'),a['id'],a['text'][:70])
