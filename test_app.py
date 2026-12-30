import os, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
with tempfile.NamedTemporaryFile(dir=".",suffix=".db",delete=False) as tmp:
    tmp.close()
    os.environ["TEAM2_DB"]=tmp.name
    from app import app,date
    app.testing=True
    a,b=app.test_client(),app.test_client()
    month=date.today().isoformat()[:7]
    url="/api/month?month="+month
    headers={"X-Pocket":"1"}
    def post(client,path,**data):
        return client.post("/api/"+path,json=data,headers=headers)
    assert a.get("/").status_code==200
    for file in ["logic.js","app.js","style.css"]:
        assert a.get("/static/"+file).status_code==200
    assert a.get(url).status_code==401
    assert post(a,"auth/login",name="demo",password="Team2Demo!").status_code==200
    assert len(a.get(url).json["entries"])==7
    assert post(a,"logout").status_code==200
    for client,name in [(a,"alice"),(b,"bob")]:
        assert post(client,"auth/register",name=name,password="testpass").status_code==200
    assert post(a,"auth/register",name="bob",password="testpass").status_code==409
    item=dict(amount=12345,day=month+"-01",kind="Expense",category="Food",note="Lunch")
    id=post(a,"entries",**item).json
    assert id
    path="entries?id="+str(id)
    item["amount"]=500
    assert post(b,path,**item).status_code==404
    assert b.delete("/api/entries/"+str(id),headers=headers).status_code==404
    assert post(a,path,**item).json==id
    assert post(a,"budget",month=month,category="Food",amount=500).json
    assert a.get(url).json["limits"]=={"Food":500}
    assert b.get(url).json["entries"]==[] and b.get(url).json["limits"]=={}
    assert post(a,"logout").json and a.get(url).status_code==401
    assert post(a,"auth/login",name="alice",password="testpass").json
    assert a.get(url).json["entries"][0]["amount"]==500
    assert post(a,"budget",month=month,category="Food",amount=0).json
    assert a.get(url).json["limits"]=={}
    for value in [-1,0,0.5]:
        item["amount"]=value
        assert post(a,"entries",**item).status_code==422
    assert a.delete("/api/entries/"+str(id),headers=headers).json
    assert not a.get(url).json["entries"]
    os.unlink(tmp.name)
    print("API checks passed")

