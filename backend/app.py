import secrets, sqlite3, time
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

root = Path(__file__).resolve().parents[1]
data = root / "database"
data.mkdir(exist_ok=True)
db = data / "campus.sqlite"
keyfile = data / "device.key"
if not keyfile.exists():
    keyfile.write_text(secrets.token_hex(24))
key = keyfile.read_text().strip()
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

@contextmanager
def transaction(write=True):
    c = sqlite3.connect(db, timeout=5)
    c.row_factory = sqlite3.Row
    try:
        with c:
            c.execute("pragma foreign_keys=on")
            c.execute("begin immediate" if write else "begin")
            yield c.execute
    finally:
        c.close()

def initialize():
    with transaction() as q:
        q("select 1").executescript((root/"backend/schema.sql").read_text())

initialize()

@app.middleware("http")
async def restrict(request: Request, call_next):
    if request.url.path in ("/tap","/heartbeat"):
        allowed = secrets.compare_digest(request.headers.get("x-key","").encode(),key.encode())
    else:
        allowed = request.client.host in ("127.0.0.1","testclient") and request.headers["host"].split(":")[0] in ("localhost","127.0.0.1","testserver")
        if request.method == "POST":
            allowed &= request.headers.get("x-campus") == "1"
    if not allowed:
        return JSONResponse({"detail":"Access denied"},403)
    response = await call_next(request)
    response.headers["Cache-Control"]="no-store"
    return response

@app.get("/")
def index():
    return FileResponse(root/"frontend/index.html")

@app.get("/health")
def health():
    with transaction(False) as q:
        q("select 1 from students limit 1")
    return {"service":"CampusTap"}

def now():
    return int(time.time())

@app.get("/state")
def state():
    with transaction(False) as q:
        return {**{t:[dict(r) for r in q("select * from "+t+(" where nim is not null" if t=="cards" else "")+" order by rowid desc"+(" limit 60" if t=="events" else ""))]
                   for t in ("students","sessions","cards","disabled","records","events","device","enrollment")}, "now":now()}

@app.post("/cards/{uid}/{action}")
def toggle(uid:str,action:str):
    with transaction() as q:
        check(action in ("enable","disable"),"Invalid action")
        check(q("select 1 from cards where uid=? and nim is not null",(uid,)).fetchone(),"Kartu sudah dilepas.")
        if action=="disable":
            q("insert or ignore into disabled values(?)",(uid,))
        else:
            q("delete from disabled where uid=?",(uid,))

class Input(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True, extra="forbid")

class Student(Input):
    nim:str=Field(pattern="^[A-Za-z0-9-]{1,24}$")
    name:str=Field(min_length=1,max_length=80)

class Course(Input):
    course:str=Field(min_length=1,max_length=100)

class Ownership(Input):
    owner:str
    target:str | None

@app.post("/ownership/{uid}")
def ownership(uid:str,change:Ownership):
    with transaction() as q:
        check(not q("select 1 from enrollment").fetchone(),"Selesaikan atau batalkan pendaftaran kartu dahulu.")
        if change.target is not None:
            check(change.target!=change.owner and q("select 1 from students where nim=?",(change.target,)).fetchone(),"Pilih mahasiswa lain.")
        # Keep the UID referenced by historical records, removing only its assignment.
        check(q("update cards set nim=? where uid=? and nim=?",(change.target,uid,change.owner)).rowcount,"Pemilik kartu sudah berubah. Periksa daftar terbaru.")
        if change.target is None:
            q("delete from disabled where uid=?",(uid,))

class Device(Input):
    device:str=Field(pattern="^[a-zA-Z0-9_-]{1,40}$")
    reader:bool=True

class Tap(Device):
    uid:str=Field(pattern="^([a-fA-F0-9]{8}|[a-fA-F0-9]{14}|[a-fA-F0-9]{20})$")

def check(ok,message):
    if not ok:
        raise HTTPException(409,message)

@app.post("/students")
def student(s:Student):
    with transaction() as q:
        check(q("insert or ignore into students values(?,?)",(s.nim,s.name)).rowcount,"NIM already exists")

@app.post("/sessions")
def start(s:Course):
    with transaction() as q:
        check(q("insert or ignore into sessions(course,started) values(?,?)",(s.course,now())).rowcount,"Close the current session first")

@app.post("/restart/{sid}")
def restart(sid:int,s:Course):
    with transaction() as q:
        timestamp=now()
        check(not q("select 1 from enrollment").fetchone(),"Selesaikan pendaftaran kartu dahulu.")
        check(q("update sessions set ended=? where id=? and ended is null",(timestamp,sid)).rowcount,"Sesi sudah berubah. Periksa sesi aktif.")
        q("insert into sessions(course,started) values(?,?)",(s.course,timestamp))

@app.post("/close/{sid}")
def close(sid:int):
    with transaction() as q:
        check(q("update sessions set ended=? where id=? and ended is null",(now(),sid)).rowcount,"Session already closed")

@app.post("/enroll/{nim}")
def enroll(nim:str):
    with transaction() as q:
        check(q("select 1 from students where nim=?",(nim,)).fetchone(),"Unknown student")
        check(q("insert or ignore into enrollment values(1,?)",(nim,)).rowcount,"Finish registration first")

@app.post("/cancel")
def cancel():
    with transaction() as q:
        q("delete from enrollment")

def seen(q,d):
    q("replace into device values(1,?,?,?)",(d.device,now(),d.reader))

@app.post("/heartbeat")
def heartbeat(d:Device):
    with transaction() as q:
        seen(q,d)
        return {"result":"register" if q("select 1 from enrollment").fetchone() else "ready"}

@app.post("/tap")
def tap(d:Tap):
    uid=d.uid.upper()
    with transaction() as q:
        seen(q,d)
        target=q("select nim from enrollment").fetchone()
        owner=q("select nim from cards where uid=? and nim is not null",(uid,)).fetchone()
        live=q("select id from sessions where ended is null").fetchone()
        nim=owner[0] if owner else None
        if not d.reader:
            result="reader_error"
        elif target:
            if owner:
                result="card_taken"
            else:
                nim=target[0]
                q("insert into cards(uid,nim) values(?,?) on conflict(uid) do update set nim=excluded.nim",(uid,nim))
                result="registered"
            q("delete from enrollment")
        elif not owner:
            result="unknown"
        elif q("select 1 from disabled where uid=?",(uid,)).fetchone():
            result="disabled"
        elif not live:
            result="closed"
        else:
            added=q("insert or ignore into records values(?,?,?,?)",(live[0],nim,now(),uid)).rowcount
            result="accepted" if added else "duplicate"
        q("insert into events(at,device,uid,result,nim) values(?,?,?,?,?)",(now(),d.device,uid,result,nim))
        return {"result":result}
