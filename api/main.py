from contextlib import closing
from pathlib import Path
import secrets
import tempfile

from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles

from fixtures.models import CASES
from api.service import analyse
from engine.errors.disclosure import applicant_case
from engine.record.store import connect, append, audit

ROOT=Path(__file__).resolve().parents[1]


def create_app(path):
    app=FastAPI(title="Spashta v0")
    @app.middleware("http")
    async def session(req,call_next):
        sid=req.cookies.get("spashta")
        fresh=not sid or len(sid)!=43
        req.state.sid=secrets.token_urlsafe(32) if fresh else sid
        res=await call_next(req)
        res.headers["Cache-Control"]="no-store"
        if fresh:
            res.set_cookie("spashta",req.state.sid,httponly=True,samesite="strict")
        return res
    def case(k):
        if k not in CASES:
            raise HTTPException(404)
        return CASES[k]
    def has(db,r,k,a):
        return db.execute("SELECT COUNT(*) FROM event WHERE session=? AND subject=? AND action=?",(r.state.sid,k,a)).fetchone()[0]
    @app.get("/api/cases")
    def cases():
        return [dict(id=k,name=v["name"],title=v["title"],locked=v.get("locked",False)) for k,v in CASES.items()]
    @app.get("/api/cases/{k}")
    def detail(k:str,request:Request):
        c=case(k)
        with closing(connect(path)) as db:
            if c.get("locked") and not has(db,request,k,"authenticate"):
                return {"locked":True}
        data=analyse(k)
        return applicant_case(data)
    @app.post("/api/staff")
    def staff(request:Request,body:dict):
        if body.get("code")!="864200":
            raise HTTPException(403)
        with closing(connect(path)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            append(db,request.state.sid,"staff","login",{})
        return {"ok":True}
    @app.get("/api/audit")
    def records(request:Request):
        with closing(connect(path)) as db:
            if not has(db,request,"staff","login"):
                raise HTTPException(403)
            return {**audit(db),"diagnostics":{k:{f:analyse(k)[f] for f in ("baseline","groups","rows","reconciliation")} for k in CASES}}
    @app.post("/api/cases/{k}/{action}")
    def act(k:str,action:str,request:Request,body:dict|None=None):
        c=case(k)
        with closing(connect(path)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            if action in ("authenticate","step-up"):
                if not c.get("locked") or (body or {}).get("code")!={"authenticate":"246810","step-up":"135790"}[action]:
                    raise HTTPException(403)
                if action=="step-up" and not has(db,request,k,"authenticate"):
                    raise HTTPException(403)
                result={"ok":True}
            elif action=="grievance":
                result={"submitted":True}
            elif action=="correct":
                if c.get("locked") and not has(db,request,k,"step-up"):
                    raise HTTPException(403)
                if has(db,request,k,"correct")>=3:
                    raise HTTPException(409)
                if "issue" not in c:
                    raise HTTPException(422)
                result={"outcome":c["outcomes"][int(analyse(k)["corrected"]>=0)]}
            elif action=="apply" and "products" in c:
                result={"requested":c["products"][2][:2]}
            else:
                raise HTTPException(404)
            receipt=append(db,request.state.sid,k,action,result)
            return {**result,"receipt":receipt}
    from api.credit import router
    app.include_router(router(path))
    app.mount("/",StaticFiles(directory=ROOT/"ui",html=True),name="ui")
    return app


app=create_app(Path(tempfile.gettempdir())/"spashta-v0.sqlite3")
