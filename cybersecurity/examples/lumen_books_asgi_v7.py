"""In-process ASGI adapter for corrected synthetic Lumen Books.
No server binding, real authentication, PSP, network, or production data.
Identity dependency is deliberately deny-by-default and overridden only in tests.
Worker/provider notices remain internal domain calls, not HTTP endpoints.
"""
import sqlite3
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel,ConfigDict,StrictInt,StrictStr,StrictBool
from examples.lumen_books_v7 import Actor, Books, Denied, Missing, Conflict

class Payout(BaseModel):
    model_config=ConfigDict(extra="forbid")
    request_key: StrictStr
    credits: StrictInt
class ExportRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
class MemberChange(BaseModel):
    model_config=ConfigDict(extra="forbid")
    role:StrictStr
    active:StrictBool=True

def verified_actor():
    raise HTTPException(401,"authentication required")

def create_app(books:Books):
    app=FastAPI()
    @app.middleware("http")
    async def private_responses(request,call_next):
        result=await call_next(request)
        result.headers["Cache-Control"]="private, no-store"
        return result
    @app.exception_handler(sqlite3.Error)
    @app.exception_handler(OSError)
    async def unavailable(_request,_error):
        return JSONResponse({"detail":"service unavailable"},status_code=503)
    @app.exception_handler(Denied)
    async def denied(_request,_error):return JSONResponse({"detail":"access denied"},status_code=403)
    @app.exception_handler(Missing)
    async def missing(_request,_error):return JSONResponse({"detail":"resource unavailable"},status_code=404)
    @app.exception_handler(Conflict)
    async def conflict(_request,_error):return JSONResponse({"detail":"request conflict"},status_code=409)
    @app.exception_handler(ValueError)
    async def invalid(_request,_error):return JSONResponse({"detail":"invalid request"},status_code=400)
    @app.get("/invoices/{number}")
    def invoice(number:int,actor:Actor=Depends(verified_actor)):return books.invoice(actor,number)
    @app.get("/overview")
    def overview(actor:Actor=Depends(verified_actor)):return books.overview(actor)
    @app.get("/balance")
    def balance(actor:Actor=Depends(verified_actor)):return books.balance(actor)
    @app.post("/payouts")
    def payout(body:Payout,actor:Actor=Depends(verified_actor)):
        return books.request_payout(actor,body.request_key,body.credits)
    @app.post("/exports")
    def generate(body:ExportRequest|None=None,actor:Actor=Depends(verified_actor)):return {"job":books.request_export(actor)}
    @app.get("/exports/{job}")
    def status(job:int,actor:Actor=Depends(verified_actor)):return books.export_status(actor,job)
    @app.get("/artifacts/{artifact}")
    def artifact(artifact:str,actor:Actor=Depends(verified_actor)):
        return Response(books.read_artifact(actor,artifact),media_type="text/csv",
                        headers={"Cache-Control":"private, no-store","Content-Disposition":"attachment; filename=report.csv"})
    @app.patch("/members/{member}")
    def change(member:str,body:MemberChange,actor:Actor=Depends(verified_actor)):
        books.change_member(actor,member,body.role,body.active);return {"status":"updated"}
    @app.get("/transfers")
    def transfers(actor:Actor=Depends(verified_actor)):return books.transfers(actor)
    return app
