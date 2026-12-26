BASE = """<!doctype html><html lang=fa dir=rtl><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>آزمون هوشمند مهر ولایت</title><link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;800&display=swap" rel=stylesheet>
<style>:root{--g:#06684c;--l:#e5f3ec;--y:#c49a2c}*{box-sizing:border-box}body{margin:0;font:16px/1.9 Vazirmatn,Tahoma;background:#f7faf9;color:#173029}
nav{background:var(--g);padding:12px 16px;border-bottom:4px solid var(--y)}nav a{color:#fff;margin-left:18px;text-decoration:none}
main{max-width:760px;margin:auto;padding:20px 16px}h1{font-size:2rem;line-height:1.5}
.card{background:#fff;border:1px solid #cfe3da;border-radius:14px;padding:14px;margin:12px 0}
button,.btn{font:inherit;background:var(--g);color:#fff;border:0;border-radius:10px;padding:9px 20px;text-decoration:none;display:inline-block;cursor:pointer}
input,select,textarea{font:inherit;padding:8px;border:1px solid #9bbdb0;border-radius:8px;max-width:100%}textarea{width:100%}
label.o{display:block;padding:8px;border-radius:8px}label.o:hover{background:var(--l)}meter{width:100%}
#bar{position:sticky;top:0;background:var(--l);padding:8px 14px;border-radius:10px}@media print{nav,.np{display:none}}</style>
<nav><a href=/>مهر ولایت</a><a href=/chat>دستیار هوشمند</a><a href=/admin>مدیریت</a></nav><main>{% block b %}{% endblock %}</main>"""
def page(body): return "{% extends 'base' %}{% block b %}" + body + "{% endblock %}"
C = "<input type=hidden name=csrf value='{{session.csrf}}'>"
PAGES = {"base": BASE,
"home": page("""<h1>سامانه هوشمند آزمون آنلاین مهر ولایت</h1><p>بدون ثبت‌نام، پایه‌ات را انتخاب کن و آزمون بده.</p>
{% for n,t in [(7,'هفتم'),(8,'هشتم'),(9,'نهم')] %}<a class=btn href=/grade/{{n}}>پایه {{t}}</a> {% endfor %}
<div class=card>آزمون‌های برگزارشده: {{done}}<br>پس از هر آزمون، نمره و مباحث نیازمند مرور را می‌بینی.</div>
<p>طراح و سازنده: محمد مهدی عباسی</p>"""),
"grade": page("""<h1>پایه {{gr}}: انتخاب درس</h1><form method=post action=/start class=card>""" + C + """
<select name=subject>{% for r in rows %}<option value={{r.id}}>{{r.name}}</option>{% endfor %}</select>
<select name=level>{% for k,v in levels.items() %}<option value={{k}} {{'selected' if k=='mixed'}}>{{v}}</option>{% endfor %}</select>
<button>شروع آزمون</button><p id=w hidden>در حال ساختن سؤال‌ها؛ ممکن است یکی دو دقیقه طول بکشد…</p></form><script>document.forms[0].onsubmit=e=>{w.hidden=false;e.target.querySelector('button').disabled=true}</script><p>آزمون تمرینی است و امتحان رسمی مدرسه نیست.</p>"""),
"empty": page("<p>ساخت آزمون ممکن نشد. کلید هوش مصنوعی و اینترنت سرور را بررسی کنید یا دوباره تلاش کنید.</p><a class=btn href=/>بازگشت</a>"),
"exam": page("""<div id=bar>زمان: <b id=t></b> | پاسخ‌داده: <span id=n></span> از {{qs|length}} <span id=s></span></div>
{% if qs[0].ai %}<p>این سؤال‌ها را هوش مصنوعی ساخته و دبیر تأییدشان نکرده؛ ممکن است خطا داشته باشند.</p>{% endif %}<form id=f method=post action=/submit/{{code}}>""" + C + """{% for q in qs %}<div class=card><b>{{loop.index}}. {{q.text}}</b>
{% for o in q.options %}<label class=o><input type=radio name=q{{q.id}} data-q="{{q.id}}" value="{{o}}"> <bdi>{{o}}</bdi></label>{% else %}<input data-q="{{q.id}}" maxlength=200 placeholder="پاسخ شما">{% endfor %}
<label><input type=checkbox> بررسی مجدد</label></div>{% endfor %}<button>ثبت نهایی</button></form>
<script>const K='{{code}}',end=Date.now()+{{left}}*1000;let A={{saved|tojson}},auto=false;
try{Object.assign(A,JSON.parse(localStorage[K]||'{}'))}catch(e){}
const E=[...document.querySelectorAll('[data-q]')];E.forEach(e=>{const v=A[e.dataset.q];if(e.type=='radio')e.checked=e.value===v;else e.value=v||''});
const count=()=>n.textContent=Object.values(A).filter(x=>x.trim()).length;
function sync(){return fetch('/save/'+K,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF':'{{session.csrf}}'},body:JSON.stringify(A)})
.then(r=>s.textContent=r.ok?'| ذخیره شد':'| ذخیره نشد').catch(()=>s.textContent='| آفلاین؛ پاسخ‌ها روی دستگاه ماند')}
f.addEventListener('input',e=>{const x=e.target;if(!x.dataset.q)return;A[x.dataset.q]=x.value;try{localStorage[K]=JSON.stringify(A)}catch(_){}count();sync()});
f.onsubmit=async e=>{e.preventDefault();if(!auto&&!confirm(n.textContent+' پاسخ از {{qs|length}} سؤال. ارسال شود؟'))return;await sync();f.submit()};
function tick(){const l=Math.max(0,Math.round((end-Date.now())/1000));t.textContent=Math.floor(l/60)+':'+String(l%60).padStart(2,'0');if(l<300)t.style.color='#b00';if(!l&&!auto){auto=true;f.requestSubmit()}}
count();tick();setInterval(tick,1000);setInterval(sync,15000);addEventListener('online',sync)</script>"""),
"result": page("""<h1>نمره {{score}} از ۲۰</h1><div class=card>درست: {{ok}} | غلط: {{wrong}} | بی‌پاسخ: {{blank}} | درصد: {{pct}} | زمان: {{mins}} دقیقه<br>کد پیگیری: <bdi>{{code}}</bdi>
{% for k,v in stats.items() %}<div>{{k}}: {{v[0]}} از {{v[1]}}<meter value={{v[0]}} max={{v[1]}}></meter></div>{% endfor %}
<p>نقاط قوت: {{strong|join('، ') or '-'}}<br>نیازمند مرور: {{weak|join('، ') or '-'}}</p>
{% if weak %}<p>پیشنهاد: همین مباحث را مرور کن و یک آزمون دیگر بده.</p>{% endif %}</div>
{% for q in qs %}<div class=card><b>{{q.text}}</b><br>{{'✓ درست' if q.ok else '✗ نادرست'}}<br>پاسخ تو: <bdi>{{q.mine or 'بی‌پاسخ'}}</bdi><br>پاسخ صحیح: <bdi>{{q.answer}}</bdi><br>{{q.explain}}</div>{% endfor %}
<button class=np onclick=print()>چاپ یا ذخیره PDF</button>"""),
"chat": page("""<h1>MEHR AI</h1>{% if not ready %}<div class=card>نیازمند تنظیمات: کلید ANTHROPIC_API_KEY تعریف نشده است.</div>{% endif %}
{% for m in hist %}<div class=card style="white-space:pre-wrap">{{'شما' if m.role=='user' else 'دستیار'}}: {{m.content}}</div>{% endfor %}<p>{{err or ''}}</p>
<form method=post onsubmit="w.hidden=false">""" + C + """<textarea name=msg maxlength=600 rows=3></textarea><button {{'disabled' if not ready}}>بپرس</button> <button name=clear value=1>پاک‌کردن گفت‌وگو</button><p id=w hidden>در حال پاسخ‌گویی…</p></form>"""),
"login": page("""<h1>ورود مدیر</h1>{% if not ready %}<p>نیازمند تنظیمات: ADMIN_PASSWORD_HASH</p>{% endif %}<form method=post>""" + C + """<input type=password name=password> <button>ورود</button></form>"""),
"admin": page("""<h1>بانک سؤال</h1><form method=post class=card>""" + C + """<input type=hidden name=act value=add>
<select name=subject>{% for s in subs %}<option value={{s.id}}>{{s.grade}} - {{s.name}}</option>{% endfor %}</select>
<select name=level><option value=easy>آسان<option value=medium>متوسط<option value=hard>سخت</select> <input name=topic placeholder=مبحث required>
<textarea name=text placeholder="متن سؤال" required></textarea><textarea name=options placeholder="گزینه‌ها، هر خط یکی (برای جای خالی خالی بگذارید)"></textarea>
<input name=answer placeholder="پاسخ صحیح" required><textarea name=explain placeholder=توضیح></textarea><button>افزودن سؤال</button></form>
<form method=post class=card>""" + C + """<b>ورود گروهی</b><br>هر خط: سطح | مبحث | سؤال | گزینه۱;گزینه۲ | پاسخ | توضیح<br>
<select name=subject>{% for s in subs %}<option value={{s.id}}>{{s.grade}} - {{s.name}}</option>{% endfor %}</select><textarea name=lines rows=8></textarea><button name=act value=bulk>افزودن</button></form>
<form method=post>""" + C + """<button name=act value=approve_all>تأیید همه (پس از بازبینی)</button></form>
<form method=post class=card>""" + C + """<b>محدوده نوبت اول هر درس</b><br><select name=subject>{% for s in subs %}<option value={{s.id}}>{{s.grade}} - {{s.name}}</option>{% endfor %}</select>
<textarea name=text placeholder="مثلاً: فصل ۱ تا آخر فصل ۴" required></textarea><button name=act value=scope>ذخیره محدوده</button></form>
<div class=card>{% for r in report %}پایه {{r.grade}} {{r.name}}: {{r.n}} آزمون<br>{% else %}هنوز آزمونی ثبت نشده.{% endfor %}</div>
{% for q in qs %}<form method=post class=card>""" + C + """<input type=hidden name=id value={{q.id}}>{{q.grade}} - {{q.name}}{% if q.demo %} (Demo){% endif %}: {{q.text}} | پاسخ: {{q.answer}}<br>
{% if not q.approved %}<button name=act value=approve>تأیید</button>{% endif %} <button name=act value=delete>حذف</button></form>{% endfor %}
<form method=post>""" + C + """<button name=act value=logout>خروج</button></form>""")}
