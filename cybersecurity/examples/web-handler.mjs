// cybersecurity Node.js >=22: laboratório de fronteira web, sem servidor/rede.
// A identidade vem de adapter confiável. Nenhum token/cookie é autenticado
// aqui. São implementadas decisões condicionadas ao contrato desse adapter.
import { responseCacheHeaders } from "./web-policy.mjs";

const ROUTE = /^\/api\/organizations\/([a-z0-9][a-z0-9-]{0,31})\/(profile|summary)$/u;
const IDENTIFIER = /^[a-z0-9][a-z0-9-]{0,31}$/u;
const ROLE_ACTIONS = new Map([
  ["viewer", new Set(["profile.read"])],
  ["manager", new Set(["profile.read", "profile.update"])],
  ["auditor", new Set(["summary.read"])],
  ["owner", new Set(["profile.read", "profile.update", "summary.read"])],
]);
const ACTIONS = new Map([
  ["profile:GET", "profile.read"],
  ["profile:PATCH", "profile.update"],
  ["summary:GET", "summary.read"],
]);

const privateHeaders = () => ({
  "Content-Type": "application/json",
  ...responseCacheHeaders({ classification: "private" }),
});
const reply = (status, body, extra = {}) => ({
  status,
  headers: { ...privateHeaders(), ...extra },
  body,
});
const denied = () => reply(403, { error: "FORBIDDEN" });
const unavailable = (effectUnknown = false) => reply(503, effectUnknown
  ? { error: "UNAVAILABLE", outcome: "unknown" }
  : { error: "UNAVAILABLE" });

const isRecord = (v) => {
  if (!v || typeof v !== "object" || Array.isArray(v)) return false;
  const proto = Object.getPrototypeOf(v);
  return proto === Object.prototype || proto === null;
};

function isIdentifier(value) {
  return typeof value === "string" && IDENTIFIER.exec(value)?.[0] === value;
}

// Somente para objetos do adapter confiável, não claims declarados pelo cliente.
export function authorized(session, tenantId, action) {
  if (!isRecord(session) || session.active !== true || session.credentialKind !== "cookie" ||
      !isIdentifier(session.actorId) || !isIdentifier(tenantId) ||
      !Array.isArray(session.memberships)) return false;
  const matching = session.memberships.filter((m) => isRecord(m) && m.tenantId === tenantId);
  if (matching.length !== 1) return false;
  return ROLE_ACTIONS.get(matching[0].role)?.has(action) === true;
}

function normalizedDisplayName(value) {
  if (typeof value !== "string" || Buffer.byteLength(value, "utf8") > 256 ||
      /[\u0000-\u001f\u007f]/u.test(value)) return null;
  const normalized = value.trim();
  return normalized.length > 0 && Array.from(normalized).length <= 60 ? normalized : null;
}

function parsePatch(body) {
  // O adapter HTTP real já deve limitar tamanho antes do parse e lidar com
  // JSON duplicado/Content-Type. Neste exemplo só recebemos objetos parseados.
  if (!isRecord(body) || Object.keys(body).length !== 1 || !Object.hasOwn(body, "displayName")) {
    return null;
  }
  return normalizedDisplayName(body.displayName);
}

function projectProfile(profile, tenantId) {
  if (!isRecord(profile) || profile.tenantId !== tenantId) return null;
  const name = normalizedDisplayName(profile.displayName);
  if (name === null) return null;
  return { tenantId, displayName: name };
}

function projectSummary(summary, tenantId) {
  if (!isRecord(summary) || summary.tenantId !== tenantId ||
      !Number.isSafeInteger(summary.documentCount) || summary.documentCount < 0) return null;
  return { tenantId, documentCount: summary.documentCount };
}

/**
 * resolveSession(ref) -> sessão validada ou null, consulta autoridade atual.
 * repository.readProfile/readSummary({tenantId, actorId}) -> projeção local.
 * repository.updateProfile({tenantId, actorId, sessionRef, displayName}) ->
 *  "updated" | "denied". Adapter deve confirmar autorização atual no ponto de
 *  efeito (transação/lock apropriado) e jamais devolver "updated" antes do commit.
 * Erro no mutador significa resultado possivelmente indeterminado.
 */
export function createWebHandler({ resolveSession, repository, trustedOrigin }) {
  if (typeof resolveSession !== "function" || !repository ||
      ["readProfile", "readSummary", "updateProfile"].some((k) => typeof repository[k] !== "function")) {
    throw new TypeError("invalid_server_adapter");
  }
  let canonical;
  try { canonical = new URL(trustedOrigin); } catch { throw new TypeError("invalid_trusted_origin"); }
  if (canonical.protocol !== "https:" || canonical.origin !== trustedOrigin ||
      canonical.username || canonical.password) throw new TypeError("invalid_trusted_origin");

  return async function handle(request) {
    if (!isRecord(request) || typeof request.pathname !== "string" ||
        request.pathname.length > 96 || /[\r\n]/u.test(request.pathname)) {
      return reply(400, { error: "INVALID_REQUEST" });
    }
    const match = ROUTE.exec(request.pathname);
    if (!match || match[0] !== request.pathname) return reply(404, { error: "NOT_FOUND" });
    const [, tenantId, resource] = match;
    const action = typeof request.method === "string" ? ACTIONS.get(resource + ":" + request.method) : undefined;
    if (!action) return reply(405, { error: "METHOD_NOT_ALLOWED" }, {
      Allow: resource === "profile" ? "GET, PATCH" : "GET",
    });
    if (typeof request.sessionRef !== "string" || !request.sessionRef ||
        request.sessionRef.length > 256) return reply(401, { error: "AUTH_REQUIRED" });

    let session;
    try {
      session = await resolveSession(request.sessionRef);
    } catch {
      return unavailable();
    }
    if (!isRecord(session) || session.active !== true ||
        session.credentialKind !== "cookie" || !isIdentifier(session.actorId)) {
      return reply(401, { error: "AUTH_REQUIRED" });
    }
    if (!authorized(session, tenantId, action)) return denied();
    const actorId = session.actorId;

    if (action === "profile.update") {
      // Comparação exata com origem configurada pelo servidor. Complemento de
      // CSRF para esta rota cookie-auth, não implementação geral de CSRF.
      if (request.origin !== trustedOrigin) return denied();
      const displayName = parsePatch(request.body);
      if (displayName === null) return reply(400, { error: "INVALID_INPUT" });
      try {
        const result = await repository.updateProfile({
          tenantId, actorId, sessionRef: request.sessionRef, displayName,
        });
        if (result === "denied") return denied();
        if (result !== "updated") return unavailable(true);
        return reply(200, { tenantId, displayName });
      } catch {
        // Não presumir rollback nem repetir a escrita automaticamente.
        return unavailable(true);
      }
    }
    try {
      const record = action === "profile.read"
        ? await repository.readProfile({ tenantId, actorId })
        : await repository.readSummary({ tenantId, actorId });
      // Revalidar antes de classificar o retorno da leitura. Um contexto
      // revogado não deve receber distinção entre resultado válido/ausente.
      const current = await resolveSession(request.sessionRef);
      if (!authorized(current, tenantId, action) || current.actorId !== actorId) return denied();
      const result = action === "profile.read"
        ? projectProfile(record, tenantId)
        : projectSummary(record, tenantId);
      if (result === null) return unavailable();
      return reply(200, result);
    } catch {
      return unavailable();
    }
  };
}
