// cybersecurity: política conservadora de cache HTTP, offline, Node.js >= 22.
// Exemplo pedagógico: decisões tomadas em adapter de servidor; NÃO é
// autenticação, autorização, inspeção de payload ou configuração de CDN.
// Nunca derive estes metadados de parâmetros/cabeçalhos fornecidos pelo cliente.
const PRIVATE = Object.freeze({
  "Cache-Control": "private, no-store",
});

const PUBLIC = Object.freeze({
  "Cache-Control": "public, max-age=60, s-maxage=300",
});

const PUBLIC_FALSE_FLAGS = Object.freeze([
  "requiresAuthentication",
  "personalized",
  "containsPrivateData",
  "requestHasAuthorization",
  "requestHasCookie",
  "responseSetsCookie",
  "mutatesState",
]);

// Somente rotas expressamente classificadas pelo dono como públicas e
// independentes do usuário podem ter cache compartilhado. Uma classificação
// incompleta é um estado privado, não um erro permissivo.
export function responseCacheHeaders(metadata) {
  if (!metadata || typeof metadata !== "object" || Array.isArray(metadata)) {
    return { ...PRIVATE };
  }
  const own = (key) => Object.hasOwn(metadata, key);
  const validPublic =
    own("classification") && metadata.classification === "public-static"
    && own("method") && ["GET", "HEAD"].includes(metadata.method)
    && own("status") && metadata.status === 200
    && PUBLIC_FALSE_FLAGS.every((key) => own(key) && metadata[key] === false);
  return { ...(validPublic ? PUBLIC : PRIVATE) };
}
