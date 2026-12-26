import json, math, random
R = random.SystemRandom()
def m(x): return f"\u2066{x}\u2069"
def q(level, topic, text, ans, explain, wrong=None):
    opts = []
    if wrong is not None:
        s = {str(ans)} | {str(w) for w in wrong}
        d = 1
        while len(s) < 4: s.add(str(int(ans)+d)); d += 1
        opts = [str(ans)] + R.sample(sorted(s-{str(ans)}), 3); R.shuffle(opts)
    return dict(id=R.randrange(10**9, 10**12), level=level, topic=topic, text=text,
                options=json.dumps(opts), answer=str(ans), explain=explain)

def add():
    a,b=R.randint(-20,-2),R.randint(2,30)
    return q("easy","عددهای صحیح",f"حاصل {m(f'({a}) + {b}')} چیست؟",a+b,"به علامت عددها دقت کنید.",[a-b,b-a,-a-b])
def mul():
    a,b=R.randint(2,12),R.randint(2,12)
    return q("easy","عددهای صحیح",f"حاصل {m(f'(-{a}) × {b}')} را بنویسید.",-a*b,"منفی در مثبت، منفی می‌شود.")
def expr():
    a,b,x=R.randint(2,9),R.randint(1,15),R.randint(2,9)
    return q("medium","عبارت جبری",f"مقدار {m(f'{a}x + {b}')} به ازای {m(f'x = {x}')} چیست؟",a*x+b,f"به جای x عدد {x} بگذارید.",[a+x+b,a*(x+b),a*x-b])
def equation():
    a,x,b=R.randint(2,9),R.randint(-9,12),R.randint(1,20)
    return q("medium","معادله",f"در معادله {m(f'{a}x + {b} = {a*x+b}')} مقدار x را بنویسید.",x,f"ابتدا {b} را کم و سپس بر {a} تقسیم کنید.")
def gcd():
    g,a,b=R.randint(2,12),*R.sample([2,3,5,7,11],2)
    return q("medium","ب.م.م",f"ب.م.م دو عدد {g*a} و {g*b} چیست؟",g,"بزرگ‌ترین مقسوم‌علیه مشترک را پیدا کنید.",[g*a*b,a,b])
def rect():
    a,b=R.randint(3,20),R.randint(3,20)
    return q("easy","محیط و مساحت",f"مساحت مستطیلی با ضلع‌های {a} و {b} چند است؟",a*b,"طول ضرب در عرض.",[2*(a+b),a+b,a*b*2])
def prime():
    n=R.randint(11,97); yes=all(n%i for i in range(2,n))
    d=q("easy","عددهای اول",f"عدد {n} اول است.","درست" if yes else "نادرست","عدد اول فقط دو مقسوم‌علیه دارد.")
    d["options"]=json.dumps(["درست","نادرست"]); return d
def pyth():
    a,b,c=R.choice([(3,4,5),(5,12,13),(8,15,17),(7,24,25)]); k=R.randint(1,4)
    return q("hard","فیثاغورس",f"ضلع‌های قائمهٔ مثلث قائم‌الزاویه‌ای {a*k} و {b*k} هستند. طول وتر چیست؟",c*k,"مجموع مربع دو ضلع قائمه برابر مربع وتر است.",[(a+b)*k,(b-a)*k,c*k+2])
def two_step():
    x,a,b=R.randint(2,15),R.randint(5,9),R.randint(2,4); c=R.randint(1,20)
    return q("hard","معادله",f"معادله {m(f'{a}x - {c} = {b}x + {(a-b)*x-c}')} را حل کنید.",x,"جمله‌های x را به یک طرف ببرید.")
def power():
    b,x,y=R.choice([2,3]),R.randint(2,5),R.randint(1,4)
    return q("medium","توان",f"اگر {m(f'{b}^{x} × {b}^{y} = {b}^n')} باشد، n چند است؟",x+y,"توان‌ها جمع می‌شوند.",[x*y,x-y,x+y+2])
def absolute():
    a,b=R.randint(2,20),R.randint(21,40)
    return q("easy","قدر مطلق",f"حاصل {m(f'|{a} - {b}|')} چیست؟",b-a,"قدر مطلق منفی نیست.",[a-b,a+b,-a-b])
def slope():
    k,h,x=R.choice([-5,-3,-2,2,3,4,5]),R.randint(-9,9),R.randint(1,6)
    return q("hard","خط",f"خطی از نقطه‌های {m(f'(0, {h})')} و {m(f'({x}, {k*x+h})')} می‌گذرد. شیب آن چیست؟",k,"تغییر y تقسیم بر تغییر x.",[-k,k*x,k+1])

BY_GRADE={7:[add,mul,rect,expr,equation,gcd,two_step],8:[add,mul,prime,expr,equation,pyth,two_step],9:[absolute,prime,power,equation,slope,two_step]}
def make(grade):
    out,texts=[],set()
    for level,need in (("easy",25),("medium",25),("hard",25)):
        fs=[f for f in BY_GRADE[grade] if f()["level"]==level]
        for i in range(need*3):
            d=R.choice(fs)()
            if d["text"] not in texts: texts.add(d["text"]); out.append(d)
            if sum(x["level"]==level for x in out)>=need: break
    return out
