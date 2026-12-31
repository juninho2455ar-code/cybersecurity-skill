"""Optional in-process ASGI lab. No server launcher or real auth/detection.
Guard context and risk signals only originate from trusted synthetic adapters.
"""
from threading import RLock
from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse
from examples.risk_controls import Context,Guard,Scope,Signal,Decision

class Lab:
    def __init__(self):
        self.guard=Guard()
        self.lock=RLock()
        self.counts={}
    def signal(self,tenant,scope,signal,verified):
        # Internal synthetic setup only; no route accepts signal values.
        with self.lock:return self.guard.signal(tenant,scope,signal,source_verified=verified)
    def observe_count(self,tenant):
        with self.lock:return self.counts.get(tenant,0)

def create_app(*, resolve=None, guard_lab=None):
    """resolve(request) returns verified synthetic (Context, Signal|None, available).
    Default rejects. This is an injected adapter contract, not authentication.
    """
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    state=guard_lab or Lab()
    def trusted(request:Request):
        if resolve is None:return None
        try:
            result=resolve(request)
            if not isinstance(result,tuple) or len(result)!=3:return None
            ctx,signal,available=result
            if not isinstance(ctx,Context) or (signal is not None and not isinstance(signal,Signal)) or available is not True:return None
            return ctx,signal,available
        except Exception:return None

    def reply(decision, data=None):
        status={Decision.ALLOW:200,Decision.DENY:403,Decision.HOLD:423,Decision.STEP_UP:403}[decision]
        if decision==Decision.ALLOW:return JSONResponse(data or {},status_code=status)
        return JSONResponse({"status":decision.value},status_code=status)

    @app.middleware("http")
    async def cache_private(request,call_next):
        response=await call_next(request)
        response.headers["Cache-Control"]="private, no-store"
        return response

    @app.get("/company/{tenant}/overview")
    def overview(tenant:str,context=Depends(trusted)):
        if context is None:return reply(Decision.DENY)
        ctx,signal,available=context
        with state.lock:
            dec=state.guard.decide(ctx,tenant,Scope.READ,signal=signal,context_available=available)
            return reply(dec,{"overview":"synthetic"} if dec==Decision.ALLOW else None)

    @app.post("/company/{tenant}/admin/maintenance")
    def maintenance(tenant:str,request:Request,context=Depends(trusted)):
        if context is None:return reply(Decision.DENY)
        ctx,signal,available=context
        with state.lock:
            latest=trusted(request)
            if latest is None or latest[0].subject!=ctx.subject or latest[0].tenant!=ctx.tenant:
                return reply(Decision.DENY)
            ctx,signal,available=latest
            dec=state.guard.decide(ctx,tenant,Scope.ADMIN,signal=signal,context_available=available)
            if dec==Decision.ALLOW:
                # This is only a synthetic counter, no actual maintenance action.
                state.counts[tenant]=state.counts.get(tenant,0)+1
            return reply(dec,{"operation":"synthetic"} if dec==Decision.ALLOW else None)
    return app
