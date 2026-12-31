"""Laboratório cybersecurity: integridade local de cobranças e saques fictícios.

Python 3.11+; somente stdlib. Não é integração de pagamentos, API, KYC,
autenticação, verificação criptográfica, nem livro contábil regulamentar.
Os métodos "apply_*_fact" são chamados por um adaptador interno simulado;
em produção, somente após autenticação, validação contextual e consulta
autorizada ao PSP conforme a documentação específica. Nunca exponha estes
métodos diretamente ao cliente. Use banco temporário; não conecte dados reais.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory

MAX_AMOUNT = 10**12
MAX_BALANCE = 10**15
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")


class LedgerError(Exception):
    """A operação foi rejeitada; não representa sucesso financeiro."""


class Conflict(LedgerError):
    pass


class InsufficientFunds(LedgerError):
    pass


@dataclass(frozen=True)
class ChargeFact:
    # Representação fictícia de um fato já validado pelo adaptador interno.
    provider: str
    merchant: str
    event: str
    charge: str
    amount: int
    currency: str
    state: str


@dataclass(frozen=True)
class WithdrawalFact:
    provider: str
    merchant: str
    event: str
    withdrawal: str
    amount: int
    currency: str
    destination: str
    state: str


def ident(value: str) -> str:
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
        raise LedgerError("identificador inválido")
    return value


def money(value: int) -> int:
    if type(value) is not int or not 0 < value <= MAX_AMOUNT:
        raise LedgerError("valor inteiro positivo em centavos exigido")
    return value


def brl(value: str) -> str:
    if value != "BRL":
        raise LedgerError("somente BRL no laboratório")
    return value


SCHEMA = f"""
CREATE TABLE accounts(
  merchant TEXT PRIMARY KEY,
  available INTEGER NOT NULL DEFAULT 0 CHECK(typeof(available)='integer' AND available BETWEEN 0 AND {MAX_BALANCE}),
  reserved INTEGER NOT NULL DEFAULT 0 CHECK(typeof(reserved)='integer' AND reserved BETWEEN 0 AND {MAX_BALANCE})
);
CREATE TABLE charges(
  merchant TEXT NOT NULL REFERENCES accounts(merchant),
  charge TEXT NOT NULL,
  provider TEXT NOT NULL,
  amount INTEGER NOT NULL CHECK(typeof(amount)='integer' AND amount BETWEEN 1 AND {MAX_AMOUNT}),
  currency TEXT NOT NULL CHECK(currency='BRL'),
  state TEXT NOT NULL CHECK(state IN('pending','paid','void')),
  PRIMARY KEY(merchant, charge)
);
CREATE TABLE withdrawals(
  merchant TEXT NOT NULL REFERENCES accounts(merchant),
  withdrawal TEXT NOT NULL,
  provider TEXT NOT NULL,
  amount INTEGER NOT NULL CHECK(typeof(amount)='integer' AND amount BETWEEN 1 AND {MAX_AMOUNT}),
  currency TEXT NOT NULL CHECK(currency='BRL'),
  destination TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN('reserved','unknown','settled','released')),
  PRIMARY KEY(merchant, withdrawal)
);
CREATE TABLE journal(
  merchant TEXT NOT NULL REFERENCES accounts(merchant),
  kind TEXT NOT NULL CHECK(kind IN('credit','reserve','settle','release')),
  object_id TEXT NOT NULL,
  da INTEGER NOT NULL,
  dr INTEGER NOT NULL,
  PRIMARY KEY(merchant,kind,object_id),
  CHECK((kind='credit' AND da>0 AND dr=0)
    OR (kind='reserve' AND da<0 AND dr=-da)
    OR (kind='settle' AND da=0 AND dr<0)
    OR (kind='release' AND da>0 AND dr=-da))
);
CREATE TABLE events(
  provider TEXT NOT NULL,
  merchant TEXT NOT NULL REFERENCES accounts(merchant),
  event TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN('charge','withdrawal')),
  object_id TEXT NOT NULL,
  amount INTEGER NOT NULL CHECK(amount BETWEEN 1 AND {MAX_AMOUNT}),
  currency TEXT NOT NULL CHECK(currency='BRL'),
  destination TEXT NOT NULL,
  state TEXT NOT NULL,
  PRIMARY KEY(provider,merchant,event)
);
"""


class Ledger:
    """Exemplo didático de um processo com várias conexões curtas no SQLite."""

    def __init__(self, path: Path):
        self.path = Path(path)
        # O exemplo exige arquivo local já inicializado, não aceita URI.
        if not self.path.is_file():
            raise FileNotFoundError("inicialize um arquivo de laboratório primeiro")

    @classmethod
    def initialize(cls, path: Path):
        path = Path(path)
        # Nunca trunca banco existente; exclusivamente para scratch sintético.
        with path.open("xb"):
            pass
        conn = sqlite3.connect(path, isolation_level=None, timeout=2.0)
        try:
            conn.executescript(SCHEMA)
        finally:
            conn.close()
        return cls(path)

    @contextmanager
    def _transaction(self, write=True):
        conn = sqlite3.connect(self.path, isolation_level=None, timeout=2.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            # O bloqueio de escrita é adquirido antes de consultar saldo.
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def add_merchant(self, merchant):
        """Provisionamento fictício interno, não cadastro exposto ao cliente."""
        ident(merchant)
        with self._transaction() as conn:
            conn.execute("INSERT INTO accounts(merchant) VALUES (?)", (merchant,))

    def _account(self, conn, merchant):
        row = conn.execute("SELECT * FROM accounts WHERE merchant=?", (merchant,)).fetchone()
        if row is None:
            raise LedgerError("conta desconhecida")
        return row

    def balances(self, merchant):
        ident(merchant)
        with self._transaction(False) as conn:
            row = self._account(conn, merchant)
            return row["available"], row["reserved"]

    def _journal(self, conn, merchant, kind, oid, da, dr):
        cur = conn.execute(
            "UPDATE accounts SET available=available+?, reserved=reserved+? "
            "WHERE merchant=? AND available+? BETWEEN 0 AND ? AND reserved+? BETWEEN 0 AND ?",
            (da, dr, merchant, da, MAX_BALANCE, dr, MAX_BALANCE),
        )
        if cur.rowcount != 1:
            raise LedgerError("limite contábil violado")
        conn.execute(
            "INSERT INTO journal VALUES (?,?,?,?,?)", (merchant, kind, oid, da, dr)
        )

    def create_charge(self, merchant, charge, provider, amount, currency="BRL"):
        """Valor determinado por regra de negócio do servidor fictício."""
        ident(merchant); ident(charge); ident(provider); money(amount); brl(currency)
        with self._transaction() as conn:
            self._account(conn, merchant)
            row = conn.execute(
                "SELECT * FROM charges WHERE merchant=? AND charge=?", (merchant, charge)
            ).fetchone()
            if row:
                if (row["provider"], row["amount"], row["currency"]) != (provider, amount, currency):
                    raise Conflict("chave vinculada a outra cobrança")
                return row["state"]
            conn.execute(
                "INSERT INTO charges VALUES (?,?,?,?,?,'pending')",
                (merchant, charge, provider, amount, currency),
            )
            return "pending"

    def _event(self, conn, fact, kind, oid, destination=""):
        # O escopo representa uma conta PSP mapeada exclusivamente ao merchant.
        # Em arquiteturas diferentes, usar ID de conta PSP + namespace documentado.
        fields = (fact.provider, fact.merchant, fact.event, kind, oid,
                  fact.amount, fact.currency, destination, fact.state)
        row = conn.execute(
            "SELECT * FROM events WHERE provider=? AND merchant=? AND event=?", fields[:3]
        ).fetchone()
        if row:
            if tuple(row) != fields:
                raise Conflict("evento reutilizado com conteúdo divergente")
            return False
        conn.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)", fields)
        return True

    def apply_charge_fact(self, fact: ChargeFact):
        """Somente fatos sintéticos já validados por adaptador interno confiável."""
        for value in (fact.provider, fact.merchant, fact.event, fact.charge):
            ident(value)
        money(fact.amount); brl(fact.currency)
        if fact.state not in {"pending", "paid", "void"}:
            raise LedgerError("estado de cobrança desconhecido")
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM charges WHERE merchant=? AND charge=?",
                (fact.merchant, fact.charge),
            ).fetchone()
            if row is None or (row["provider"], row["amount"], row["currency"]) != (
                fact.provider, fact.amount, fact.currency
            ):
                raise Conflict("fato não corresponde à cobrança registrada")
            if not self._event(conn, fact, "charge", fact.charge):
                return row["state"]
            state = row["state"]
            # Pending tardio não regride terminal; terminais incompatíveis ficam
            # pendentes de conciliação (transação reverte, sem crédito fictício).
            if fact.state == "pending" or state == fact.state:
                return state
            if state != "pending":
                raise Conflict("terminais incompatíveis: conciliar")
            if fact.state == "paid":
                self._journal(conn, fact.merchant, "credit", fact.charge, fact.amount, 0)
            conn.execute(
                "UPDATE charges SET state=? WHERE merchant=? AND charge=?",
                (fact.state, fact.merchant, fact.charge),
            )
            return fact.state

    def reserve_withdrawal(self, merchant, withdrawal, provider, amount, destination, currency="BRL"):
        """Reserva local para um destino fictício já autorizado no servidor.

        "withdrawal" é identificador durável da intenção; mesma intenção usa a
        mesma chave. O adaptador futuro deve reaproveitá-lo também no PSP.
        """
        for value in (merchant, withdrawal, provider, destination):
            ident(value)
        money(amount); brl(currency)
        with self._transaction() as conn:
            account = self._account(conn, merchant)
            row = conn.execute(
                "SELECT * FROM withdrawals WHERE merchant=? AND withdrawal=?", (merchant, withdrawal)
            ).fetchone()
            if row:
                if (row["provider"], row["amount"], row["currency"], row["destination"]) != (
                    provider, amount, currency, destination
                ):
                    raise Conflict("chave vinculada a outra intenção")
                return row["state"]
            if account["available"] < amount:
                raise InsufficientFunds("saldo disponível insuficiente")
            conn.execute(
                "INSERT INTO withdrawals VALUES (?,?,?,?,?,?,'reserved')",
                (merchant, withdrawal, provider, amount, currency, destination),
            )
            self._journal(conn, merchant, "reserve", withdrawal, -amount, amount)
            return "reserved"

    def mark_unknown(self, merchant, withdrawal):
        """Timeout do adaptador: manter reserva; não presumir sucesso ou falha."""
        ident(merchant); ident(withdrawal)
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT state FROM withdrawals WHERE merchant=? AND withdrawal=?", (merchant, withdrawal)
            ).fetchone()
            if row is None:
                raise LedgerError("saque desconhecido")
            if row["state"] == "reserved":
                conn.execute(
                    "UPDATE withdrawals SET state='unknown' WHERE merchant=? AND withdrawal=?",
                    (merchant, withdrawal),
                )
                return "unknown"
            return row["state"]

    def apply_withdrawal_fact(self, fact: WithdrawalFact):
        """Resultado terminal autorizado do PSP (simulado); não aceitar cliente."""
        for value in (fact.provider, fact.merchant, fact.event, fact.withdrawal, fact.destination):
            ident(value)
        money(fact.amount); brl(fact.currency)
        if fact.state not in {"settled", "released"}:
            raise LedgerError("resultado terminal desconhecido")
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM withdrawals WHERE merchant=? AND withdrawal=?",
                (fact.merchant, fact.withdrawal),
            ).fetchone()
            if row is None or (row["provider"], row["amount"], row["currency"], row["destination"]) != (
                fact.provider, fact.amount, fact.currency, fact.destination
            ):
                raise Conflict("fato não corresponde ao saque reservado")
            if not self._event(conn, fact, "withdrawal", fact.withdrawal, fact.destination):
                return row["state"]
            if row["state"] == fact.state:
                return fact.state
            if row["state"] not in {"reserved", "unknown"}:
                raise Conflict("terminais incompatíveis: conciliar")
            if fact.state == "settled":
                self._journal(conn, fact.merchant, "settle", fact.withdrawal, 0, -fact.amount)
            else:
                # Somente após falha final confirmada, não após simples timeout.
                self._journal(conn, fact.merchant, "release", fact.withdrawal, fact.amount, -fact.amount)
            conn.execute(
                "UPDATE withdrawals SET state=? WHERE merchant=? AND withdrawal=?",
                (fact.state, fact.merchant, fact.withdrawal),
            )
            return fact.state

    def reconcile(self, merchant):
        """Conciliação interna somente leitura, em snapshot consistente.
        
        Não prova igualdade com o PSP. Uma conciliação externa separada deve
        comparar relatórios do PSP autenticados, valores, taxas e liquidações.
        """
        ident(merchant)
        with self._transaction(False) as conn:
            account = self._account(conn, merchant)
            # Reconstitui todos os deltas esperados diretamente dos objetos.
            expected = set()
            reserved = 0
            for row in conn.execute("SELECT * FROM charges WHERE merchant=?", (merchant,)):
                if row["state"] == "paid":
                    expected.add(("credit", row["charge"], row["amount"], 0))
            for row in conn.execute("SELECT * FROM withdrawals WHERE merchant=?", (merchant,)):
                oid, amount, state = row["withdrawal"], row["amount"], row["state"]
                expected.add(("reserve", oid, -amount, amount))
                if state == "settled":
                    expected.add(("settle", oid, 0, -amount))
                elif state == "released":
                    expected.add(("release", oid, amount, -amount))
                else:
                    reserved += amount
            actual = {tuple(row) for row in conn.execute(
                "SELECT kind,object_id,da,dr FROM journal WHERE merchant=?", (merchant,)
            )}
            av_sum = sum(item[2] for item in actual)
            res_sum = sum(item[3] for item in actual)
            problems = []
            if actual != expected:
                problems.append("lançamentos divergentes dos estados")
            if av_sum != account["available"] or res_sum != account["reserved"]:
                problems.append("saldo divergente do diário")
            if reserved != account["reserved"]:
                problems.append("reserva divergente dos saques abertos")
            return tuple(problems)


if __name__ == "__main__":
    # Nunca usa arquivo informado pelo usuário nem acessa rede.
    with TemporaryDirectory(prefix="cybersecurity-ledger-") as tmp:
        ledger = Ledger.initialize(Path(tmp) / "synthetic.sqlite")
        ledger.add_merchant("loja_demo")
        ledger.create_charge("loja_demo", "c1", "psp_demo", 10000)
        ledger.apply_charge_fact(ChargeFact("psp_demo", "loja_demo", "e1", "c1", 10000, "BRL", "paid"))
        ledger.reserve_withdrawal("loja_demo", "s1", "psp_demo", 3000, "destino_demo")
        ledger.mark_unknown("loja_demo", "s1")
        print("Saldo (disponível, reservado), em centavos fictícios:", ledger.balances("loja_demo"))
        print("Conciliação interna:", ledger.reconcile("loja_demo") or "sem divergências detectadas")
