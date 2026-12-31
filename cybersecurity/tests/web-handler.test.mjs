import test from "node:test";
import assert from "node:assert/strict";
import { createWebHandler, authorized } from "../examples/web-handler.mjs";

const ORIGIN = "https://cybersecurity.example.test";
const SESSION = (actorId, memberships, active = true) => ({
  actorId, memberships, active, credentialKind: "cookie",
});
const REQUEST = (overrides = {}) => ({
  method: "GET",
  pathname: "/api/organizations/org-a/profile",
  sessionRef: "fixture-manager",
  origin: ORIGIN,
  ...overrides,
});
const PATCH = (body = { displayName: "Nome Novo" }, overrides = {}) =>
  REQUEST({ method: "PATCH", body, ...overrides });

function laboratory() {
  const sessions = new Map([
    ["fixture-manager", SESSION("actor-1", [{ tenantId: "org-a", role: "manager" }])],
    ["fixture-viewer", SESSION("actor-2", [{ tenantId: "org-a", role: "viewer" }])],
    ["fixture-auditor", SESSION("actor-3", [{ tenantId: "org-a", role: "auditor" }])],
    ["fixture-b", SESSION("actor-b", [{ tenantId: "org-b", role: "owner" }])],
    ["fixture-revoked", SESSION("actor-4", [{ tenantId: "org-a", role: "owner" }], false)],
  ]);
  const profiles = new Map([
    ["org-a", { tenantId: "org-a", displayName: "Empresa A", internalNote: "CANARIO-INTERNO-A" }],
    ["org-b", { tenantId: "org-b", displayName: "Empresa B", internalNote: "CANARIO-INTERNO-B" }],
  ]);
  const summaries = new Map([
    ["org-a", { tenantId: "org-a", documentCount: 5, privateDetail: "CANARIO-INTERNO-C" }],
    ["org-b", { tenantId: "org-b", documentCount: 2, privateDetail: "CANARIO-INTERNO-D" }],
  ]);
  const switches = {
    sessionFailure: false, readFailure: false, writeFailure: false,
    revokeDuringRead: false, revokeAtWrite: false, mismatchedReturn: false, missingReturn: false,
    ambiguousAfterCommit: false,
  };
  const calls = { read: 0, summary: 0, write: 0, commits: 0 };
  const resolveSession = async (ref) => {
    if (switches.sessionFailure) throw new Error("CANARIO-INTERNO-SESSION");
    const s = sessions.get(ref);
    return s ? structuredClone(s) : null;
  };
  const repository = {
    async readProfile({ tenantId }) {
      calls.read++;
      if (switches.readFailure) throw new Error("CANARIO-INTERNO-READ");
      if (switches.revokeDuringRead) sessions.delete("fixture-manager");
      if (switches.missingReturn) return null;
      if (switches.mismatchedReturn) return profiles.get("org-b");
      return structuredClone(profiles.get(tenantId));
    },
    async readSummary({ tenantId }) {
      calls.summary++;
      if (switches.readFailure) throw new Error("CANARIO-INTERNO-SUMMARY");
      return structuredClone(summaries.get(tenantId));
    },
    async updateProfile({ tenantId, actorId, sessionRef, displayName }) {
      calls.write++;
      if (switches.writeFailure) throw new Error("CANARIO-INTERNO-WRITE");
      if (switches.revokeAtWrite) sessions.delete(sessionRef);
      // Etapa síncrona de fixture: nenhuma espera entre decisão e efeito.
      // Em produção substituir por contrato transacional equivalente.
      const current = sessions.get(sessionRef);
      if (current?.actorId !== actorId || !authorized(current, tenantId, "profile.update")) {
        return "denied";
      }
      profiles.set(tenantId, { ...profiles.get(tenantId), displayName });
      calls.commits++;
      if (switches.ambiguousAfterCommit) throw new Error("CANARIO-INTERNO-COMMIT");
      return "updated";
    },
  };
  return {
    handle: createWebHandler({ resolveSession, repository, trustedOrigin: ORIGIN }),
    profiles, sessions, calls, switches,
  };
}

function expectPrivate(response) {
  assert.equal(response.headers["Cache-Control"], "private, no-store");
  assert.equal(response.headers["Content-Type"], "application/json");
  assert.doesNotMatch(JSON.stringify(response), /CANARIO-INTERNO/u);
}

test("leitura válida de A e B projeta apenas campos públicos do objeto autorizado", async () => {
  const lab = laboratory();
  const a = await lab.handle(REQUEST());
  const b = await lab.handle(REQUEST({ pathname: "/api/organizations/org-b/profile", sessionRef: "fixture-b" }));
  assert.equal(a.status, 200); assert.equal(b.status, 200);
  assert.deepEqual(a.body, { tenantId: "org-a", displayName: "Empresa A" });
  assert.deepEqual(b.body, { tenantId: "org-b", displayName: "Empresa B" });
  expectPrivate(a); expectPrivate(b);
});
test("auditor pode ler resumo, mas não tem ação de editar/perfil", async () => {
  const lab = laboratory();
  const summary = await lab.handle(REQUEST({ pathname: "/api/organizations/org-a/summary", sessionRef: "fixture-auditor" }));
  assert.equal(summary.status, 200);
  assert.deepEqual(summary.body, { tenantId: "org-a", documentCount: 5 });
  expectPrivate(summary);
  assert.equal((await lab.handle(REQUEST({ sessionRef: "fixture-auditor" }))).status, 403);
  assert.equal((await lab.handle(PATCH(undefined, { sessionRef: "fixture-auditor" }))).status, 403);
  assert.equal(lab.calls.write, 0);
});
test("viewer lê A, mas edição e resumo são negados por padrão", async () => {
  const lab = laboratory();
  assert.equal((await lab.handle(REQUEST({ sessionRef: "fixture-viewer" }))).status, 200);
  assert.equal((await lab.handle(PATCH(undefined, { sessionRef: "fixture-viewer" }))).status, 403);
  assert.equal((await lab.handle(REQUEST({ pathname: "/api/organizations/org-a/summary", sessionRef: "fixture-viewer" }))).status, 403);
  assert.equal(lab.calls.write, 0);
});
test("A não lê nem modifica B, nem B modifica A; repositório não é chamado", async () => {
  const lab = laboratory();
  const target = "/api/organizations/org-b/profile";
  assert.equal((await lab.handle(REQUEST({ pathname: target }))).status, 403);
  const denied = await lab.handle(PATCH(undefined, { pathname: target }));
  assert.equal(denied.status, 403); expectPrivate(denied);
  assert.equal((await lab.handle(PATCH(undefined, { sessionRef: "fixture-b" }))).status, 403);
  assert.equal(lab.calls.read, 0); assert.equal(lab.calls.write, 0);
  assert.equal(lab.profiles.get("org-b").displayName, "Empresa B");
  assert.equal(lab.profiles.get("org-a").displayName, "Empresa A");
});
test("tenant e role fornecidos extra pelo cliente não concedem autorização", async () => {
  const lab = laboratory();
  const r = await lab.handle(REQUEST({
    sessionRef: "fixture-viewer", pathname: "/api/organizations/org-b/profile",
    actorId: "actor-b", role: "owner", tenantId: "org-b",
  }));
  assert.equal(r.status, 403); assert.equal(lab.calls.read, 0);
});
test("manager autorizado muda nome de A sem alterar B nem campos internos", async () => {
  const lab = laboratory();
  const result = await lab.handle(PATCH({ displayName: "  Nova Empresa A  " }));
  assert.equal(result.status, 200);
  assert.deepEqual(result.body, { tenantId: "org-a", displayName: "Nova Empresa A" });
  assert.equal(lab.profiles.get("org-a").displayName, "Nova Empresa A");
  assert.equal(lab.profiles.get("org-a").internalNote, "CANARIO-INTERNO-A");
  assert.equal(lab.profiles.get("org-b").displayName, "Empresa B");
  assert.equal(lab.calls.commits, 1);
  expectPrivate(result);
});
test("ausência de sessão, sessão desconhecida ou revogada não gera leitura nem alteração", async () => {
  const lab = laboratory();
  for (const sessionRef of [undefined, "", null, "fixture-desconhecida", "fixture-revoked"]) {
    const read = await lab.handle(REQUEST({ sessionRef }));
    const write = await lab.handle(PATCH(undefined, { sessionRef }));
    assert.equal(read.status, 401); assert.equal(write.status, 401);
    expectPrivate(read); expectPrivate(write);
  }
  assert.equal(lab.calls.read, 0); assert.equal(lab.calls.write, 0);
});
test("papel indefinido, ambiguidades de vínculo e mecanismo não suportado negam decisões", async () => {
  const lab = laboratory();
  const session = SESSION("actor-1", [{ tenantId: "org-a", role: "unknown" }]);
  lab.sessions.set("fixture-manager", session);
  assert.equal((await lab.handle(REQUEST())).status, 403);
  session.memberships = [{ tenantId: "org-a", role: "manager" }, { tenantId: "org-a", role: "owner" }];
  assert.equal((await lab.handle(REQUEST())).status, 403);
  session.credentialKind = "unsupported";
  assert.equal((await lab.handle(REQUEST())).status, 401);
});
test("origem ausente ou diferente da configuração impede mutação cookie-auth", async () => {
  const lab = laboratory();
  for (const origin of [undefined, null, "", "null", "https://other.example.test", ORIGIN + "/"]) {
    const response = await lab.handle(PATCH(undefined, { origin }));
    assert.equal(response.status, 403);
    expectPrivate(response);
  }
  assert.equal(lab.calls.write, 0);
});
test("métodos não registrados, formato inválido e rota desconhecida não chegam ao domínio", async () => {
  const lab = laboratory();
  for (const method of ["DELETE", "POST", "HEAD", undefined, null, 1, Object.create(null)]) {
    const response = await lab.handle(REQUEST({ method }));
    assert.equal(response.status, 405); expectPrivate(response);
    assert.equal(response.headers.Allow, "GET, PATCH");
  }
  assert.equal((await lab.handle(REQUEST({ pathname: "/api/organizations/org-a/summary", method: "PATCH" }))).status, 405);
  assert.equal((await lab.handle(REQUEST({ pathname: "/api/unknown" }))).status, 404);
  assert.equal((await lab.handle(REQUEST({ pathname: "/api/organizations/org-a/profile\n" }))).status, 400);
  assert.equal((await lab.handle(null)).status, 400);
  assert.equal(lab.calls.read + lab.calls.summary + lab.calls.write, 0);
});
test("schema estrito rejeita dados ausentes, inválidos ou campos privilegiados sem efeito", async () => {
  const lab = laboratory();
  const cases = [null, {}, [], { displayName: "" }, { displayName: "   " },
    { displayName: 5 }, { displayName: "x".repeat(61) },
    { displayName: "nome\nnovo" }, { displayName: "A", role: "owner" },
    { displayName: "A", tenantId: "org-b" }, Object.create({ displayName: "herdado" })];
  for (const body of cases) {
    const response = await lab.handle(PATCH(body));
    assert.equal(response.status, 400); expectPrivate(response);
  }
  assert.equal(lab.calls.write, 0);
});
test("falha de identidade e de leitura retorna erro sanitizado, nunca dados nem mutação", async () => {
  const lab = laboratory();
  lab.switches.sessionFailure = true;
  const a = await lab.handle(PATCH()); assert.equal(a.status, 503); expectPrivate(a);
  assert.equal(lab.calls.write, 0);
  lab.switches.sessionFailure = false;
  lab.switches.readFailure = true;
  const b = await lab.handle(REQUEST()); assert.equal(b.status, 503); expectPrivate(b);
  assert.equal(lab.calls.commits, 0);
});
test("resultado de outro tenant nunca é refletido mesmo se adapter tem erro", async () => {
  const lab = laboratory(); lab.switches.mismatchedReturn = true;
  const response = await lab.handle(REQUEST());
  assert.equal(response.status, 503); expectPrivate(response);
  assert.deepEqual(response.body, { error: "UNAVAILABLE" });
});
test("revogação durante leitura impede entrega após revalidação", async () => {
  const lab = laboratory(); lab.switches.revokeDuringRead = true;
  const response = await lab.handle(REQUEST());
  assert.equal(response.status, 403); assert.equal(lab.calls.read, 1); expectPrivate(response);
});
test("contexto revogado recebe a mesma negação para resultado válido ou ausente", async () => {
  const observed = [];
  for (const missingReturn of [false, true]) {
    const lab = laboratory();
    lab.switches.revokeDuringRead = true;
    lab.switches.missingReturn = missingReturn;
    const response = await lab.handle(REQUEST());
    expectPrivate(response);
    observed.push([response.status, response.body]);
  }
  assert.deepEqual(observed, [[403, { error: "FORBIDDEN" }], [403, { error: "FORBIDDEN" }]]);
  const active = laboratory();
  active.switches.missingReturn = true;
  const missing = await active.handle(REQUEST());
  assert.equal(missing.status, 503); expectPrivate(missing);
});
test("revogação antes do efeito é revalidada no adapter de escrita, sem alteração", async () => {
  const lab = laboratory(); lab.switches.revokeAtWrite = true;
  const response = await lab.handle(PATCH());
  assert.equal(response.status, 403); assert.equal(lab.calls.write, 1);
  assert.equal(lab.calls.commits, 0); expectPrivate(response);
  assert.equal(lab.profiles.get("org-a").displayName, "Empresa A");
});
test("falha antes do commit não produz mutação e resultado desconhecido não é sucesso", async () => {
  const lab = laboratory(); lab.switches.writeFailure = true;
  const response = await lab.handle(PATCH());
  assert.equal(response.status, 503); expectPrivate(response);
  assert.deepEqual(response.body, { error: "UNAVAILABLE", outcome: "unknown" });
  assert.equal(lab.calls.commits, 0);
  assert.equal(lab.profiles.get("org-a").displayName, "Empresa A");
});
test("falha após commit é resultado indeterminado sem retry automático", async () => {
  const lab = laboratory(); lab.switches.ambiguousAfterCommit = true;
  const response = await lab.handle(PATCH());
  assert.equal(response.status, 503); expectPrivate(response);
  assert.deepEqual(response.body, { error: "UNAVAILABLE", outcome: "unknown" });
  assert.equal(lab.calls.commits, 1); assert.equal(lab.calls.write, 1);
  assert.equal(lab.profiles.get("org-a").displayName, "Nome Novo");
});
test("configuração incoerente bloqueia criação do handler, não libera origem genérica", () => {
  const repository = { readProfile() {}, readSummary() {}, updateProfile() {} };
  for (const trustedOrigin of ["*", "http://example.test", "https://example.test/path", undefined]) {
    assert.throws(() => createWebHandler({ resolveSession: () => null, repository, trustedOrigin }), TypeError);
  }
  assert.throws(() => createWebHandler({ resolveSession: null, repository, trustedOrigin: ORIGIN }), TypeError);
});
