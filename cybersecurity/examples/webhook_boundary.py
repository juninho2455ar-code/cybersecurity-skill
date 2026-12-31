"""Synthetic boundary for payment-event admission, no network or crypto implementation.
Verifier is an injected trusted test adapter; never use fixture boolean in production.
"""
from dataclasses import dataclass
import json
import re
from typing import Callable
from examples.ledger import Ledger,ChargeFact,LedgerError

MAX_BODY=4096
IDENT=re.compile(r"[A-Za-z0-9_-]{1,100}\Z")
def valid_id(value):
    return isinstance(value,str) and IDENT.fullmatch(value) is not None
class AdmissionDenied(ValueError):pass

@dataclass(frozen=True)
class VerifiedContext:
    provider:str
    account:str
    environment:str
    verified:bool

@dataclass(frozen=True)
class IntentBinding:
    provider_account:str
    merchant:str
    amount:int
    currency:str
    provider:str

def unique_fields(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise AdmissionDenied("invalid body")
        result[k]=v
    return result

def bad_constant(_):raise AdmissionDenied("invalid body")

class Boundary:
    """Fixture mapping is server-controlled and immutable by the public event body."""
    def __init__(self,ledger:Ledger,verify:Callable[[bytes],VerifiedContext],bindings:dict[str,IntentBinding]):
        if not isinstance(bindings,dict) or not callable(verify):
            raise AdmissionDenied("invalid server binding")
        account_to_merchant={};merchant_to_account={}
        for intent,binding in bindings.items():
            if (not valid_id(intent) or not isinstance(binding,IntentBinding)
                    or not all(valid_id(v) for v in (binding.provider,binding.provider_account,binding.merchant))
                    or type(binding.amount) is not int or not 0<binding.amount<=10**12 or binding.currency!="BRL"):
                raise AdmissionDenied("invalid server binding")
            a=(binding.provider,binding.provider_account)
            m=(binding.provider,binding.merchant)
            if (a in account_to_merchant and account_to_merchant[a]!=m) or (m in merchant_to_account and merchant_to_account[m]!=a):
                raise AdmissionDenied("ambiguous server binding")
            account_to_merchant[a]=m;merchant_to_account[m]=a
        self.ledger=ledger;self.verify=verify;self.bindings=dict(bindings)
    def accept(self,raw):
        if type(raw) is not bytes or not 0<len(raw)<=MAX_BODY:
            raise AdmissionDenied("invalid body")
        try:ctx=self.verify(raw)
        except Exception:raise AdmissionDenied("verification unavailable") from None
        if (not isinstance(ctx,VerifiedContext) or ctx.verified is not True or ctx.environment!="test"
                or not valid_id(ctx.account) or not valid_id(ctx.provider)):
            raise AdmissionDenied("unverified event")
        try:
            data=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_fields,parse_constant=bad_constant)
        except (UnicodeError,ValueError,RecursionError):
            raise AdmissionDenied("invalid body") from None
        keys={"event_id","intent","amount","currency","state"}
        if not isinstance(data,dict) or data.keys()!=keys:
            raise AdmissionDenied("invalid body")
        if not all(isinstance(data[k],str) and 0<len(data[k])<=100 for k in ("event_id","intent","currency","state")):
            raise AdmissionDenied("invalid body")
        if type(data["amount"]) is not int or data["amount"]<=0 or data["state"] not in ("pending","paid","void"):
            raise AdmissionDenied("invalid body")
        binding=self.bindings.get(data["intent"])
        if (not isinstance(binding,IntentBinding) or not isinstance(binding.merchant,str)
                or ctx.account!=binding.provider_account or ctx.provider!=binding.provider
                or data["amount"]!=binding.amount or data["currency"]!=binding.currency):
            raise AdmissionDenied("context mismatch")
        try:
            return self.ledger.apply_charge_fact(ChargeFact(binding.provider,binding.merchant,data["event_id"],
                   data["intent"],binding.amount,binding.currency,data["state"]))
        except LedgerError:raise AdmissionDenied("event not accepted") from None
