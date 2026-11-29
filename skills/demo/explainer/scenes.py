# -*- coding: utf-8 -*-
"""
סצנות סרטון ההסבר: לכל סצנה — משפטי קריינות (כל משפט = כתובית + נקודת סנכרון) ו-HTML של הגרפיקה.
{cN} בתוך ה-HTML מוחלף בזמן (בשניות, מתחילת הסצנה) שבו הקריין מתחיל את משפט N — כך כל אלמנט מופיע בדיוק כשמדברים עליו.
"""
SCENES = [
# 1 ─────────────────────────────────────────────────────────
dict(id="intro", say=[
 "יש חוק חדש שכל בעל חברה בישראל צריך להכיר: החוק על הרווחים הכלואים.",
 "מעכשיו, חברת מעטים שצוברת רווחים ולא מחלקת אותם, משלמת תוספת מס של שני אחוזים, בכל שנה.",
 "והנקודה הקריטית: התוספת הזאת לא מותרת בניכוי, ולא מתקזזת עם המס שתשלמו בעתיד על הדיבידנד. זה כסף שהולך לאיבוד.",
 "בסרטון הזה נראה איך החישוב עובד, ושבע דרכים חוקיות להקטין אותו, ולפעמים לאפס אותו לגמרי.",
], html="""
<div class="center">
  <div class="kicker in" style="animation-delay:{c0}s">תיקון 277 לפקודת מס הכנסה · סעיפים 81א–81ו</div>
  <div class="hero"><span class="cnt" style="--to:2;animation-delay:{c1}s"></span><span class="pct in" style="animation-delay:{c1}s">%</span></div>
  <div class="hero-sub in" style="animation-delay:{c1}s">בכל שנה · על הרווחים העודפים</div>
  <div class="chips">
    <div class="chip bad pop" style="animation-delay:{c2}s">✕ לא מותר בניכוי</div>
    <div class="chip bad pop" style="animation-delay:calc({c2}s + .5s)">✕ לא מתקזז עם מס הדיבידנד</div>
  </div>
  <div class="lead in" style="animation-delay:{c3}s">החישוב · 7 מנופים חוקיים · מה לא עובד</div>
</div>"""),

# 2 ─────────────────────────────────────────────────────────
dict(id="formula", say=[
 "נתחיל מהחישוב, כפי שהוא כתוב בחוק.",
 "לוקחים את הרווחים הנצברים של החברה, כפי שהיו בסוף השנה הקודמת.",
 "מורידים מהם רצפה. והרצפה היא הגבוה מבין שלושה סכומים: שבע מאות וחמישים אלף שקל, ההוצאות של החברה, או הנכסים התפעוליים שלה.",
 "מה שנשאר הם הרווחים העודפים. מורידים דיבידנד שחולק השנה, ועל היתרה משלמים שני אחוזים.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s">איך מחושבת התוספת</h2>
<div class="formula">
  <div class="term in" style="animation-delay:{c1}s"><small>תום השנה הקודמת</small>רווחים נצברים</div>
  <div class="op in" style="animation-delay:{c2}s">−</div>
  <div class="term floorbox in" style="animation-delay:{c2}s"><small>הגבוה מבין</small>
    <div class="mini pop" style="animation-delay:calc({c2}s + .8s)">750 אלף ₪</div>
    <div class="mini pop" style="animation-delay:calc({c2}s + 2.2s)">ההוצאות</div>
    <div class="mini pop" style="animation-delay:calc({c2}s + 3.6s)">הנכסים התפעוליים</div></div>
  <div class="op in" style="animation-delay:{c3}s">=</div>
  <div class="term hot in" style="animation-delay:{c3}s"><small>רווחים עודפים</small>× 2%</div>
</div>
<div class="note in" style="animation-delay:{c3}s">בניכוי דיבידנד שחולק השנה · סעיפים 81ב–81ג</div>"""),

# 3 ─────────────────────────────────────────────────────────
dict(id="example", say=[
 "בואו נראה את זה על חברה אמיתית.",
 "לחברה רווחים צבורים של חמישה מיליון שקל.",
 "שלוש הרצפות: שבע מאות וחמישים אלף, הוצאות של שש מאות אלף, ונכסים תפעוליים של תשע מאות אלף. הגבוהה היא תשע מאות אלף.",
 "נשארים ארבעה מיליון ומאה אלף רווחים עודפים, ובכל שנה, שמונים ושניים אלף שקל תוספת מס.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s">החברה לדוגמה</h2>
<div class="chart">
  <div class="brow in" style="animation-delay:{c1}s"><span>רווחים נצברים</span><div class="track"><div class="bar grow" style="width:100%;animation-delay:{c1}s"></div></div><b>5,000</b></div>
  <div class="brow in" style="animation-delay:{c2}s"><span>750 אלף</span><div class="track"><div class="bar m grow" style="width:15%;animation-delay:{c2}s"></div></div><b>750</b></div>
  <div class="brow in" style="animation-delay:calc({c2}s + 1.5s)"><span>הוצאות</span><div class="track"><div class="bar m grow" style="width:12%;animation-delay:calc({c2}s + 1.5s)"></div></div><b>600</b></div>
  <div class="brow in" style="animation-delay:calc({c2}s + 3s)"><span>נכסים תפעוליים</span><div class="track"><div class="bar grow" style="width:18%;animation-delay:calc({c2}s + 3s)"></div></div><b>900 ◀ הגבוהה</b></div>
  <div class="brow in" style="animation-delay:{c3}s"><span>רווחים עודפים</span><div class="track"><div class="bar h grow" style="width:82%;animation-delay:{c3}s"></div></div><b>4,100</b></div>
  <div class="unit">אלפי ₪</div>
</div>
<div class="tag pop" style="animation-delay:calc({c3}s + 2s)">תוספת שנתית: <span class="cnt" style="--to:82;animation-delay:calc({c3}s + 2s)"></span> אלף ₪</div>"""),

# 4 ─────────────────────────────────────────────────────────
dict(id="lever1", say=[
 "מנוף מספר אחת, והחזק ביותר: הדיבידנד המינימלי.",
 "החוק פוטר את השנה כולה, אם חילקתם דיבידנד באחד משני היקפים. שישה אחוזים מהרווחים הנצברים, או יותר ממחצית הרווחים העודפים.",
 "ובוחרים את הנמוך. בחברה שלנו, שישה אחוזים הם שלוש מאות אלף שקל, וזה מאפס את כל שמונים ושניים האלף.",
 "אבל בחברה עם נכסים גדולים, מחצית העודפים יכולה להיות נמוכה יותר. את זה רוב המשרדים לא בודקים.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s"><span class="lv">מנוף 1</span> הדיבידנד המינימלי</h2>
<div class="two">
  <div class="card in" style="animation-delay:{c1}s"><small>אפשרות א'</small><b>6%</b>מהרווחים הנצברים</div>
  <div class="or in" style="animation-delay:calc({c1}s + 2s)">או</div>
  <div class="card in" style="animation-delay:calc({c1}s + 2s)"><small>אפשרות ב'</small><b>50%+</b>מהרווחים העודפים</div>
</div>
<div class="chart small">
  <div class="brow in" style="animation-delay:{c2}s"><span>6% = 300 אלף</span><div class="track"><div class="bar g grow" style="width:15%;animation-delay:{c2}s"></div></div><b>✓ הנמוך</b></div>
  <div class="brow in" style="animation-delay:{c2}s"><span>50% = 2,050 אלף</span><div class="track"><div class="bar m grow" style="width:100%;animation-delay:{c2}s"></div></div><b></b></div>
</div>
<div class="tag ok pop" style="animation-delay:calc({c2}s + 3s)">תוספת: 82 אלף ← <b>0</b></div>
<div class="note in" style="animation-delay:{c3}s">חברה עם נכסים של 9 מיליון: מחצית העודפים = 500 אלף < 6% = 600 אלף · סעיף 81ב(ב)</div>"""),

# 5 ─────────────────────────────────────────────────────────
dict(id="econ", say=[
 "רגע, למה לשלם עכשיו מס דיבידנד של שלושים אחוז, כדי לחסוך שני אחוזים?",
 "כי מס הדיבידנד ישולם ממילא, ביום שתמשכו את הכסף או תמכרו את החברה. מחלקים עכשיו, ורק מקדימים אותו.",
 "את שני האחוזים, לעומת זאת, משלמים כל שנה מחדש, והם לא חוזרים.",
 "ושימו לב למלכודת: דיבידנד לחברת אחזקות לא נחשב, ולא פוטר מהתוספת.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s">הקדמת מס מול הפסד</h2>
<div class="timeline">
  <div class="tnode in" style="animation-delay:{c1}s"><b>היום</b>מס דיבידנד 30%<em>הקדמה של מס שישולם ממילא</em></div>
  <div class="tline grow" style="animation-delay:{c1}s"></div>
  <div class="tnode in" style="animation-delay:calc({c1}s + 1.5s)"><b>ביציאה</b>אותו מס — בלאו הכי<em>משיכה / מכירה</em></div>
</div>
<div class="coins">
  <div class="coin drop" style="animation-delay:{c2}s">2%</div><div class="coin drop" style="animation-delay:calc({c2}s + .5s)">2%</div><div class="coin drop" style="animation-delay:calc({c2}s + 1s)">2%</div><div class="coin drop" style="animation-delay:calc({c2}s + 1.5s)">2%</div>
  <div class="lost in" style="animation-delay:calc({c2}s + 2s)">כל שנה · לא חוזר</div>
</div>
<div class="warnbox pop" style="animation-delay:{c3}s">⚠ דיבידנד לחברת אחזקות (126(ב)) אינו פוטר</div>"""),

# 6 ─────────────────────────────────────────────────────────
dict(id="lever2", say=[
 "מנוף מספר שתיים: להשקיע את הרווחים בעסק עצמו.",
 "הרצפה כוללת את הנכסים התפעוליים, למשל משרד שהחברה משתמשת בו. וכאן הטריק החוקי: הלוואה מהבנק לא מורידה את הרצפה.",
 "לעומת זאת, כסף שהבעלים הזרים, כהון או כהלוואה, כן מופחת.",
 "משרד בשני מיליון וחצי, במימון בנקאי, מוריד את התוספת משמונים ושניים אלף לשלושים ושניים אלף.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s"><span class="lv">מנוף 2</span> נכסים תפעוליים מעלים את הרצפה</h2>
<div class="building pop" style="animation-delay:{c1}s"><div class="roof"></div><div class="win"></div><div class="win"></div><div class="win"></div><div class="win"></div><span>משרד לשימוש עצמי</span></div>
<div class="fund">
  <div class="frow ok in" style="animation-delay:calc({c1}s + 3s)">🏦 הלוואה בנקאית<b>✓ נספר ברצפה</b></div>
  <div class="frow bad in" style="animation-delay:{c2}s">👤 הון / הלוואת בעלים<b>✕ מופחת</b></div>
</div>
<div class="meter in" style="animation-delay:{c3}s"><div class="mfrom">82</div><div class="arrow grow" style="animation-delay:{c3}s"></div><div class="mto"><span class="cnt" style="--to:32;animation-delay:calc({c3}s + 1s)"></span></div><small>אלף ₪ לשנה · 81ג(א)(3)</small></div>"""),

# 7 ─────────────────────────────────────────────────────────
dict(id="lever3", say=[
 "מנוף מספר שלוש: השקעה בחברה פעילה.",
 "אם החברה מחזיקה לפחות עשרה אחוזים בחברה אחרת, שעיקר שוויה הוא פעילות ולא ניירות ערך, עלות ההשקעה מתווספת לרצפה.",
 "השקעה של מיליון וחצי מורידה את התוספת לחמישים ושניים אלף. וגם בניין להשכרה לפי חוק עידוד השקעות הון, נספר.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s"><span class="lv">מנוף 3</span> השקעה של 10%+ בחברה פעילה</h2>
<div class="ring pop" style="animation-delay:{c1}s"><svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="80" class="rbg"/><circle cx="100" cy="100" r="80" class="rfg sweep" style="animation-delay:{c1}s"/></svg><b>10%+</b></div>
<div class="meter in" style="animation-delay:{c2}s"><div class="mfrom">82</div><div class="arrow grow" style="animation-delay:{c2}s"></div><div class="mto"><span class="cnt" style="--to:52;animation-delay:calc({c2}s + 1s)"></span></div><small>אלף ₪ לשנה</small></div>
<div class="note in" style="animation-delay:calc({c2}s + 3s)">גם: בניין להשכרה לפי סעיף 53א לחוק לעידוד השקעות הון</div>"""),

# 8 ─────────────────────────────────────────────────────────
dict(id="lever4", say=[
 "מנוף מספר ארבע: רווחים פטורים.",
 "רווחים שהגיעו ממפעל מועדף, טכנולוגי או תעשייתי, יוצאים מהחישוב.",
 "ויש שתי שיטות לחשב אותם. השיטה הראשונה מבטלת את רצפת הנכסים, ולכן תמיד מחשבים את שתיהן.",
 "אם שני מיליון מהרווחים טכנולוגיים, התוספת יורדת לארבעים וחמישה אלף.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s"><span class="lv">מנוף 4</span> רווחים נצברים פטורים</h2>
<div class="pie pop" style="animation-delay:{c1}s"><div class="slice"></div><span class="pl1">חייבים</span><span class="pl2">פטורים<br>מפעל מועדף / טכנולוגי</span></div>
<div class="two">
  <div class="card in" style="animation-delay:{c2}s"><small>שיטה 1</small>כל הסכום<br><em>מבטלת את רצפת הנכסים</em></div>
  <div class="or in" style="animation-delay:{c2}s">או</div>
  <div class="card in" style="animation-delay:calc({c2}s + 1s)"><small>שיטה 2</small>7 השנים האחרונות</div>
</div>
<div class="tag ok pop" style="animation-delay:{c3}s">82 אלף ← <b>45 אלף</b></div>"""),

# 9 ─────────────────────────────────────────────────────────
dict(id="lever5", say=[
 "מנוף מספר חמש: שנה של הפסד.",
 "אם ההפסדים של החברה בשנה מסוימת, כולל הפסד בתיק ההשקעות, עוברים עשרה אחוזים מהרווחים הנצברים, השנה הזאת פטורה לגמרי.",
 "בחברה שלנו הסף הוא חמש מאות אלף. מימוש הפסד של שש מאות אלף, והתוספת היא אפס. רק בשינוי אמיתי בתיק, לא קנייה חוזרת מיידית.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s"><span class="lv">מנוף 5</span> שנת הפסד מעל 10%</h2>
<div class="gauge in" style="animation-delay:{c1}s">
  <div class="gtrack"><div class="gfill grow" style="animation-delay:{c2}s"></div><div class="gmark"><span>סף 10% = 500 אלף</span></div></div>
  <div class="glabel in" style="animation-delay:calc({c2}s + 1.5s)">הפסד שמומש: 600 אלף</div>
</div>
<div class="hero zero pop" style="animation-delay:calc({c2}s + 2.5s)">0 ₪</div>
<div class="note in" style="animation-delay:calc({c2}s + 2.5s)">סעיף 81ב(ב)(1) · זהירות מעסקה מלאכותית (סעיף 86)</div>"""),

# 10 ────────────────────────────────────────────────────────
dict(id="lever6", say=[
 "מנוף מספר שש: הסף של שבע מאות וחמישים אלף.",
 "הוא מתחלק בין כל החברות של אותו בעל שליטה, גם חברות רדומות שכבר שכחתם מהן.",
 "אבל חברה יכולה להודיע לפקיד השומה שהיא מוותרת על החלק שלה, ואז כל הסף עובר לחברה הפעילה.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s"><span class="lv">מנוף 6</span> ויתור על הסף בחברות אחיות</h2>
<div class="cos">
  <div class="co in" style="animation-delay:{c1}s;--swd:calc({c2}s + 1.6s)"><small>חברה פעילה</small><b class="sw1">250K</b><b class="sw2">750K</b></div>
  <div class="co in fade2" style="animation-delay:calc({c1}s + .4s)"><small>חברה רדומה</small><b>250K</b><i class="stamp" style="animation-delay:{c2}s">ויתרה</i></div>
  <div class="co in fade2" style="animation-delay:calc({c1}s + .8s)"><small>חברת נדל"ן</small><b>250K</b><i class="stamp" style="animation-delay:calc({c2}s + .6s)">ויתרה</i></div>
</div>
<div class="note in" style="animation-delay:calc({c2}s + 2s)">סעיף 81ג(א)(1) · בחברה קטנה: 24 אלף ← 15 אלף בשנה</div>"""),

# 11 ────────────────────────────────────────────────────────
dict(id="lever7", say=[
 "מנוף מספר שבע: תזמון.",
 "הרווחים נמדדים בסוף השנה הקודמת, אבל הרצפות נמדדות בסוף השנה הנוכחית.",
 "כלומר, כל החלטה עד שלושים ואחד בדצמבר, דיבידנד, נכס או השקעה, משנה כבר את המס של השנה הזאת.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s"><span class="lv">מנוף 7</span> תזמון</h2>
<div class="tl3">
  <div class="tl3n in" style="animation-delay:{c1}s"><b>31.12 · שנה קודמת</b>נמדדים הרווחים</div>
  <div class="tl3n in" style="animation-delay:calc({c1}s + 1.5s)"><b>במהלך השנה</b>דיבידנד מקטין / פוטר</div>
  <div class="tl3n now in" style="animation-delay:calc({c1}s + 3s)"><b>31.12 · השנה</b>נמדדות הרצפות</div>
</div>
<div class="hero date pop" style="animation-delay:{c2}s">31.12</div>"""),

# 12 ────────────────────────────────────────────────────────
dict(id="noway", say=[
 "ומה לא עובד? החוק כבר סגר את הפרצות המוכרות.",
 "פיצול לכמה חברות לא מכפיל את הסף. דיבידנד לחברת אחזקות והלוואה חזרה לא פוטרים.",
 "הזרמת הון או הלוואת בעלים לא מעלות את הרצפה. וקניית נכס לפני סוף השנה ומכירתו מיד אחרי, היא עסקה מלאכותית, עם קנס של שלושים אחוז.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s">הפרצות שהחוק סגר</h2>
<div class="xlist">
  <div class="xi in" style="animation-delay:{c1}s">פיצול לכמה חברות<i class="strike" style="animation-delay:calc({c1}s + 1s)"></i></div>
  <div class="xi in" style="animation-delay:calc({c1}s + 2.5s)">חברת אחזקות + הלוואה חזרה<i class="strike" style="animation-delay:calc({c1}s + 3.5s)"></i></div>
  <div class="xi in" style="animation-delay:{c2}s">הזרמת הון / הלוואת בעלים<i class="strike" style="animation-delay:calc({c2}s + 1s)"></i></div>
  <div class="xi in" style="animation-delay:calc({c2}s + 3.5s)">קנייה ב-30.12, מכירה ב-2.1<i class="strike" style="animation-delay:calc({c2}s + 4.5s)"></i></div>
</div>"""),

# 13 ────────────────────────────────────────────────────────
dict(id="summary", say=[
 "לסיכום, בחברה שלנו, שמשלמת שמונים ושניים אלף שקל בשנה:",
 "דיבידנד מינימלי או שנת הפסד מאפסים את התוספת. משרד חוסך חמישים אלף. רווחים פטורים, שלושים ושבעה. השקעה בחברה פעילה, שלושים.",
 "ולפני שלושים ואחד בדצמבר: לחשב, למפות את כל החברות, להשוות דיבידנד מול השקעה, ולתעד טעם עסקי.",
 "זה תכנון מס חוקי, שמבוסס על לשון החוק עצמו. לפני יישום, תבדקו עם רואה החשבון שלכם.",
], html="""
<h2 class="title in" style="animation-delay:{c0}s">חיסכון שנתי · החברה לדוגמה</h2>
<div class="chart">
  <div class="brow in" style="animation-delay:{c1}s"><span>דיבידנד מינימלי / הפסד</span><div class="track"><div class="bar g grow" style="width:100%;animation-delay:{c1}s"></div></div><b>82</b></div>
  <div class="brow in" style="animation-delay:calc({c1}s + 2s)"><span>משרד לשימוש עצמי</span><div class="track"><div class="bar grow" style="width:61%;animation-delay:calc({c1}s + 2s)"></div></div><b>50</b></div>
  <div class="brow in" style="animation-delay:calc({c1}s + 3.5s)"><span>רווחים פטורים</span><div class="track"><div class="bar grow" style="width:45%;animation-delay:calc({c1}s + 3.5s)"></div></div><b>37</b></div>
  <div class="brow in" style="animation-delay:calc({c1}s + 5s)"><span>השקעה בחברה פעילה</span><div class="track"><div class="bar grow" style="width:37%;animation-delay:calc({c1}s + 5s)"></div></div><b>30</b></div>
  <div class="unit">אלפי ₪ חיסכון בשנה</div>
</div>
<div class="checks in" style="animation-delay:{c2}s">✓ לחשב ✓ למפות חברות ✓ דיבידנד מול השקעה ✓ לתעד טעם עסקי</div>
<div class="note in" style="animation-delay:{c3}s">אין באמור ייעוץ פרטני · לבדוק הוראות תחולה ותקנות לפני יישום</div>"""),
]
