"""Synthetic defensive browser-session admission policy, standard library.

Only the cookie-authenticated endpoints of this laboratory, not a real
authentication system, token generator, CORS middleware or session store.
CSRF validation is a trusted result from the framework's established mechanism;
never derive it from request-supplied flags. No networking or real cookies.
"""
from dataclasses import dataclass
import re
from types import MappingProxyType
from urllib.parse import urlsplit

SAFE = frozenset({"GET", "HEAD"})
UNSAFE = frozenset({"POST", "PUT", "PATCH", "DELETE"})
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
class InvalidPolicy(ValueError): pass
class Denied(PermissionError): pass

def canonical_origin(origin):
    """Strict profile for one canonical HTTPS DNS origin, default port only."""
    if type(origin) is not str or not 1 <= len(origin) <= 253 or not origin.isascii():
        raise InvalidPolicy("invalid origin")
    try:
        v=urlsplit(origin)
        hostname=v.hostname
        if (v.scheme != "https" or not hostname or v.port is not None
          or v.path or v.query or v.fragment or v.username is not None or v.password is not None
          or origin != "https://" + hostname):
            raise InvalidPolicy("invalid origin")
        parts=hostname.split(".")
        if len(parts)<2 or not all(LABEL.fullmatch(x) for x in parts) or parts[-1].isdigit():
            raise InvalidPolicy("invalid origin")
        return origin
    except (ValueError,UnicodeError):
        raise InvalidPolicy("invalid origin") from None

@dataclass(frozen=True)
class CookieSettings:
    name: str = "__Host-session"
    secure: bool = True
    http_only: bool = True
    same_site: str = "Lax"
    path: str = "/"
    domain: str | None = None
    def validate(self):
        if (type(self.name) is not str or not re.fullmatch(r"__Host-[A-Za-z0-9_-]{1,40}",self.name)
          or self.secure is not True or self.http_only is not True
          or type(self.same_site) is not str or self.same_site not in ("Lax","Strict")
          or type(self.path) is not str or self.path != "/" or self.domain is not None):
            raise InvalidPolicy("invalid cookie settings")
        # Settings, not header serialization; framework supplies the actual cookie.
        return MappingProxyType({"name":self.name,"secure":True,"httponly":True,
                                 "samesite":self.same_site,"path":"/","domain":None})

@dataclass(frozen=True)
class Route:
    method: str
    mutates: bool
    requires_step_up: bool = False

@dataclass(frozen=True)
class FrameworkDecision:
    authenticated: bool
    authorized: bool
    session_current: bool
    csrf_validated: bool
    step_up_current: bool

class SessionBoundary:
    def __init__(self, origin: str, cookie: CookieSettings):
        if type(cookie) is not CookieSettings:
            raise InvalidPolicy("invalid cookie settings")
        self.origin=canonical_origin(origin)
        self.cookie=cookie.validate()

    def allow(self, route: Route, request_origin, result: FrameworkDecision):
        if type(route) is not Route or type(result) is not FrameworkDecision:
            raise Denied("request denied")
        if type(route.method) is not str or type(route.mutates) is not bool or type(route.requires_step_up) is not bool:
            raise Denied("request denied")
        if any(type(x) is not bool for x in (result.authenticated,result.authorized,result.session_current,
                                             result.csrf_validated,result.step_up_current)):
            raise Denied("request denied")
        if not (result.authenticated and result.authorized and result.session_current):
            raise Denied("request denied")
        if route.requires_step_up and not result.step_up_current:
            raise Denied("request denied")
        if route.method in SAFE:
            if route.mutates:
                raise Denied("request denied")
            # Reject an explicitly mismatched Origin. Missing Origin does not
            # establish same-origin; a nonmutating navigation may omit it.
            if request_origin is not None and (type(request_origin) is not str or request_origin!=self.origin):
                raise Denied("request denied")
            return True
        if route.method not in UNSAFE:
            raise Denied("request denied")
        if type(request_origin) is not str or request_origin!=self.origin or not result.csrf_validated:
            raise Denied("request denied")
        return True
