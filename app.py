import os, json, time, secrets, sqlite3, urllib.request
from flask import Flask, request, session, redirect, abort, g, render_template
from werkzeug.security import check_password_hash
from jinja2 import DictLoader
from pages import PAGES
import gen, ai

app = Flask(__name__, static_folder=None)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.getenv("HTTPS")=="1", MAX_CONTENT_LENGTH=512_000)
app.jinja_loader = DictLoader(PAGES)
DB = os.getenv("DB_PATH", "exam.db")
LEVELS = {"easy":"آسان","medium":"متوسط","hard":"سخت","mixed":"ترکیبی"}
SUBJECTS = "ریاضی,علوم تجربی,فارسی,نگارش,عربی,زبان انگلیسی,مطالعات اجتماعی,پیام‌های آسمان,قرآن,فرهنگ و هنر,کار و فناوری,تفکر و سبک زندگی".split(",")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close(_):
    if "db" in g: g.db.close()

def init():
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS subject(id INTEGER PRIMARY KEY, grade INT, name TEXT, UNIQUE(grade,name));
    CREATE TABLE IF NOT EXISTS question(id INTEGER PRIMARY KEY, subject INT, level TEXT, topic TEXT,
      text TEXT, options TEXT, answer TEXT, explain TEXT, approved INT DEFAULT 0, demo INT DEFAULT 0);
    CREATE TABLE IF NOT EXISTS scope(subject INTEGER PRIMARY KEY, text TEXT);
    CREATE TABLE IF NOT EXISTS attempt(code TEXT PRIMARY KEY, subject INT, questions TEXT,
      answers TEXT DEFAULT '{}', deadline REAL, started REAL, ended REAL);""")
    for gr in (7,8,9):
        for n in SUBJECTS: c.execute("INSERT OR IGNORE INTO subject(grade,name) VALUES(?,?)",(gr,n))
    if not c.execute("SELECT 1 FROM question").fetchone():
        demo = [(7,"easy","عددهای صحیح","حاصل ‎(-3)+5‎ چیست؟",["2","-2","8","-8"],"2","5 سه واحد بیشتر از 3- جبران می‌کند."),
         (7,"medium","جبر","اگر 2x+3=11 باشد، x چند است؟",[],"4","ابتدا 3 را کم و سپس بر 2 تقسیم کنید."),
         (8,"easy","عددهای اول","عدد 9 اول است.",["درست","نادرست"],"نادرست","9 بر 3 بخش‌پذیر است."),
         (9,"hard","توان","حاصل 2³×2⁻¹ چیست؟",["4","2","8","16"],"4","در ضرب توان‌های هم‌پایه، توان‌ها جمع می‌شوند.")]
        for gr,l,t,q,o,a,e in demo:
            sid = c.execute("SELECT id FROM subject WHERE grade=? AND name='ریاضی'",(gr,)).fetchone()[0]
            c.execute("INSERT INTO question(subject,level,topic,text,options,answer,explain,approved,demo) VALUES(?,?,?,?,?,?,?,1,1)",(sid,l,t,q,json.dumps(o),a,e))
    c.commit(); c.close()

hits = {}
def limit(key, n, sec=60):
    k=(key,request.remote_addr); now=time.time()
    hits[k]=[t for t in hits.get(k,[]) if now-t<sec]+[now]
    if len(hits[k])>n: abort(429)

@app.before_request
def csrf():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method=="POST" and request.form.get("csrf", request.headers.get("X-CSRF"))!=session["csrf"]: abort(400)
@app.after_request
def headers(r):
    r.headers.update({"X-Frame-Options":"DENY","X-Content-Type-Options":"nosniff","Cache-Control":"no-store"}); return r

def norm(s): return " ".join(str(s).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹يك","0123456789یک")).split()).lower()

@app.get("/")
def home():
    n = db().execute("SELECT COUNT(*) FROM attempt WHERE ended IS NOT NULL").fetchone()[0]
    return render_template("home", done=n)

@app.get("/grade/<int:gr>")
def grade(gr):
    rows = db().execute("""SELECT s.*, COUNT(q.id) n FROM subject s LEFT JOIN question q
      ON q.subject=s.id AND q.approved=1 WHERE grade=? GROUP BY s.id""",(gr,)).fetchall()
    return render_template("grade", gr=gr, rows=rows, levels=LEVELS)

@app.post("/start")
def start():
    limit("start",40)
    sid=int(request.form["subject"]); level=request.form["level"]
    if level not in LEVELS: abort(400)
    qs=[dict(r) for r in db().execute("SELECT * FROM question WHERE subject=? AND approved=1",(sid,))]
    sub=db().execute("SELECT * FROM subject WHERE id=?",(sid,)).fetchone() or abort(404)
    made=[]
    if os.getenv("GROQ_API_KEY"):
        row=db().execute("SELECT text FROM scope WHERE subject=?",(sid,)).fetchone()
        try: made=ai.make(sub["grade"],sub["name"],row and row["text"],level,session.get("topics",[])[-8:])
        except Exception: app.logger.exception("AI exam")
    if len(made)>=10: qs=made
    elif sub["name"]=="ریاضی": qs+=gen.make(sub["grade"])
    rng=secrets.SystemRandom(); rng.shuffle(qs)
    seen=set(session.get("seen",[])); qs.sort(key=lambda q:q["id"] in seen)
    if len(made)>=10: pick=made
    elif level=="mixed":
        pick=[q for l,k in (("easy",6),("medium",10),("hard",4)) for q in [x for x in qs if x["level"]==l][:k]]
    else: pick=[q for q in qs if q["level"]==level][:20]
    if not pick: return render_template("empty"), 404
    for q in pick:
        q["options"]=json.loads(q["options"])
        if len(q["options"])>2: rng.shuffle(q["options"])
    rng.shuffle(pick); session["topics"]=(session.get("topics",[])+[q["text"][:40] for q in pick[:4]])[-8:]; session["seen"]=(list(seen)+[q["id"] for q in pick])[-100:]
    code=secrets.token_urlsafe(12); now=time.time(); mins=int(os.getenv("EXAM_MINUTES","45"))
    db().execute("INSERT INTO attempt(code,subject,questions,deadline,started) VALUES(?,?,?,?,?)",
        (code,sid,json.dumps(pick),now+mins*60,now)); db().commit()
    session["active"]=code
    return redirect("/exam/"+code)

def get(code):
    a=db().execute("SELECT * FROM attempt WHERE code=?",(code,)).fetchone() or abort(404)
    if not a["ended"] and time.time()>a["deadline"]: finish(code,a["deadline"]); return get(code)
    return a
def finish(code,when):
    db().execute("UPDATE attempt SET ended=? WHERE code=? AND ended IS NULL",(when,code)); db().commit()

@app.get("/exam/<code>")
def exam(code):
    a=get(code)
    if a["ended"]: return redirect("/result/"+code)
    qs=[{k:q[k] for k in ("id","text","options","ai") if k in q} for q in json.loads(a["questions"])]
    return render_template("exam", code=code, qs=qs, saved=json.loads(a["answers"]), left=int(a["deadline"]-time.time()))

@app.post("/save/<code>")
def save(code):
    a=get(code)
    if a["ended"]: return {"closed":True}, 409
    data=request.get_json(silent=True)
    if not isinstance(data,dict): abort(400)
    ids={str(q["id"]) for q in json.loads(a["questions"])}
    clean={k:str(v)[:200] for k,v in data.items() if k in ids}
    db().execute("UPDATE attempt SET answers=? WHERE code=? AND ended IS NULL",(json.dumps(clean),code)); db().commit()
    return {"ok":True}

@app.post("/submit/<code>")
def submit(code):
    get(code); finish(code,time.time()); session.pop("active",None)
    return redirect("/result/"+code)

@app.get("/result/<code>")
def result(code):
    a=get(code)
    if not a["ended"]: return redirect("/exam/"+code)
    ans=json.loads(a["answers"]); qs=json.loads(a["questions"]); stats={}
    for q in qs:
        q["mine"]=ans.get(str(q["id"]),"").strip()
        q["ok"]=norm(q["mine"])==norm(q["answer"])
        s=stats.setdefault(LEVELS[q["level"]],[0,0]); s[0]+=q["ok"]; s[1]+=1
    ok=sum(q["ok"] for q in qs); blank=sum(not q["mine"] for q in qs)
    return render_template("result", code=code, qs=qs, ok=ok, blank=blank, wrong=len(qs)-ok-blank,
        score=round(20*ok/len(qs),2), pct=round(100*ok/len(qs)), stats=stats,
        weak=sorted({q["topic"] for q in qs if not q["ok"]}), strong=sorted({q["topic"] for q in qs if q["ok"]}-{q["topic"] for q in qs if not q["ok"]}),
        mins=round((a["ended"]-a["started"])/60,1))

@app.route("/chat", methods=["GET","POST"])
def chat():
    key=os.getenv("GROQ_API_KEY"); hist=session.get("chat",[]); err=None
    if request.method=="POST":
        if request.form.get("clear"): session.pop("chat",None); return redirect("/chat")
        limit("chat",6)
        msg=request.form.get("msg","").strip()[:600]
        system="تو معلم خصوصی فارسی‌زبان دانش‌آموزان پایه هفتم تا نهم هستی. مرحله‌به‌مرحله و کوتاه توضیح بده."
        code=session.get("active")
        if code and not get(code)["ended"]:
            system+=" دانش‌آموز وسط آزمون است؛ فقط راهنمایی بده و هرگز پاسخ نهایی این سؤال‌ها را نگو: "+" | ".join(q["text"] for q in json.loads(get(code)["questions"]))
        if key and msg:
            turns=hist[-4:]+[{"role":"user","content":msg}]
            messages=[{"role":"system","content":system}]+turns
            req=urllib.request.Request("https://api.groq.com/openai/v1/chat/completions",
              data=json.dumps({"model":os.getenv("GROQ_MODEL","llama-3.3-70b-versatile"),
                               "max_completion_tokens":500,"messages":messages}).encode(),
              headers={"Authorization":f"Bearer {key}","content-type":"application/json"})
            try:
                with urllib.request.urlopen(req,timeout=40) as r:
                    payload=json.load(r)
                    text=payload["choices"][0]["message"]["content"] or ""
                hist=turns+[{"role":"assistant","content":text[:700]}]; session["chat"]=hist[-4:]; hist=session["chat"]
            except Exception:
                app.logger.exception("AI"); err="ارتباط با سرویس هوش مصنوعی برقرار نشد. دوباره تلاش کنید."
    return render_template("chat", hist=hist, ready=bool(key), err=err)

@app.route("/admin", methods=["GET","POST"])
def admin():
    h=os.getenv("ADMIN_PASSWORD_HASH")
    if not session.get("admin"):
        if request.method=="POST":
            limit("login",5,300)
            if h and check_password_hash(h,request.form.get("password","")):
                session["admin"]=True; return redirect("/admin")
        return render_template("login", ready=bool(h))
    if request.method=="POST":
        f=request.form; act=f["act"]
        if act=="logout": session.pop("admin")
        elif act=="add":
            opts=[x.strip() for x in f["options"].splitlines() if x.strip()]
            if f["level"] not in LEVELS or f["level"]=="mixed" or (opts and f["answer"].strip() not in opts): abort(400)
            db().execute("INSERT INTO question(subject,level,topic,text,options,answer,explain) VALUES(?,?,?,?,?,?,?)",
              (int(f["subject"]),f["level"],f["topic"],f["text"],json.dumps(opts),f["answer"].strip(),f["explain"]))
        elif act=="bulk":
            for line in f["lines"].splitlines():
                c=[x.strip() for x in line.split("|")]
                if len(c)!=6 or c[0] not in ("آسان","متوسط","سخت"): continue
                opts=[x.strip() for x in c[3].split(";") if x.strip()]
                if not (c[2] and c[4]) or (opts and c[4] not in opts): continue
                lv={"آسان":"easy","متوسط":"medium","سخت":"hard"}[c[0]]
                db().execute("INSERT INTO question(subject,level,topic,text,options,answer,explain) VALUES(?,?,?,?,?,?,?)",
                  (int(f["subject"]),lv,c[1],c[2],json.dumps(opts),c[4],c[5]))
        elif act=="scope": db().execute("INSERT OR REPLACE INTO scope VALUES(?,?)",(int(f["subject"]),f["text"].strip()[:1000]))
        elif act=="approve_all": db().execute("UPDATE question SET approved=1")
        elif act=="approve": db().execute("UPDATE question SET approved=1 WHERE id=?",(f["id"],))
        elif act=="delete": db().execute("DELETE FROM question WHERE id=?",(f["id"],))
        db().commit(); return redirect("/admin")
    return render_template("admin",
      subs=db().execute("SELECT * FROM subject ORDER BY grade,id").fetchall(),
      qs=db().execute("SELECT q.*,s.name,s.grade FROM question q JOIN subject s ON s.id=q.subject ORDER BY approved,q.id DESC").fetchall(),
      report=db().execute("SELECT s.grade,s.name,COUNT(*) n FROM attempt a JOIN subject s ON s.id=a.subject WHERE ended IS NOT NULL GROUP BY s.id").fetchall())

init()
if __name__=="__main__": app.run(port=5000)

