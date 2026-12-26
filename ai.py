import json, os, random, urllib.request
R = random.SystemRandom()
def ask(system, user):
    req = urllib.request.Request("https://api.anthropic.com/v1/messages",
        data=json.dumps({"model":os.getenv("AI_MODEL","claude-haiku-5-5"),"max_tokens":8000,"system":system,
                         "messages":[{"role":"user","content":user}]}).encode(),
        headers={"x-api-key":os.environ["ANTHROPIC_API_KEY"],"anthropic-version":"2023-06-01","content-type":"application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        t = "".join(b.get("text","") for b in json.load(r)["content"])
    return json.loads(t[t.index("["):t.rindex("]")+1])

def make(grade, subject, scope, level, avoid):
    scope = scope or "فقط نیمه اول کتاب رسمی (محدوده معمول نوبت اول)؛ اگر درباره مبحثی مطمئن نیستی از آن سؤال نده"
    want = {"easy":"همه آسان","medium":"همه متوسط","hard":"همه سخت","mixed":"۳۰٪ آسان، ۵۰٪ متوسط، ۲۰٪ سخت"}[level]
    raw = ask("طراح سؤال امتحان مدارس ایران هستی. فقط آرایه JSON برگردان.",
        f"۲۴ سؤال متنوع برای پایه {grade}، درس {subject}. محدوده: {scope}. سطح: {want}. "
        "فقط چهارگزینه‌ای یا درست/نادرست، با یک پاسخ قطعی. متن شعر یا آیه را اگر دقیق نمی‌دانی نیاور. "
        'قالب هر مورد: {"level":"easy|medium|hard","topic":"","text":"","options":[],"answer":"عین یکی از گزینه‌ها","explain":""}. '
        f"شماره تنوع {R.randrange(10**6)}. این‌ها را تکرار نکن: {avoid}")
    good = []
    for d in raw:
        try:
            o = [str(x) for x in d["options"]]
            if d["level"] in ("easy","medium","hard") and len(set(o))==len(o) and len(o) in (2,4) and str(d["answer"]) in o:
                good.append(dict(id=R.randrange(10**12,10**13), level=d["level"], topic=str(d["topic"]), text=str(d["text"]),
                                 options=json.dumps(o), answer=str(d["answer"]), explain=str(d["explain"]), ai=True))
        except (KeyError, TypeError): pass
    # second pass: solve without the key, drop disagreements
    solved = ask("هر سؤال را مستقل حل کن. فقط آرایه JSON از متن گزینه درست، به همان ترتیب، برگردان. اگر سؤال مبهم یا غلط است null بگذار.",
        json.dumps([{"text":d["text"],"options":json.loads(d["options"])} for d in good], ensure_ascii=False))
    if len(solved) != len(good): raise ValueError("check failed")
    return [d for d,s in zip(good,solved) if s == d["answer"]][:20]
