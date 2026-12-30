"""Local Team 2 finance tracker. All database amounts are integer paise."""
import sqlite3, secrets, hashlib, time, os
from datetime import date
from pathlib import Path
from flask import Flask, request, jsonify, abort, g
from types import SimpleNamespace
import re

ROOT = Path(__file__).resolve().parent
DB = os.getenv("TEAM2_DB", str(ROOT / "ledger.db"))
app = Flask(__name__)
categories = ["Food","Housing","Travel","Shopping","Bills","Health","Education","Other"]

def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    return db

with connect() as db:
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE, salt BLOB, hash BLOB);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, uid INTEGER, expires INTEGER);
    CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, uid INTEGER, day TEXT,
      kind TEXT, category TEXT, amount INTEGER, note TEXT);
    CREATE INDEX IF NOT EXISTS by_user ON entries(uid,day);
    CREATE TABLE IF NOT EXISTS budgets(uid INTEGER, month TEXT, category TEXT, amount INTEGER,
      PRIMARY KEY(uid,month,category));
    """)
    if not db.execute("SELECT 1 FROM users WHERE name='demo'").fetchone():
        salt = secrets.token_bytes(16)
        uid = db.execute("INSERT INTO users VALUES(NULL,?,?,?)",
                         ("demo",salt,digest("Team2Demo!",salt))).lastrowid
        month = date.today().isoformat()[:7]
        for cat,amount,note in [("Salary",48000,"Monthly salary"),("Housing",14000,"Rent"),
                ("Travel",1800,"Metro pass"),("Food",3250,"Groceries"),("Bills",1250,"Internet"),
                ("Food",1090,"Lunch"),("Shopping",2100,"Shoes")]:
            db.execute("INSERT INTO entries VALUES(NULL,?,?,?,?,?,?)",
                       (uid,month+"-01","Income" if cat=="Salary" else "Expense",cat,amount*100,note))
        for cat,value in [("Overall",32000),("Food",5000),("Travel",3000),("Shopping",2000)]:
            db.execute("INSERT INTO budgets VALUES(?,?,?,?)",(uid,month,cat,value*100))
db.close()

@app.before_request
def start():
    if request.path.startswith("/api/"):
        if request.method != "GET" and request.headers.get("x-pocket") != "1":
            abort(403,"Missing header")
        g.db = connect()
        if request.path in ("/api/budget","/api/entries") and request.method=="POST":
            a=request.json.get("amount")
            if type(a)!=int or not 0<=a<=99999999999:
                abort(422,"Invalid amount")

@app.after_request
def finish(response):
    if "db" in g:
        if response.status_code<400:
            g.db.commit()
        response.headers["Cache-Control"]="no-store"
    return response

@app.teardown_request
def close(error):
    if "db" in g:
        g.db.close()

def user():
    db=g.db
    row = db.execute("""SELECT users.* FROM users JOIN sessions ON users.id=sessions.uid
        WHERE token=? AND expires>?""",(request.cookies.get("session"),time.time())).fetchone()
    if not row:
        abort(401,"Please sign in again")
    return row

@app.post("/api/auth/<mode>")
def auth(mode):
    db=g.db
    name=str(request.json.get("name","")).lower()
    password=request.json.get("password")
    if mode not in ("login","register") or not re.fullmatch("[a-z0-9_]{3,30}",name) or not isinstance(password,str) or not 8<=len(password)<=128:
        abort(422,"Check username and password length")
    if mode == "register":
        salt = secrets.token_bytes(16)
        try:
            uid = db.execute("INSERT INTO users VALUES(NULL,?,?,?)",
                             (name,salt,digest(password,salt))).lastrowid
        except sqlite3.IntegrityError:
            abort(409,"Username taken")
    else:
        row = db.execute("SELECT * FROM users WHERE name=?",(name,)).fetchone()
        if not row or not secrets.compare_digest(row["hash"],digest(password,row["salt"])):
            abort(401,"Incorrect username or password")
        uid = row["id"]
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires<=?",(time.time(),))
    db.execute("INSERT INTO sessions VALUES(?,?,?)",(token,uid,int(time.time())+86400))
    response=jsonify(name=name)
    response.set_cookie("session",token,httponly=True,samesite="strict",max_age=86400)
    return response

@app.post("/api/logout")
def logout():
    db=g.db
    response=jsonify(True)
    db.execute("DELETE FROM sessions WHERE token=?",(request.cookies.get("session"),))
    response.delete_cookie("session")
    return response

def check_month(month):
    try:
        assert_month = date.fromisoformat(month+"-01").isoformat()[:7]
        if month != assert_month:
            raise ValueError
    except ValueError:
        abort(422,"Invalid month")

@app.get("/api/month")
def report():
    u,db,month=user(),g.db,request.args.get("month","")
    check_month(month)
    args = (u["id"],month)
    rows = db.execute("""SELECT id,day,kind,category,amount,note FROM entries
        WHERE uid=? AND substr(day,1,7)=? ORDER BY day DESC,id DESC""",args)
    limits = db.execute("SELECT category,amount FROM budgets WHERE uid=? AND month=?",args)
    return {"name":u["name"],"entries":[dict(r) for r in rows],"limits":dict(limits),"categories":categories}

@app.post("/api/entries")
def save():
    u,db=user(),g.db
    id=request.args.get("id")
    body=request.json
    try:
        data=SimpleNamespace(day=date.fromisoformat(body["day"]),kind=body["kind"],
            category=body["category"],amount=body["amount"],note=body.get("note",""))
    except (KeyError,TypeError,ValueError):
        abort(422,"Check entry fields")
    if data.kind not in ("Income","Expense") or not data.amount or not isinstance(data.note,str) or len(data.note)>100:
        abort(422,"Invalid entry")
    allowed = categories if data.kind=="Expense" else ["Salary","Freelance","Other"]
    if data.category not in allowed or data.day>date.today():
        abort(422,"Check date and category")
    values = (data.day.isoformat(),data.kind,data.category,data.amount,data.note.strip(),u["id"])
    if id is None:
        return jsonify(db.execute("INSERT INTO entries(day,kind,category,amount,note,uid) VALUES(?,?,?,?,?,?)",values).lastrowid)
    if not db.execute("UPDATE entries SET day=?,kind=?,category=?,amount=?,note=? WHERE uid=? AND id=?",values+(id,)).rowcount:
        abort(404,"Entry missing")
    return jsonify(int(id))

@app.delete("/api/entries/<int:id>")
def remove(id):
    u,db=user(),g.db
    if not db.execute("DELETE FROM entries WHERE uid=? AND id=?",(u["id"],id)).rowcount:
        abort(404,"Entry missing")
    return jsonify(True)

@app.post("/api/budget")
def budget():
    u,db=user(),g.db
    body=request.json
    data=SimpleNamespace(month=str(body.get("month","")),category=body.get("category"),amount=body["amount"])
    check_month(data.month)
    if data.category not in ["Overall"]+categories:
        abort(422,"Unknown category")
    key = (u["id"],data.month,data.category)
    if data.amount:
        db.execute("INSERT OR REPLACE INTO budgets VALUES(?,?,?,?)",key+(data.amount,))
    else:
        db.execute("DELETE FROM budgets WHERE uid=? AND month=? AND category=?",key)
    return jsonify(True)

@app.get("/")
def home():
    return app.send_static_file("index.html")

if __name__=="__main__":
    app.run(host="127.0.0.1",port=8000,debug=False)

