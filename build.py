#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يولّد index.html من data.json (سجل الباكلينك) و topsites.json (أفضل المواقع التراكمي)."""
import json, html, datetime, os

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data.json")
TOP  = os.path.join(BASE, "topsites.json")
OUT  = os.path.join(BASE, "index.html")

STATUS_AR = {"published":"منشور","pending":"قيد المراجعة","failed":"فشل","skipped":"متخطى"}
TYPE_AR = {"directory":"دليل أعمال","web2.0":"Web 2.0 / بروفايل","bookmark":"بوك مارك",
           "social":"شبكة اجتماعية","guestpost":"مقال / جيست بوست","blog":"مدونة"}
LINK_AR = {"dofollow":"Dofollow","nofollow":"Nofollow","unknown":"غير محدد"}
MODEL_AR = {"editorial":"فرصة تحريرية حقيقية","paid":"رعاية/إعلان مدفوع","avoid":"نتخطاه"}
MODEL_CLS = {"paid":"s-pending","editorial":"s-published","avoid":"s-failed"}

def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)

def fmt(n):
    if n in (None, ""):
        return "—"
    try:
        return f"{int(n):,}"
    except Exception:
        return esc(n)

def main():
    d = json.load(open(DATA, encoding="utf-8"))
    site, entries = d.get("site", {}), d.get("entries", [])
    tops = []
    if os.path.exists(TOP):
        tops = json.load(open(TOP, encoding="utf-8")).get("sites", [])
    entries = sorted(entries, key=lambda e: (e.get("ts",""), e.get("date","")), reverse=True)
    tops_sorted = sorted(tops, key=lambda t: (t.get("added_date",""), t.get("score") or 0), reverse=True)

    total = len(entries)
    pub  = sum(1 for e in entries if e.get("status")=="published")
    fail = sum(1 for e in entries if e.get("status")=="failed")
    skip = sum(1 for e in entries if e.get("status")=="skipped")
    domains = len({(e.get("domain") or "").lower() for e in entries if e.get("domain")})
    dof = sum(1 for e in entries if e.get("link_type")=="dofollow" and e.get("status")=="published")
    rate = round(pub*100.0/total,1) if total else 0.0

    days = {}
    for e in entries:
        days.setdefault(e.get("date",""), []).append(e)
    day_keys = sorted(days.keys(), reverse=True)
    day_cards = ""
    for k in day_keys:
        it = days[k]
        day_cards += ('<div class="daycard"><div class="dd">%s</div><div class="dstats">'
                      '<b class="ok">%d</b> منشور · <b class="bad">%d</b> فشل · <b class="warn">%d</b> متخطى</div></div>\n'
                      % (esc(k), sum(1 for x in it if x.get("status")=="published"),
                         sum(1 for x in it if x.get("status")=="failed"),
                         sum(1 for x in it if x.get("status")=="skipped")))

    def row(e, i):
        st = e.get("status",""); url = e.get("profile_url") or ""
        link = ('<a href="%s" target="_blank" rel="noopener nofollow">%s</a>' % (esc(url), esc(e.get("domain") or url))) if url else "—"
        shot = e.get("evidence") or ""
        shot_html = ('<a class="shot" href="%s" target="_blank" rel="noopener">لقطة</a>' % esc(shot)) if shot else ""
        txt = " ".join(str(e.get(k,"")) for k in ("domain","platform","anchor","target","notes","type","status")).lower()
        return ('<tr data-status="%s" data-type="%s" data-date="%s" data-link="%s" data-text="%s">'
                '<td class="num">%d</td>'
                '<td class="plat"><span class="pname">%s</span><span class="ptype">%s</span></td>'
                '<td><span class="badge s-%s">%s</span></td>'
                '<td class="lnk">%s %s</td><td class="anchor">%s</td><td class="lt">%s</td>'
                '<td class="notes">%s</td><td class="dt">%s</td></tr>') % (
                esc(st), esc(e.get("type","")), esc(e.get("date","")), esc(e.get("link_type","unknown")), esc(txt),
                i, esc(e.get("platform")), esc(TYPE_AR.get(e.get("type",""), e.get("type",""))),
                esc(st), esc(STATUS_AR.get(st, st)), link, shot_html, esc(e.get("anchor")),
                esc(LINK_AR.get(e.get("link_type","unknown"), e.get("link_type",""))), esc(e.get("notes")), esc(e.get("date")))

    rows = "\n".join(row(e,i+1) for i,e in enumerate(entries)) or '<tr class="empty"><td colspan="8">لا توجد سجلات بعد.</td></tr>'
    type_opts = "".join('<option value="%s">%s</option>' % (k,v) for k,v in TYPE_AR.items())
    date_opts = "".join('<option value="%s">%s</option>' % (k,k) for k in day_keys)

    def trow(t, i):
        model = t.get("cat") or t.get("model","editorial")
        conf = "" if t.get("confirmed") else ' <span class="unc">غير مؤكد</span>' 
        ev = t.get("evidence_url") or ""
        ev_html = ('<a href="%s" target="_blank" rel="noopener nofollow">الدليل</a>' % esc(ev)) if ev else "—"
        src = ""
        if t.get("tranco"):
            src += '<a class="src" href="%s" target="_blank" rel="noopener nofollow">Tranco</a>' % esc(t.get("tranco_source") or "")
        if t.get("visits") is not None:
            src += '<a class="src" href="%s" target="_blank" rel="noopener nofollow">Semrush</a>' % esc(t.get("visits_source") or "")
        if t.get("created"):
            src += '<a class="src" href="%s" target="_blank" rel="noopener nofollow">RDAP</a>' % esc(t.get("age_source") or "")
        txt = " ".join(str(t.get(k,"")) for k in ("domain","name","category","relevance","benefit","why","model")).lower()
        return ('<tr data-model="%s" data-added="%s" data-score="%s" data-visits="%s" data-rd="%s" data-text="%s">'
                '<td class="num">%d</td>'
                '<td class="plat"><a class="pname" href="https://%s" target="_blank" rel="noopener nofollow">%s</a><span class="ptype">%s · %s</span></td>'
                '<td class="dt">%s</td>'
                '<td class="num2">%s<span class="sub">%s</span></td>'
                '<td class="num2">%s<span class="sub">%s</span></td>'
                '<td class="num2">%s</td>'
                '<td class="num2">%s</td>'
                '<td class="notes">%s</td><td class="notes">%s</td><td class="notes why">%s</td>'
                '<td><span class="badge %s">%s</span><div class="srcline">%s</div></td></tr>') % (
                esc(model), esc(t.get("added_date","")), esc(t.get("score") or 0),
                esc(t.get("visits") or 0), esc(t.get("refdomains") or 0), esc(txt),
                i, esc(t.get("domain")), esc(t.get("name") or t.get("domain")), esc(t.get("domain")), esc(t.get("category","")),
                esc(t.get("added_date","")),
                fmt(t.get("tranco")), esc(("ترتيب Tranco · " + (t.get("tranco_date") or "")) if t.get("tranco") else "غير متاح"),
                fmt(t.get("visits")), esc("زيارة/شهر" + ((" · " + t.get("visits_period")) if t.get("visits_period") else "") if t.get("visits") is not None else "زيارات: غير متاحة"),
                fmt(t.get("refdomains")), fmt(t.get("backlinks")),
                esc(t.get("relevance","")), esc(t.get("benefit","")), esc(t.get("why","")),
                MODEL_CLS.get(model,"s-skipped"), esc(MODEL_AR.get(model, model)) + conf, ev_html + src)

    top_rows = "\n".join(trow(t,i+1) for i,t in enumerate(tops_sorted)) or '<tr class="empty"><td colspan="11">لسه مفيش مواقع مضافة.</td></tr>'
    last_add = max((t.get("added_date","") for t in tops), default="—")
    n_paid = sum(1 for t in tops if t.get("cat") == "paid")
    n_edit = sum(1 for t in tops if t.get("cat") == "editorial")
    n_avoid = sum(1 for t in tops if t.get("cat") == "avoid")
    add_dates = sorted({t.get("added_date","") for t in tops if t.get("added_date")}, reverse=True)
    add_opts = "".join('<option value="%s">%s</option>' % (k,k) for k in add_dates)
    updated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    page = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>سجل الباكلينك اليومي — %(sitename)s</title>
<meta name="robots" content="noindex, nofollow">
<style>
:root{--bg:#0f0b07;--panel:#191209;--panel2:#221809;--line:#3a2a14;--gold:#e8b04b;--gold2:#f6d488;
--txt:#f3e9d8;--mut:#b6a186;--ok:#4ec97a;--bad:#ef6a6a;--warn:#e8b04b;--info:#6aa9ef}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 80%% -10%%,#2a1c0c 0%%,var(--bg) 60%%);color:var(--txt);
font-family:"Tajawal","Segoe UI",Tahoma,Arial,sans-serif;line-height:1.6}
a{color:var(--gold2);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1320px;margin:0 auto;padding:26px 18px 70px}
header.top{display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;
border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:18px}
.brand h1{margin:0;font-size:23px}.brand p{margin:4px 0 0;color:var(--mut);font-size:13px}
.pill{background:var(--panel2);border:1px solid var(--line);border-radius:999px;padding:6px 13px;font-size:12.5px;color:var(--mut)}
.policy{background:rgba(232,176,75,.08);border:1px solid rgba(232,176,75,.35);border-radius:12px;
padding:11px 14px;font-size:13px;color:#f0dcb4;margin-bottom:16px;line-height:1.7}
.unc{font-size:10.5px;color:var(--mut);border:1px solid var(--line);border-radius:6px;padding:0 5px;margin-inline-start:4px}
.tabs{display:flex;gap:8px;margin-bottom:18px;flex-wrap:wrap}
.tab{background:var(--panel);border:1px solid var(--line);color:var(--mut);border-radius:12px 12px 0 0;
padding:11px 20px;cursor:pointer;font-family:inherit;font-size:14.5px;font-weight:700}
.tab.on{background:linear-gradient(180deg,#2b1e0c,#1d1409);color:var(--gold2);border-color:var(--gold)}
.panel{display:none}.panel.on{display:block}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:6px 0 20px}
.kpi{background:linear-gradient(180deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.kpi .v{font-size:25px;font-weight:700;color:var(--gold2)}.kpi .l{font-size:12.5px;color:var(--mut)}
.days{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:18px}
.daycard{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 14px;font-size:13px}
.daycard .dd{color:var(--gold);font-weight:700;font-size:13.5px}
.ok{color:var(--ok)}.bad{color:var(--bad)}.warn{color:var(--warn)}
.controls{display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:var(--panel);
border:1px solid var(--line);border-radius:14px;padding:12px;margin-bottom:16px}
.controls input[type=search]{flex:1 1 240px;min-width:200px;background:#0d0904;border:1px solid var(--line);
color:var(--txt);border-radius:10px;padding:10px 12px;font-family:inherit;font-size:14px}
.controls select{background:#0d0904;border:1px solid var(--line);color:var(--txt);border-radius:10px;
padding:10px;font-family:inherit;font-size:13.5px}
.chips{display:flex;gap:7px;flex-wrap:wrap}
.chip{border:1px solid var(--line);background:#0d0904;color:var(--mut);border-radius:999px;padding:7px 13px;
font-size:13px;cursor:pointer;font-family:inherit}
.chip.on{background:var(--gold);color:#22160a;border-color:var(--gold);font-weight:700}
.count{color:var(--mut);font-size:13px}
table{width:100%%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:14px;
overflow:hidden;font-size:13px}
thead th{background:#1e1509;color:var(--gold);text-align:right;padding:11px 10px;font-weight:700;font-size:12.5px;
border-bottom:1px solid var(--line);white-space:nowrap}
tbody td{padding:10px;border-bottom:1px solid #241a0e;vertical-align:top}
tbody tr:hover{background:#1d1408}
td.num{color:var(--mut);width:38px}td.dt{color:var(--mut);white-space:nowrap;font-size:12.5px}
td.num2{font-weight:700;color:var(--gold2);white-space:nowrap}
td.num2 .sub{display:block;font-weight:400;color:var(--mut);font-size:11px}
.pname{display:block;font-weight:700}.ptype{display:block;color:var(--mut);font-size:11.5px}
.badge{display:inline-block;border-radius:999px;padding:3px 10px;font-size:11.5px;font-weight:700;white-space:nowrap}
.s-published{background:rgba(78,201,122,.15);color:var(--ok);border:1px solid rgba(78,201,122,.35)}
.s-failed{background:rgba(239,106,106,.13);color:var(--bad);border:1px solid rgba(239,106,106,.35)}
.s-skipped{background:rgba(232,176,75,.13);color:var(--warn);border:1px solid rgba(232,176,75,.35)}
.s-pending{background:rgba(106,169,239,.13);color:var(--info);border:1px solid rgba(106,169,239,.35)}
.lt{color:var(--mut);font-size:12.5px;white-space:nowrap}
.notes{color:#cdbca2;font-size:12.5px;max-width:300px}
.why{max-width:340px}
.shot{font-size:11.5px;border:1px solid var(--line);border-radius:6px;padding:1px 6px;margin-inline-start:4px}
.src,.src2{font-size:11px;border:1px solid var(--line);border-radius:6px;padding:1px 6px;margin:2px 2px 0 0;display:inline-block;color:var(--mut)}
.srcline{margin-top:4px}
.empty td{text-align:center;color:var(--mut);padding:30px}
footer{margin-top:26px;color:var(--mut);font-size:12.5px;border-top:1px solid var(--line);padding-top:14px}
footer b{color:var(--gold)}
@media(max-width:820px){table,thead,tbody,tr,td,th{display:block}thead{display:none}
tbody tr{border-bottom:1px solid var(--line);padding:10px}tbody td{border:0;padding:3px 0}
td.notes,td.why{max-width:none}}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <div class="brand">
    <h1>سجل بناء الباكلينك — %(sitename)s</h1>
    <p><a href="%(siteurl)s" target="_blank" rel="noopener">%(siteurl)s</a> · %(sitetype)s</p>
  </div>
  <div class="pill">آخر تحديث: %(updated)s</div>
</header>

<div class="policy">
  جوجل بتعتبر بناء اللينكات الآلي والأدلة منخفضة الجودة ومزارع اللينكات مخالفة لسياساتها. اللي بنعمله هنا لينكات مجانية حقيقية على منصات فيها بروفايل ومحتوى فعلي — مش شراء ترتيب، ومفيش لينكات مدفوعة جوّه التنفيذ.
</div>

<div class="tabs">
  <button class="tab on" data-p="p-log">سجل الباكلينك اليومي</button>
  <button class="tab" data-p="p-top">أفضل المواقع (تراكمي)</button>
</div>

<section class="panel on" id="p-log">
<div class="kpis">
  <div class="kpi"><div class="v">%(total)d</div><div class="l">إجمالي المحاولات</div></div>
  <div class="kpi"><div class="v" style="color:var(--ok)">%(pub)d</div><div class="l">منشور فعليًا</div></div>
  <div class="kpi"><div class="v" style="color:var(--bad)">%(fail)d</div><div class="l">فشل (بسبب مسجّل)</div></div>
  <div class="kpi"><div class="v" style="color:var(--warn)">%(skip)d</div><div class="l">متخطى (بسبب مسجّل)</div></div>
  <div class="kpi"><div class="v">%(domains)d</div><div class="l">نطاق مختلف</div></div>
  <div class="kpi"><div class="v">%(dof)d</div><div class="l">Dofollow منشور</div></div>
  <div class="kpi"><div class="v">%(rate)s%%</div><div class="l">نسبة النجاح</div></div>
</div>
<div class="days">
%(day_cards)s</div>
<div class="controls">
  <input type="search" id="q" placeholder="بحث: اسم الموقع، النطاق، نص الرابط، ملاحظة…">
  <div class="chips" id="chips">
    <button class="chip on" data-s="all">الكل</button>
    <button class="chip" data-s="published">منشور</button>
    <button class="chip" data-s="failed">فشل</button>
    <button class="chip" data-s="skipped">متخطى</button>
    <button class="chip" data-s="pending">قيد المراجعة</button>
  </div>
  <select id="ftype"><option value="">كل الأنواع</option>%(type_opts)s</select>
  <select id="flink"><option value="">كل أنواع الروابط</option><option value="dofollow">Dofollow</option>
    <option value="nofollow">Nofollow</option><option value="unknown">غير محدد</option></select>
  <select id="fdate"><option value="">كل الأيام</option>%(date_opts)s</select>
  <span class="count" id="cnt"></span>
</div>
<table id="tbl">
  <thead><tr><th>#</th><th>الموقع / المنصة</th><th>الحالة</th><th>الرابط</th><th>نص الرابط</th>
  <th>نوع الرابط</th><th>ملاحظات</th><th>التاريخ</th></tr></thead>
  <tbody>
%(rows)s
  </tbody>
</table>
<footer>
  <b>منهجية:</b> كل صف محاولة واحدة. «منشور» = الحساب/الإدراج اتعمل فعليًا والرابط ظهر على الصفحة.
  الموقع اللي رفض أو طلب دفع أو احتاج تحقق مش ممكن يتسجل «فشل» أو «متخطى» وسببه مكتوب — ومش محسوب باكلينك.
  النشر المدفوع مستبعد من التنفيذ بالكامل. مفيش مزارع روابط، ولا نصوص مكرّرة، ولا حشو كلمات مفتاحية.
</footer>
</section>

<section class="panel" id="p-top">
<div class="kpis">
  <div class="kpi"><div class="v">%(n_top)d</div><div class="l">موقع في القائمة التراكمية</div></div>
  <div class="kpi"><div class="v">%(last_add)s</div><div class="l">آخر إضافة</div></div>
  <div class="kpi"><div class="v" style="color:var(--ok)">%(n_edit)d</div><div class="l">فرصة تحريرية</div></div>
  <div class="kpi"><div class="v" style="color:var(--warn)">%(n_paid)d</div><div class="l">رعاية/إعلان مدفوع</div></div>
  <div class="kpi"><div class="v" style="color:var(--bad)">%(n_avoid)d</div><div class="l">نتخطاه</div></div>
</div>
<div class="controls">
  <input type="search" id="q2" placeholder="بحث في المواقع الموصى بها…">
  <div class="chips" id="chips2">
    <button class="chip on" data-m="all">الكل</button>
    <button class="chip" data-m="editorial">فرصة تحريرية</button>
    <button class="chip" data-m="paid">رعاية/إعلان مدفوع</button>
    <button class="chip" data-m="avoid">نتخطاه</button>
  </div>
  <select id="fadd"><option value="">كل تواريخ الإضافة</option>%(add_opts)s</select>
  <select id="fsort"><option value="new">الأحدث إضافة</option><option value="rank">الأقوى ترتيبًا (Tranco)</option>
    <option value="visits">الأكثر زيارات</option><option value="rd">الأكثر دومينات مرجّعة</option></select>
  <span class="count" id="cnt2"></span>
</div>
<table id="tbl2">
  <thead><tr><th>#</th><th>الموقع</th><th>تاريخ الإضافة</th><th>ترتيب Tranco</th><th>زيارات/شهر</th>
  <th>دومينات مرجّعة</th><th>باكلينك</th><th>ارتباطه بمجالنا</th><th>الفايدة المتوقعة</th>
  <th>سبب الاختيار</th><th>التصنيف</th></tr></thead>
  <tbody>
%(top_rows)s
  </tbody>
</table>
<footer>
  <b>منهجية التبويب:</b> القائمة تراكمية — كل يوم تتضاف مواقع جديدة، والقديم ما يتمسحش. الأرقام كلها من مصادر عامة مفتوحة:
  ترتيب Tranco (tranco-list.eu، بيتحدث يوميًا)، الزيارات والدومينات المرجّعة من صفحة Semrush العامة للدومين، وعمر الدومين من RDAP.
  أي رقم مش متاح من مصدر موثّق مكتوب «غير متاح» بدل تقدير من غير دليل.
  <b>عمود التصنيف</b> بيقول الموقع بيبيع لينكات مدفوعة ولا بيقبل نشر تحريري حقيقي ولا الاتنين — والدليل مربوط في نفس الخلية.
  بيع الإعلانات مش معناه بيع لينكات dofollow: الإعلان المدفوع في الغالب بيطلع بلينك nofollow أو بدون لينك. عمود «نموذج النشر» بيوصف اللي الموقع بيعرضه فعلاً على صفحته، والدليل مربوط في نفس الخلية. شراء لينكات تمرّر سلطة الدومين مخالف لسياسات جوجل وممكن يضر الموقع — القرار قرارك، والعمود ده موجود عشان تشوف الصورة كاملة.
</footer>
</section>
</div>

<script>
(function(){
  function tabs(){var bt=document.querySelectorAll('.tab');bt.forEach(function(b){b.addEventListener('click',function(){
    bt.forEach(function(x){x.classList.remove('on')});document.querySelectorAll('.panel').forEach(function(p){p.classList.remove('on')});
    b.classList.add('on');document.getElementById(b.dataset.p).classList.add('on');});});}
  tabs();
  var q=document.getElementById('q'),rows=[].slice.call(document.querySelectorAll('#tbl tbody tr')),
      chips=document.querySelectorAll('#chips .chip'),ftype=document.getElementById('ftype'),
      flink=document.getElementById('flink'),fdate=document.getElementById('fdate'),cnt=document.getElementById('cnt'),
      st={s:'all',q:'',type:'',link:'',date:''};
  function apply(){var n=0;rows.forEach(function(r){
    if(!r.dataset.status&&!r.dataset.text)return;var ok=true;
    if(st.s!=='all'&&r.dataset.status!==st.s)ok=false;
    if(st.type&&r.dataset.type!==st.type)ok=false;
    if(st.link&&r.dataset.link!==st.link)ok=false;
    if(st.date&&r.dataset.date!==st.date)ok=false;
    if(st.q&&(r.dataset.text||'').indexOf(st.q)===-1)ok=false;
    r.style.display=ok?'':'none';if(ok)n++;});
    if(cnt)cnt.textContent=n+' نتيجة';}
  if(q){q.addEventListener('input',function(){st.q=this.value.trim().toLowerCase();apply();});}
  chips.forEach(function(c){c.addEventListener('click',function(){chips.forEach(function(x){x.classList.remove('on')});
    c.classList.add('on');st.s=c.dataset.s;apply();});});
  if(ftype)ftype.addEventListener('change',function(){st.type=this.value;apply();});
  if(flink)flink.addEventListener('change',function(){st.link=this.value;apply();});
  if(fdate)fdate.addEventListener('change',function(){st.date=this.value;apply();});
  apply();

  var q2=document.getElementById('q2'),rows2=[].slice.call(document.querySelectorAll('#tbl2 tbody tr')),
      chips2=document.querySelectorAll('#chips2 .chip'),fadd=document.getElementById('fadd'),
      fsort=document.getElementById('fsort'),cnt2=document.getElementById('cnt2'),
      s2={m:'all',q:'',add:''};
  function num(r,k){var v=parseFloat(r.dataset[k]||'0');return isNaN(v)?0:v;}
  function apply2(){var n=0;rows2.forEach(function(r){
    if(!r.dataset.model&&!r.dataset.text)return;var ok=true;
    if(s2.m!=='all'&&r.dataset.model!==s2.m)ok=false;
    if(s2.add&&r.dataset.added!==s2.add)ok=false;
    if(s2.q&&(r.dataset.text||'').indexOf(s2.q)===-1)ok=false;
    r.style.display=ok?'':'none';if(ok)n++;});
    if(cnt2)cnt2.textContent=n+' موقع';}
  if(q2)q2.addEventListener('input',function(){s2.q=this.value.trim().toLowerCase();apply2();});
  chips2.forEach(function(c){c.addEventListener('click',function(){chips2.forEach(function(x){x.classList.remove('on')});
    c.classList.add('on');s2.m=c.dataset.m;apply2();});});
  if(fadd)fadd.addEventListener('change',function(){s2.add=this.value;apply2();});
  if(fsort)fsort.addEventListener('change',function(){
    var mode=this.value,tb=document.querySelector('#tbl2 tbody');
    var arr=rows2.slice();
    arr.sort(function(a,b){
      if(mode==='rank'){var ra=num(a,'score'),rb=num(b,'score');return rb-ra;}
      if(mode==='visits'){return num(b,'visits')-num(a,'visits');}
      if(mode==='rd'){return num(b,'rd')-num(a,'rd');}
      return (b.dataset.added||'').localeCompare(a.dataset.added||'');});
    arr.forEach(function(r){tb.appendChild(r);});});
  apply2();
})();
</script>
</body>
</html>
""" % {
    "sitename": esc(site.get("name")), "siteurl": esc(site.get("url")), "sitetype": esc(site.get("type")),
    "updated": esc(updated), "total": total, "pub": pub, "fail": fail, "skip": skip, "domains": domains,
    "dof": dof, "rate": rate, "day_cards": day_cards, "type_opts": type_opts, "date_opts": date_opts,
    "rows": rows, "top_rows": top_rows, "n_top": len(tops), "last_add": esc(last_add),
    "n_paid": n_paid, "n_edit": n_edit, "n_avoid": n_avoid, "add_opts": add_opts,
}
    open(OUT, "w", encoding="utf-8").write(page)
    print("OK", OUT, "| entries:", total, "published:", pub, "failed:", fail, "skipped:", skip,
          "| topsites:", len(tops))

if __name__ == "__main__":
    main()
