"""Local synthetic subscriptions and event delivery; no WebSocket server or network.
Fixture identities/memberships are trusted inputs from simulated server, not browser claims.
"""
from dataclasses import dataclass
from threading import RLock
import re
from secrets import token_urlsafe

ID=re.compile(r"[a-z0-9-]{1,48}\Z")
class Denied(Exception):pass
class Limit(Exception):pass
@dataclass(frozen=True)
class Context:
    subject:str
    tenant:str
    active:bool=True
@dataclass(frozen=True)
class Event:
    tenant:str
    resource_id:str
    kind:str
    title:str
    internal_note:str=""
@dataclass
class Channel:
    tenant:str
    subject:str
    epoch:int
    topic:str
    pending:list

def ident(x):
    if not isinstance(x,str) or not ID.fullmatch(x):
        raise Denied("invalid fixture identifier")
    return x

class RealtimeLab:
    MAX_CHANNELS=4
    MAX_TOTAL_CHANNELS=64
    MAX_PENDING=8
    ROLES={"viewer":{"documents"},"finance":{"invoices"}}
    KINDS={"documents":"document_changed","invoices":"invoice_changed"}

    def __init__(self):
        self._lock=RLock();self._members={};self._channels={};self._channel_sequence=0
    def membership(self,subject,tenant,role):
        """Internal setup adapter; never exposed as client API."""
        ident(subject);ident(tenant)
        if role is not None and (not isinstance(role,str) or role not in self.ROLES):raise Denied("unknown role")
        key=(tenant,subject)
        with self._lock:
            epoch=self._members.get(key,(None,0))[1]+1
            self._members[key]=(role,epoch)
            # revoke pending old-channel data immediately inside local process
            removed=[k for k,v in self._channels.items() if (v.tenant,v.subject)==key]
            for k in removed:del self._channels[k]
    def _current(self,ctx,topic):
        if not isinstance(ctx,Context) or ctx.active is not True:raise Denied("not allowed")
        ident(ctx.subject);ident(ctx.tenant)
        if not isinstance(topic,str) or topic not in self.KINDS:raise Denied("not allowed")
        role,epoch=self._members.get((ctx.tenant,ctx.subject),(None,0))
        if topic not in self.ROLES.get(role,set()):raise Denied("not allowed")
        return epoch
    def subscribe(self,ctx,topic):
        with self._lock:
            epoch=self._current(ctx,topic)
            if (len(self._channels)>=self.MAX_TOTAL_CHANNELS or
                sum((x.tenant,x.subject)==(ctx.tenant,ctx.subject) for x in self._channels.values())>=self.MAX_CHANNELS):
                raise Limit("capacity")
            # Monotone local generation prevents reusing a stale handle after
            # revocation/regrant even if the synthetic token generator repeats.
            self._channel_sequence += 1
            k=f"{self._channel_sequence}-{token_urlsafe(18)}"
            self._channels[k]=Channel(ctx.tenant,ctx.subject,epoch,topic,[])
            return k
    def publish(self,event,source_verified):
        """Only a trusted synthetic publisher; no client publishing endpoint."""
        if source_verified is not True or not isinstance(event,Event):raise Denied("not allowed")
        ident(event.tenant);ident(event.resource_id)
        if (event.kind not in self.KINDS.values() or not isinstance(event.title,str) or not 1<=len(event.title)<=120):
            raise Denied("bad event")
        with self._lock:
            eligible=[]
            stale=[]
            for key,ch in self._channels.items():
                if ch.tenant!=event.tenant or self.KINDS[ch.topic]!=event.kind:continue
                try:
                    epoch=self._current(Context(ch.subject,ch.tenant),ch.topic)
                except Denied:
                    stale.append(key);continue
                if epoch!=ch.epoch:stale.append(key);continue
                eligible.append((key,ch))
            # Drop stale channel data; for backpressure close a full channel, not entire service.
            for k in stale:del self._channels[k]
            for k,ch in eligible:
                if len(ch.pending)>=self.MAX_PENDING:
                    del self._channels[k]
                else:
                    ch.pending.append({"resource_id":event.resource_id,"kind":event.kind,"title":event.title})
    def poll(self,ctx,key):
        if not isinstance(ctx,Context) or ctx.active is not True or not isinstance(key,str):raise Denied("not allowed")
        with self._lock:
            channel=self._channels.get(key)
            if channel is None or (channel.tenant,channel.subject)!=(ctx.tenant,ctx.subject):raise Denied("not allowed")
            epoch=self._current(ctx,channel.topic)
            if epoch!=channel.epoch:
                del self._channels[key]
                raise Denied("not allowed")
            rows=tuple(dict(item) for item in channel.pending)
            channel.pending.clear()
            return rows
    def close(self,ctx,key):
        if not isinstance(key,str):raise Denied("not allowed")
        with self._lock:
            channel=self._channels.get(key)
            if not isinstance(ctx,Context) or channel is None or (channel.tenant,channel.subject)!=(ctx.tenant,ctx.subject):
                raise Denied("not allowed")
            self._current(ctx,channel.topic)
            del self._channels[key]
