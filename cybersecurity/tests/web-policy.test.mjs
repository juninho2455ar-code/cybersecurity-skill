import test from "node:test";
import assert from "node:assert/strict";
import { responseCacheHeaders } from "../examples/web-policy.mjs";

const PRIVATE = "private, no-store";
const PUBLIC = "public, max-age=60, s-maxage=300";
const base = () => ({
  classification: "public-static",
  method: "GET",
  status: 200,
  requiresAuthentication: false,
  personalized: false,
  containsPrivateData: false,
  requestHasAuthorization: false,
  requestHasCookie: false,
  responseSetsCookie: false,
  mutatesState: false,
});
const getPolicy = (...args) => responseCacheHeaders(...args)["Cache-Control"];
const flags = [
  "requiresAuthentication", "personalized", "containsPrivateData",
  "requestHasAuthorization", "requestHasCookie", "responseSetsCookie", "mutatesState"
];

test("recurso público explícito e resposta sem personalização permitem cache limitado", () => {
  assert.equal(getPolicy(base()), PUBLIC);
  assert.equal(getPolicy({ ...base(), method: "HEAD" }), PUBLIC);
});
test("áreas privadas, financeiras, desconhecidas e não classificadas nunca usam cache compartilhado", () => {
  for (const classification of ["tenant", "financial", "admin", "private", "", null, undefined]) {
    assert.equal(getPolicy({ ...base(), classification }), PRIVATE);
  }
});
test("todos os métodos de mudança e método ausente negam cache compartilhado", () => {
  for (const method of ["POST", "PUT", "DELETE", "PATCH", "OPTIONS", "", undefined]) {
    assert.equal(getPolicy({ ...base(), method }), PRIVATE);
  }
});
test("erro, redirecionamento, resposta parcial e status inválido permanecem privados", () => {
  for (const status of [204, 206, 302, 401, 403, 404, 429, 500, "200", undefined]) {
    assert.equal(getPolicy({ ...base(), status }), PRIVATE);
  }
});
test("cada indicador é negado se presente, desconhecido, incorreto ou ausente", () => {
  for (const flag of flags) {
    for (const value of [true, null, undefined, 0, "false"]) {
      assert.equal(getPolicy({ ...base(), [flag]: value }), PRIVATE);
    }
    const metadata = base();
    delete metadata[flag];
    assert.equal(getPolicy(metadata), PRIVATE);
  }
});
test("somente uma das 128 combinações booleanas admite cache compartilhado", () => {
  let allowed = 0;
  for (let mask = 0; mask < 128; mask++) {
    const metadata = base();
    flags.forEach((flag, i) => { metadata[flag] = Boolean(mask & (1 << i)); });
    if (getPolicy(metadata) === PUBLIC) {
      allowed++;
      assert.equal(mask, 0);
    }
  }
  assert.equal(allowed, 1);
});
test("sem metadados completos, política falha fechada", () => {
  for (const metadata of [null, undefined, "", false, 42, [], {}, Object.create(base())]) {
    assert.equal(getPolicy(metadata), PRIVATE);
  }
});
test("metadados nunca são refletidos em cabeçalhos; retornos não alteram política global", () => {
  const result = responseCacheHeaders({ ...base(), extra: "dado-ficticio" });
  assert.deepEqual(result, { "Cache-Control": PUBLIC });
  result["Cache-Control"] = "outro";
  assert.equal(getPolicy(base()), PUBLIC);
});
