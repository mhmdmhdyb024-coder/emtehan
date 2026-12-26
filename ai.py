import json, os, random, urllib.request

R = random.SystemRandom()

def ask(system, user):
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not configured")

    payload = {
        "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "max_completion_tokens": 8000,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ]
    }
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=90) as r:
        response = json.load(r)

    content = response["choices"][0]["message"]["content"] or ""
    # Extract the JSON array even if the model adds Markdown fences or short text.
    start, end = content.find("["), content.rfind("]")
    if start < 0 or end < start:
        raise ValueError("The AI response did not contain a JSON array")
    return json.loads(content[start:end + 1])


def make(grade, subject, scope, level, avoid):
    scope = scope or "فقط نیمه اول کتاب رسمی (محدوده معمول نوبت اول)؛ اگر درباره مبحثی مطمئن نیستی از آن سؤال نده"
    want = {"easy":"همه آسان","medium":"همه متوسط","hard":"همه سخت","mixed":"۳۰٪ آسان، ۵۰٪ متوسط، ۲۰٪ سخت"}[level]
    raw = ask(
        "طراح سؤال امتحان مدارس ایران هستی. فقط آرایه JSON برگردان؛ هیچ متن دیگری اضافه نکن.",
        f"۲۴ سؤال متنوع برای پایه {grade}، درس {subject}. محدوده: {scope}. سطح: {want}. "
        "فقط چهارگزینه‌ای یا درست/نادرست، با یک پاسخ قطعی. متن شعر یا آیه را اگر دقیق نمی‌دانی نیاور. "
        'قالب هر مورد: {"level":"easy|medium|hard","topic":"","text":"","options":[],"answer":"عین یکی از گزینه‌ها","explain":""}. '
        f"شماره تنوع {R.randrange(10**6)}. این‌ها را تکرار نکن: {avoid}"
    )
    good = []
    for d in raw:
        try:
            o = [str(x) for x in d["options"]]
            if d["level"] in ("easy", "medium", "hard") and len(set(o)) == len(o) and len(o) in (2, 4) and str(d["answer"]) in o:
                good.append(dict(
                    id=R.randrange(10**12, 10**13),
                    level=d["level"],
                    topic=str(d["topic"]),
                    text=str(d["text"]),
                    options=json.dumps(o, ensure_ascii=False),
                    answer=str(d["answer"]),
                    explain=str(d["explain"]),
                    ai=True
                ))
        except (KeyError, TypeError):
            pass

    # Second pass: independently check the generated answers and drop disagreements.
    solved = ask(
        "هر سؤال را مستقل حل کن. فقط آرایه JSON از متن گزینه درست، به همان ترتیب، برگردان. اگر سؤال مبهم یا غلط است null بگذار.",
        json.dumps(
            [{"text": d["text"], "options": json.loads(d["options"])} for d in good],
            ensure_ascii=False
        )
    )
    if len(solved) != len(good):
        raise ValueError("AI verification returned a different number of answers")
    return [d for d, s in zip(good, solved) if s == d["answer"]][:20]

