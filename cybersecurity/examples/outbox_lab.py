"""cybersecurity: laboratório local de outbox/inbox com resultado incerto.

Python 3.11+ / stdlib. Dois bancos SQLite locais sintéticos, sem rede, PSP,
contas reais ou segredos. Não demonstra entrega externa exactly-once.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

ID = re.compile(r'[A-Za-z0-9_.:-]{1,100}\Z')
MAX_LEASE = 60


class Denied(ValueError):
    """Falha de política, não confirmação de efeito."""


def ident(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise Denied('identificador inválido')
    return value


def clock(now):
    if type(now) is not int or not 0 <= now <= 2**62:
        raise Denied('relógio interno inválido')
    return now


def units(value):
    if type(value) is not int or not 1 <= value <= 10_000:
        raise Denied('quantidade fora dos limites sintéticos')
    return value


@contextmanager
def transaction(path):
    conn = sqlite3.connect(path, timeout=5, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('BEGIN IMMEDIATE')
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


@dataclass(frozen=True)
class Claim:
    key: str
    tenant: str
    request: str
    resource: str
    quantity: int
    worker: str
    token: str
    lease_until: int
    attempt: int


@dataclass(frozen=True)
class Observation:
    """Registro de fixture interna confiável, NÃO corpo de webhook público."""
    receipt: str
    key: str
    tenant: str
    request: str
    resource: str
    quantity: int
    outcome: str
    observed_at: int


class MockProvider:
    """Segundo banco independente, imutável pela API de fixture.

    A chave deduplica efeitos SOMENTE neste provedor simulado. Não comprova
    nenhuma propriedade de um provedor real. submit não devolve confirmação.
    """
    def __init__(self, path: Path):
        self.path = path
        with transaction(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS fixture_source(id INTEGER PRIMARY KEY CHECK(id=1), source_id TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO fixture_source VALUES(1,?)",(uuid4().hex,))
            db.execute("""
                CREATE TABLE IF NOT EXISTS results(
                    key TEXT PRIMARY KEY, receipt TEXT UNIQUE NOT NULL,
                    tenant TEXT NOT NULL, request TEXT NOT NULL,
                    resource TEXT NOT NULL, quantity INTEGER NOT NULL,
                    outcome TEXT NOT NULL CHECK(outcome IN ('confirmed','rejected')),
                    observed_at INTEGER NOT NULL)
            """)

    def source_id(self):
        with transaction(self.path) as db:
            return db.execute("SELECT source_id FROM fixture_source WHERE id=1").fetchone()[0]

    def submit(self, claim: Claim, now: int, *, outcome='confirmed', lost_response=False):
        if not isinstance(claim, Claim):
            raise Denied('claim de fixture necessário')
        for value in (claim.key, claim.tenant, claim.request, claim.resource):
            ident(value)
        units(claim.quantity)
        clock(now)
        if outcome not in ('confirmed', 'rejected') or type(lost_response) is not bool:
            raise Denied('resultado de fixture inválido')
        with transaction(self.path) as db:
            old = db.execute('SELECT * FROM results WHERE key=?', (claim.key,)).fetchone()
            expected = (claim.tenant, claim.request, claim.resource, claim.quantity)
            if old is not None:
                if tuple(old[k] for k in ('tenant','request','resource','quantity')) != expected:
                    raise Denied('chave reutilizada com contexto diferente')
                # O primeiro resultado permanece canônico, sem duplicar efeito.
            else:
                db.execute('INSERT INTO results VALUES(?,?,?,?,?,?,?,?)',
                           (claim.key, uuid4().hex, *expected, outcome, now))
        if lost_response:
            raise TimeoutError('resposta sintética perdida após commit independente')

    def observe(self, key: str):
        ident(key)
        with transaction(self.path) as db:
            row = db.execute('SELECT * FROM results WHERE key=?', (key,)).fetchone()
            return Observation(**dict(row)) if row is not None else None

    def confirmed_effects(self):
        with transaction(self.path) as db:
            return db.execute("SELECT count(*) FROM results WHERE outcome='confirmed'").fetchone()[0]


class OutboxLab:
    """Fila durável local de intenções fictícias, sem saldo/transferência.

    tenant/worker são identificadores de fixtures já confiáveis. Não os aceite
    do cliente como prova de identidade, nem exponha estas funções via HTTP.
    """
    def __init__(self, path: Path):
        self.path = path
        with transaction(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS local_policy(id INTEGER PRIMARY KEY CHECK(id=1), time_floor INTEGER NOT NULL, provider_id TEXT)")
            db.execute("INSERT OR IGNORE INTO local_policy VALUES(1,0,NULL)")
            db.execute("""
                CREATE TABLE IF NOT EXISTS intents(
                    tenant TEXT NOT NULL, request TEXT NOT NULL,
                    resource TEXT NOT NULL, quantity INTEGER NOT NULL,
                    key TEXT UNIQUE NOT NULL, created_at INTEGER NOT NULL,
                    state TEXT NOT NULL CHECK(state IN ('pending','confirmed','rejected')),
                    PRIMARY KEY(tenant,request))
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS outbox(
                    key TEXT PRIMARY KEY REFERENCES intents(key),
                    state TEXT NOT NULL CHECK(state IN
                        ('queued','leased','unknown','complete','rejected')),
                    attempt INTEGER NOT NULL DEFAULT 0,
                    worker TEXT, token TEXT, lease_until INTEGER, claimed_at INTEGER)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS inbox(
                    receipt TEXT PRIMARY KEY, key TEXT UNIQUE NOT NULL REFERENCES intents(key),
                    outcome TEXT NOT NULL CHECK(outcome IN ('confirmed','rejected')),
                    observed_at INTEGER NOT NULL)
            """)

    def bind_provider(self, provider: MockProvider):
        """Explicit trusted fixture setup. Distinct mock DB cannot choose itself."""
        if type(provider) is not MockProvider or Path(provider.path).resolve()==Path(self.path).resolve():
            raise Denied('invalid provider fixture')
        source=provider.source_id()
        with transaction(self.path) as db:
            existing=db.execute("SELECT provider_id FROM local_policy WHERE id=1").fetchone()[0]
            if existing is not None and existing!=source:raise Denied('provider binding immutable in fixture')
            db.execute("UPDATE local_policy SET provider_id=? WHERE id=1",(source,))
    def _advance_time(self, now):
        """Separate durable expiry/time observation from business transaction rollback."""
        with transaction(self.path) as db:
            floor=db.execute("SELECT time_floor FROM local_policy WHERE id=1").fetchone()[0]
            if now<floor:return False
            db.execute("UPDATE local_policy SET time_floor=? WHERE id=1",(now,))
            self._expire(db,now)
            return True
    @staticmethod
    def _require_time(db,now):
        if db.execute("SELECT time_floor FROM local_policy WHERE id=1").fetchone()[0]!=now:
            raise Denied('clock superseded by later observation')
    def enqueue(self, tenant, request, resource, quantity, now):
        for value in (tenant, request, resource):
            ident(value)
        units(quantity)
        clock(now)
        if not self._advance_time(now):raise Denied('clock regression')
        with transaction(self.path) as db:
            self._require_time(db,now)
            old = db.execute('SELECT * FROM intents WHERE tenant=? AND request=?',
                             (tenant, request)).fetchone()
            if old is not None:
                if (old['resource'], old['quantity']) != (resource, quantity):
                    raise Denied('request id repetido com conteúdo diferente')
                return old['key']
            key = uuid4().hex
            db.execute("INSERT INTO intents VALUES(?,?,?,?,?,?,'pending')",
                       (tenant, request, resource, quantity, key, now))
            db.execute("INSERT INTO outbox(key,state) VALUES(?,'queued')", (key,))
            return key

    @staticmethod
    def _expire(db, now):
        # Nunca recoloca automaticamente um lease expirado na fila. A tentativa
        # anterior pode ter efetuado a operação antes de perder a resposta.
        db.execute("""UPDATE outbox SET state='unknown', worker=NULL, token=NULL,
                   lease_until=NULL WHERE state='leased' AND lease_until<=?""", (now,))

    def claim(self, worker, now, lease_seconds=30):
        ident(worker)
        clock(now)
        if type(lease_seconds) is not int or not 1 <= lease_seconds <= MAX_LEASE:
            raise Denied('lease fora dos limites')
        if not self._advance_time(now):raise Denied('clock regression')
        with transaction(self.path) as db:
            self._require_time(db,now)
            row = db.execute("""SELECT i.*, o.attempt FROM intents i JOIN outbox o
                             USING(key) WHERE o.state='queued' AND i.state='pending'
                             AND i.created_at<=? ORDER BY i.created_at,i.key LIMIT 1""",
                             (now,)).fetchone()
            if row is None:
                return None
            token = uuid4().hex
            expiry = now + lease_seconds
            db.execute("""UPDATE outbox SET state='leased', attempt=attempt+1,
                       worker=?,token=?,lease_until=?,claimed_at=? WHERE key=?""",
                       (worker, token, expiry, now, row['key']))
            return Claim(row['key'], row['tenant'], row['request'], row['resource'],
                         row['quantity'], worker, token, expiry, row['attempt']+1)

    def mark_unknown(self, claim: Claim, now):
        """Registra incerteza, nunca sucesso, após tentativa de envio.

        Lease vencido não permite atualização por worker antigo; a observação de
        expiração e o piso de tempo são persistidos antes da mutação.
        """
        if not isinstance(claim, Claim):
            raise Denied('claim inválida')
        clock(now)
        if not self._advance_time(now):return False
        with transaction(self.path) as db:
            self._require_time(db,now)
            updated = db.execute("""UPDATE outbox SET state='unknown',worker=NULL,
                                  token=NULL,lease_until=NULL
                                  WHERE key=? AND state='leased' AND worker=?
                                  AND token=? AND lease_until>? AND claimed_at<=? AND attempt=?""",
                                 (claim.key, claim.worker, claim.token, now, now, claim.attempt))
            return updated.rowcount == 1

    def reconcile(self, key, provider: MockProvider, now):
        """Somente consulta independente ao mock; resposta de submit não serve.

        Ausência de registro não prova que nada ocorreu. Mantém pendente. O
        mock tem resultados terminais imutáveis e deduplicação em banco próprio.
        """
        ident(key)
        clock(now)
        if type(provider) is not MockProvider or Path(provider.path).resolve() == Path(self.path).resolve():
            raise Denied('fonte de reconciliação sintética independente necessária')
        source=provider.source_id()
        if not self._advance_time(now):raise Denied('clock regression')
        receipt = provider.observe(key)
        with transaction(self.path) as db:
            self._require_time(db,now)
            if db.execute("SELECT provider_id FROM local_policy WHERE id=1").fetchone()[0]!=source:
                raise Denied('provider fixture not bound')
            intent = db.execute('SELECT * FROM intents WHERE key=?',(key,)).fetchone()
            row = db.execute('SELECT * FROM outbox WHERE key=?',(key,)).fetchone()
            if intent is None or row is None:
                raise Denied('intenção/outbox ausente')
            if receipt is None:
                if intent['state'] != 'pending':
                    raise Denied('resultado terminal sem evidência canônica')
                return intent['state']
            if (receipt.key != key or receipt.tenant != intent['tenant'] or
                    receipt.request != intent['request'] or receipt.resource != intent['resource']
                    or type(receipt.quantity) is not int or receipt.quantity != intent['quantity']
                    or receipt.outcome not in ('confirmed','rejected')
                    or clock(receipt.observed_at) > now or row['claimed_at'] is None
                    or receipt.observed_at < max(intent['created_at'], row['claimed_at'])):
                raise Denied('evidência de reconciliação incompatível')
            ident(receipt.receipt)
            old = db.execute('SELECT * FROM inbox WHERE receipt=? OR key=?',
                             (receipt.receipt, key)).fetchall()
            if old:
                expected = (receipt.receipt, key, receipt.outcome, receipt.observed_at)
                terminal = 'complete' if receipt.outcome == 'confirmed' else 'rejected'
                if (len(old) != 1 or tuple(old[0]) != expected or
                        intent['state'] != receipt.outcome or row['state'] != terminal):
                    raise Denied('recibo repetido incompatível ou estado inconsistente')
                return intent['state']
            if intent['state'] != 'pending' or row['state'] not in ('leased','unknown'):
                raise Denied('estado não permite confirmar por reconciliação')
            db.execute('INSERT INTO inbox VALUES(?,?,?,?)',
                       (receipt.receipt, key, receipt.outcome, receipt.observed_at))
            db.execute('UPDATE intents SET state=? WHERE key=?', (receipt.outcome, key))
            terminal = 'complete' if receipt.outcome == 'confirmed' else 'rejected'
            db.execute("""UPDATE outbox SET state=?,worker=NULL,token=NULL,lease_until=NULL
                       WHERE key=?""", (terminal,key))
            return receipt.outcome

    def snapshot(self, key):
        ident(key)
        with transaction(self.path) as db:
            row = db.execute("""SELECT i.state AS intent_state,o.state AS outbox_state,
                             i.key,o.attempt,
                             (SELECT count(*) FROM inbox WHERE inbox.key=i.key) AS receipts
                             FROM intents i JOIN outbox o USING(key) WHERE i.key=?""",
                             (key,)).fetchone()
            if row is None:
                raise Denied('registro inexistente')
            return dict(row)
