from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from backend import app as a

def test_workflow(tmp_path,monkeypatch):
    monkeypatch.setattr(a,"db",tmp_path/"test.db")
    a.initialize()
    c=TestClient(a.app,headers={"X-Campus":"1","X-Key":a.key})
    def tap(uid):
        return c.post("/tap",json=dict(device="test",uid=uid)).json()["result"]
    def state():
        return c.get("/state").json()
    assert TestClient(a.app).post("/tap").status_code==403
    assert c.post("/tap",json=dict(device="test",uid="001")).status_code==422
    assert c.post("/sessions",json=dict(course="Embedded")).is_success
    assert c.post("/sessions",json=dict(course="Other")).status_code==409
    for nim,uid in [("01","00ab1234"),("02","00010203040506")]:
        assert c.post("/students",json=dict(nim=nim,name="Student "+nim)).is_success
        assert c.post("/enroll/"+nim).is_success
        assert tap(uid)=="registered"
    c.post("/enroll/02")
    assert tap("00AB1234")=="card_taken"
    assert not state()["records"]
    assert c.post("/cards/00AB1234/disable").is_success
    assert tap("00ab1234")=="disabled"
    assert not state()["records"]
    assert c.post("/cards/00AB1234/enable").is_success
    with ThreadPoolExecutor(8) as pool:
        results=list(pool.map(tap,["00ab1234"]*8))
    assert results.count("accepted")==1 and results.count("duplicate")==7
    assert tap("00010203040506")=="accepted"
    assert tap("00112233445566778899")=="unknown"
    assert c.post("/close/1").is_success
    assert tap("00AB1234")=="closed"
    a.initialize()
    assert len(state()["records"])==2 and state()["sessions"][0]["ended"]
    old=state()["records"]
    path="/ownership/00AB1234"
    assert c.post(path,json={"owner":"01","target":"02"}).is_success
    assert c.post(path,json={"owner":"01","target":None}).status_code==409
    c.post("/sessions",json={"course":"Second"})
    assert tap("00AB1234")=="accepted"
    assert state()["records"][0]["nim"]=="02"
    assert tap("00010203040506")=="duplicate"
    assert c.post(path,json={"owner":"02","target":None}).is_success
    assert tap("00AB1234")=="unknown"
    c.post("/enroll/01")
    assert tap("00AB1234")=="registered"
    assert tap("00AB1234")=="accepted"
    assert state()["records"][-2:]==old
