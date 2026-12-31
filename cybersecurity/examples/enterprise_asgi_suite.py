"""Additional fictional ASGI boundary labs; no server launcher/network/real auth.
Identity and release/payment events are injected trusted test fixtures; do not deploy.
"""
from dataclasses import dataclass
from typing import Literal
from uuid import uuid4
from threading import RLock
from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from examples.ledger import Ledger
from examples.data_export import ExportLab, InvalidRequest, Unavailable
from examples.release_decision import ReleaseLab, Release

@dataclass(frozen=True)
class Identity:
    subject: str
    tenant: str
    role: str
    active: bool = True

def _app(resolve):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    @app.middleware("http")
    async def no_store(request,call_next):
        response=await call_next(request)
        response.headers["Cache-Control"]="private, no-store"
        return response
    @app.exception_handler(RequestValidationError)
    async def invalid(_request,_error):
        return JSONResponse({"status":"invalid"},status_code=400)
    def identity(request:Request):
        if resolve is None:raise HTTPException(403,detail="not authorized")
        try:value=resolve(request)
        except Exception:raise HTTPException(403,detail="not authorized") from None
        if (not isinstance(value,Identity) or value.active is not True or not isinstance(value.subject,str)
                or not value.subject or not isinstance(value.tenant,str) or not value.tenant or not isinstance(value.role,str)):
            raise HTTPException(403,detail="not authorized")
        return value
    return app,identity

def require(actor,tenant,roles):
    if actor.tenant!=tenant or actor.role not in roles:raise HTTPException(403,detail="not authorized")

def revalidate(current,request,original,tenant,roles):
    latest=current(request)
    require(latest,tenant,roles)
    if latest.subject!=original.subject or latest.tenant!=original.tenant or latest.role!=original.role:
        raise HTTPException(403,detail="not authorized")
    return latest

class Order(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    product:Literal["starter","pro"]
    quantity:int=Field(ge=1,le=3)

def checkout_app(ledger:Ledger,resolve=None):
    app,current=_app(resolve)
    lock=RLock()
    # Fixed synthetic private catalog in minor units; pricing is never client authority.
    prices={"starter":1000,"pro":2500}
    @app.post("/companies/{tenant}/orders")
    def create_order(tenant:str,order:Order,request:Request,actor:Identity=Depends(current)):
        require(actor,tenant,{"merchant"})
        with lock:
            revalidate(current,request,actor,tenant,{"merchant"})
            identifier=uuid4().hex
            amount=prices[order.product]*order.quantity
            try:ledger.create_charge(tenant,identifier,"synthetic_provider",amount)
            except Exception:raise HTTPException(503,detail="unavailable") from None
            return {"order":identifier,"amount_minor":amount,"state":"pending"}
    @app.get("/companies/{tenant}/balance")
    def balance(tenant:str,request:Request,actor:Identity=Depends(current)):
        require(actor,tenant,{"merchant"})
        try:available,reserved=ledger.balances(tenant)
        except Exception:raise HTTPException(503,detail="unavailable") from None
        revalidate(current,request,actor,tenant,{"merchant"})
        return {"available":available,"reserved":reserved}
    return app

class ExportRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    purpose:Literal["resumo","conciliacao"]
    fields:list[Literal["ref","estado","centavos"]]=Field(min_length=1,max_length=3)

def report_app(lab:ExportLab,resolve=None):
    app,current=_app(resolve)
    @app.post("/companies/{tenant}/reports")
    def stage(tenant:str,body:ExportRequest,request:Request,actor:Identity=Depends(current)):
        require(actor,tenant,{"reader","finance"})
        revalidate(current,request,actor,tenant,{"reader","finance"})
        try:oid=lab.stage(tenant,actor.subject,body.purpose,body.fields)
        except (InvalidRequest,Unavailable):raise HTTPException(403,detail="not available") from None
        except Exception:raise HTTPException(503,detail="unavailable") from None
        return {"report":oid}
    @app.post("/companies/{tenant}/reports/{oid}/claim")
    def claim(tenant:str,oid:str,request:Request,actor:Identity=Depends(current)):
        require(actor,tenant,{"reader","finance"})
        revalidate(current,request,actor,tenant,{"reader","finance"})
        try:body=lab.claim(tenant,actor.subject,oid)
        except (InvalidRequest,Unavailable):raise HTTPException(403,detail="not available") from None
        except Exception:raise HTTPException(503,detail="unavailable") from None
        return Response(body,media_type="application/json")
    return app

def change_review_app(lab:ReleaseLab,release:Release,now,resolve=None):
    app,current=_app(resolve)
    @app.get("/companies/{tenant}/candidate")
    def candidate(tenant:str,request:Request,actor:Identity=Depends(current)):
        require(actor,"internal",{"release-reader"})
        if tenant!="internal":raise HTTPException(403,detail="not authorized")
        try:decision=lab.evaluate(release,now())
        except Exception:raise HTTPException(503,detail="unavailable") from None
        revalidate(current,request,actor,"internal",{"release-reader"})
        # Only release eligibility; no manifest contents, reasons, deploy or action.
        return {"eligible":decision.eligible,"deployed":False}
    return app
