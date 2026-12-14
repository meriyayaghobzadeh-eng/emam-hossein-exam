import os
import sqlite3
from functools import wraps
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, abort

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-publishing")
DB_PATH = os.environ.get("DB_PATH", "exam_school.db")
TEACHER_CODE = os.environ.get("TEACHER_CODE", "1365")  # کد ورود معلم را با متغیر محیطی تغییر دهید
SCHOOL_NAME = "مدرسه پسرانه امام حسین (ع) واحد ۱ – دوره اول"

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            grade INTEGER NOT NULL, qnum INTEGER NOT NULL,
            question TEXT NOT NULL, a TEXT NOT NULL, b TEXT NOT NULL,
            c TEXT NOT NULL, d TEXT NOT NULL, correct TEXT NOT NULL,
            UNIQUE(grade, qnum))""")
        con.execute("""CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL, grade INTEGER NOT NULL,
            score INTEGER NOT NULL, total INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')))""")
        # نمونه سؤال‌های خالی برای هر پایه؛ معلم می‌تواند آن‌ها را تکمیل کند.
        for grade in (1, 2, 3):
            count = con.execute("SELECT COUNT(*) FROM questions WHERE grade=?", (grade,)).fetchone()[0]
            if count == 0:
                for n in range(1, 11):
                    con.execute("""INSERT INTO questions
                        (grade,qnum,question,a,b,c,d,correct)
                        VALUES (?,?,?,?,?,?,?,?)""",
                        (grade,n,f"متن سؤال شماره {n} را اینجا بنویسید",
                         "گزینه اول","گزینه دوم","گزینه سوم","گزینه چهارم","a"))

init_db()

STYLE = """
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap');
:root{--navy:#20345c;--blue:#5478e8;--purple:#8a69d6;--muted:#718096}
*{box-sizing:border-box} body{margin:0;direction:rtl;font-family:'Vazirmatn',Tahoma,sans-serif;color:#253452;
background:radial-gradient(circle at 10% 10%,#e5edff 0,transparent 28%),radial-gradient(circle at 90% 20%,#f5eaff 0,transparent 26%),linear-gradient(135deg,#f7f9ff,#edf2fb);min-height:100vh}
header{padding:24px 5%;display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap}
.brand{font-weight:800;color:var(--navy);font-size:18px}.brand small{display:block;font-weight:500;color:#718096;font-size:12px;margin-top:4px}
.container{max-width:900px;margin:24px auto;padding:0 18px 60px}
.hero,.panel,.question{background:#fff;border:1px solid #edf0f7;border-radius:25px;box-shadow:0 15px 45px #34456b12;padding:28px;margin-bottom:20px}
.hero{text-align:center;padding:42px 25px;background:linear-gradient(135deg,#fff,#f7f8ff)}
.hero .emoji{font-size:42px}.hero h1{font-size:28px;color:var(--navy);margin:12px 0}.hero p{color:var(--muted);line-height:1.9}
h2{font-size:21px;color:var(--navy);margin:0 0 20px} h3{font-size:17px;color:var(--navy)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:15px}
.tile{border:1px solid #e9edf7;border-radius:20px;padding:22px;background:#fbfcff}
label{display:block;font-weight:600;margin:13px 0 7px;font-size:14px}
input,select,textarea{width:100%;padding:13px 14px;border:1px solid #dfe5f0;border-radius:13px;font:inherit;background:#fff;color:#253452;outline:none}
textarea{min-height:75px;resize:vertical}input:focus,textarea:focus,select:focus{border-color:#7893ef;box-shadow:0 0 0 3px #7893ef20}
button,.btn{border:0;border-radius:13px;padding:12px 20px;font:inherit;font-weight:700;cursor:pointer;background:linear-gradient(135deg,#587bec,#806bd7);color:#fff;text-decoration:none;display:inline-block}
button:hover,.btn:hover{filter:brightness(1.04);transform:translateY(-1px)}.secondary{background:#edf1ff;color:#4c65b6}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.muted{color:var(--muted);font-size:13px}.notice{padding:13px 16px;border-radius:13px;background:#fff4df;color:#805b16;margin:12px 0}
.flash{background:#fff0f0;color:#a33;padding:12px;border-radius:12px;margin-bottom:12px}
.progress{height:9px;background:#edf0f7;border-radius:20px;overflow:hidden;margin:14px 0 22px}.progress span{display:block;height:100%;background:linear-gradient(90deg,#5b80ec,#9b72dc)}
.option{display:block;padding:14px 16px;margin:10px 0;border:1px solid #e4e9f3;border-radius:14px;background:#fafbff;cursor:pointer}
.option input{width:auto;margin-left:8px;accent-color:#647fe8}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:right;padding:12px;border-bottom:1px solid #edf0f6}th{color:#62718e;background:#f8f9fd}
.score{font-size:42px;font-weight:800;color:#5878e8}.center{text-align:center}
footer{text-align:center;color:#8792a7;font-size:12px;padding:18px}
@media(max-width:600px){.hero h1{font-size:23px}.panel,.hero{padding:21px}.container{margin-top:8px}header{padding:18px}}
"""

LAYOUT = """
<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} | آزمون آنلاین</title><style>""" + STYLE + """</style></head><body>
<header><div class="brand">📚 آزمون آنلاین مدرسه<small>""" + SCHOOL_NAME + """</small></div><div class="row"><a class="btn secondary" href="{{ url_for('home') }}">صفحه اصلی</a>{% if session.get('teacher') %}<a class="btn secondary" href="{{ url_for('teacher') }}">پنل معلم</a>{% endif %}</div></header>
<div class="container">{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="flash">{{m}}</div>{% endfor %}{% endwith %}{{ body|safe }}</div><footer>سامانه آزمون آنلاین · """ + SCHOOL_NAME + """</footer></body></html>
"""

def page(title, body, **context):
    return render_template_string(LAYOUT, title=title, body=render_template_string(body, **context))

def teacher_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("teacher"):
            return redirect(url_for("teacher_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    body = """
    <section class="hero"><div class="emoji">🏆 ✏️</div><h1>آزمون آنلاین دانش‌آموزان</h1>
    <p>با آرامش و دقت به پرسش‌ها پاسخ بده و در پایان نتیجه‌ات را ببین.</p><strong>""" + SCHOOL_NAME + """</strong></section>
    <div class="grid">
      <section class="tile"><h2>👦 ورود دانش‌آموز</h2><p class="muted">با نام و نام خانوادگی وارد آزمون شو؛ نیازی به شماره تلفن نیست.</p>
      <a class="btn" href="{{url_for('student_login')}}">ورود به آزمون</a></section>
      <section class="tile"><h2>👩‍🏫 پنل معلم</h2><p class="muted">مدیریت سؤال‌ها و مشاهده نمرات دانش‌آموزان.</p>
      <a class="btn secondary" href="{{url_for('teacher_login')}}">ورود معلم</a></section>
    </div>"""
    return page("خانه", body)

@app.route("/student", methods=["GET","POST"])
def student_login():
    if request.method == "POST":
        name = " ".join(request.form.get("name","").split())
        grade = request.form.get("grade","")
        if len(name) < 3 or grade not in ("1","2","3"):
            flash("نام و نام خانوادگی و پایه را درست وارد کنید.")
        else:
            session.clear()
            session["student_name"] = name
            session["grade"] = int(grade)
            return redirect(url_for("exam"))
    body = """
    <section class="panel"><h2>🌟 ورود به آزمون</h2><form method="post">
    <label>نام و نام خانوادگی</label><input name="name" required minlength="3" placeholder="مثلاً علی رضایی">
    <label>پایه تحصیلی</label><select name="grade" required><option value="">انتخاب پایه</option><option value="1">پایه اول</option><option value="2">پایه دوم</option><option value="3">پایه سوم</option></select>
    <p class="muted">برای شرکت در آزمون، شماره تلفن لازم نیست.</p><button>شروع آزمون</button></form></section>"""
    return page("ورود دانش‌آموز", body)

@app.route("/exam", methods=["GET","POST"])
def exam():
    if not session.get("student_name") or not session.get("grade"):
        return redirect(url_for("student_login"))
    grade = session["grade"]
    with db() as con:
        questions = con.execute("SELECT * FROM questions WHERE grade=? ORDER BY qnum", (grade,)).fetchall()
    if len(questions) != 10:
        abort(500)
    if request.method == "POST":
        score = 0
        for q in questions:
            if request.form.get(str(q["id"])) == q["correct"]:
                score += 1
        with db() as con:
            con.execute("INSERT INTO results(student_name,grade,score,total) VALUES(?,?,?,10)",
                        (session["student_name"], grade, score))
        session["last_score"] = score
        session["last_name"] = session["student_name"]
        session.pop("student_name", None)
        session.pop("grade", None)
        return redirect(url_for("result"))
    body = """
    <section class="panel"><h2>آزمون پایه {{grade}}</h2><div class="muted">دانش‌آموز: {{name}} · ۱۰ سؤال چهارگزینه‌ای</div>
    <div class="progress"><span style="width:100%"></span></div>
    <form method="post" onsubmit="return confirm('آیا از پایان آزمون و ثبت پاسخ‌ها مطمئن هستید؟')">
    {% for q in questions %}<article class="question"><h3>سؤال {{loop.index}}. {{q.question}}</h3>
      {% for key,label in [('a',q.a),('b',q.b),('c',q.c),('d',q.d)] %}
      <label class="option"><input type="radio" name="{{q.id}}" value="{{key}}" required> {{['الف','ب','ج','د'][loop.index0]}}) {{label}}</label>
      {% endfor %}</article>{% endfor %}
    <button type="submit">پایان آزمون و مشاهده نمره</button></form></section>"""
    return page("آزمون", body, grade=grade, name=session["student_name"], questions=questions)

@app.route("/result")
def result():
    if "last_score" not in session:
        return redirect(url_for("home"))
    score = session.pop("last_score")
    name = session.pop("last_name", "")
    body = """
    <section class="panel center"><div style="font-size:42px">🎉 🌟</div><h2>آفرین {{name}}!</h2>
    <p>آزمون شما با موفقیت ثبت شد.</p><div class="score">{{score}} از ۱۰</div>
    <p class="muted">نمره شما ثبت شد. با تلاش و تمرین، هر روز بهتر می‌شوی!</p><a class="btn" href="{{url_for('home')}}">بازگشت به صفحه اصلی</a></section>"""
    return page("نتیجه آزمون", body, name=name, score=score)

@app.route("/teacher-login", methods=["GET","POST"])
def teacher_login():
    if request.method == "POST":
        name = " ".join(request.form.get("name","").split())
        code = request.form.get("code","")
        if len(name) >= 3 and code == TEACHER_CODE:
            session.clear()
            session["teacher"] = name
            return redirect(url_for("teacher"))
        flash("نام یا کد ورود معلم صحیح نیست.")
    body = """
    <section class="panel"><h2>🔐 ورود به پنل معلم</h2><form method="post">
    <label>نام و نام خانوادگی معلم</label><input name="name" required minlength="3" placeholder="نام و نام خانوادگی">
    <label>کد اختصاصی معلم</label><input name="code" type="password" required placeholder="کد ورود">
    <button>ورود به پنل</button></form></section>"""
    return page("ورود معلم", body)

@app.route("/teacher")
@teacher_required
def teacher():
    with db() as con:
        results = con.execute("SELECT * FROM results ORDER BY id DESC").fetchall()
        counts = {g: con.execute("SELECT COUNT(*) FROM results WHERE grade=?", (g,)).fetchone()[0] for g in (1,2,3)}
    body = """
    <section class="panel"><h2>سلام {{teacher}} عزیز 👋</h2><p class="muted">مدیریت آزمون‌ها و مشاهده کارنامه‌ها</p>
    <div class="grid">{% for g in [1,2,3] %}<div class="tile"><h3>پایه {{g}}</h3><p class="muted">{{counts[g]}} آزمون ثبت‌شده</p><a class="btn" href="{{url_for('edit_questions',grade=g)}}">مدیریت ۱۰ سؤال</a></div>{% endfor %}</div></section>
    <section class="panel"><h2>📊 نتایج دانش‌آموزان</h2>
    {% if results %}<div style="overflow-x:auto"><table><tr><th>نام و نام خانوادگی</th><th>پایه</th><th>نمره</th><th>تاریخ ثبت</th></tr>
    {% for r in results %}<tr><td>{{r.student_name}}</td><td>{{r.grade}}</td><td>{{r.score}} از {{r.total}}</td><td>{{r.created_at}}</td></tr>{% endfor %}</table></div>
    {% else %}<p class="muted">هنوز دانش‌آموزی آزمون را به پایان نرسانده است.</p>{% endif %}</section>
    <div class="row"><a class="btn secondary" href="{{url_for('logout')}}">خروج از پنل معلم</a></div>"""
    return page("پنل معلم", body, teacher=session["teacher"], results=results, counts=counts)

@app.route("/teacher/questions/<int:grade>", methods=["GET","POST"])
@teacher_required
def edit_questions(grade):
    if grade not in (1,2,3): abort(404)
    if request.method == "POST":
        with db() as con:
            for n in range(1,11):
                qid = request.form.get(f"qid{n}")
                vals = [request.form.get(f"q{n}","").strip(),
                        request.form.get(f"a{n}","").strip(),
                        request.form.get(f"b{n}","").strip(),
                        request.form.get(f"c{n}","").strip(),
                        request.form.get(f"d{n}","").strip(),
                        request.form.get(f"correct{n}","a")]
                if not all(vals[:5]) or vals[5] not in ("a","b","c","d"):
                    flash(f"لطفاً متن سؤال و هر چهار گزینه سؤال {n} را کامل کنید.")
                    return redirect(url_for("edit_questions", grade=grade))
                con.execute("""UPDATE questions SET question=?,a=?,b=?,c=?,d=?,correct=? WHERE id=? AND grade=?""",
                            (*vals, qid, grade))
        flash("سؤال‌های این پایه با موفقیت ذخیره شدند.")
        return redirect(url_for("edit_questions", grade=grade))
    with db() as con:
        questions = con.execute("SELECT * FROM questions WHERE grade=? ORDER BY qnum", (grade,)).fetchall()
    body = """
    <section class="panel"><h2>✏️ تنظیم سؤال‌های پایه {{grade}}</h2>
    <p class="muted">برای هر سؤال متن و چهار گزینه را بنویسید و پاسخ صحیح را انتخاب کنید. هر پایه دقیقاً ۱۰ سؤال دارد.</p>
    <form method="post">{% for q in questions %}<article class="question"><h3>سؤال {{loop.index}}</h3><input type="hidden" name="qid{{loop.index}}" value="{{q.id}}">
    <label>متن سؤال</label><textarea name="q{{loop.index}}" required>{{q.question}}</textarea>
    {% for key in ['a','b','c','d'] %}<label>گزینه {{['الف','ب','ج','د'][loop.index0]}}</label><input name="{{key}}{{loop.parent.index}}" value="{{q[key]}}" required>{% endfor %}
    <label>پاسخ صحیح</label><select name="correct{{loop.index}}"><option value="a" {% if q.correct=='a' %}selected{% endif %}>الف</option><option value="b" {% if q.correct=='b' %}selected{% endif %}>ب</option><option value="c" {% if q.correct=='c' %}selected{% endif %}>ج</option><option value="d" {% if q.correct=='d' %}selected{% endif %}>د</option></select>
    </article>{% endfor %}<button>ذخیره سؤال‌های پایه {{grade}}</button> <a class="btn secondary" href="{{url_for('teacher')}}">بازگشت</a></form></section>"""
    # Jinja loop.parent is not available in modern Jinja; use explicit indexed field names in template below.
    body = body.replace("{% for key in ['a','b','c','d'] %}<label>گزینه {{['الف','ب','ج','د'][loop.index0]}}</label><input name=\"{{key}}{{loop.parent.index}}\" value=\"{{q[key]}}\" required>{% endfor %}",
    """<label>گزینه الف</label><input name="a{{loop.index}}" value="{{q.a}}" required>
    <label>گزینه ب</label><input name="b{{loop.index}}" value="{{q.b}}" required>
    <label>گزینه ج</label><input name="c{{loop.index}}" value="{{q.c}}" required>
    <label>گزینه د</label><input name="d{{loop.index}}" value="{{q.d}}" required>""")
    return page("مدیریت سؤال‌ها", body, grade=grade, questions=questions)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
