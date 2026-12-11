import test from "node:test";
import assert from "node:assert/strict";
import worker, { runTick } from "../src/index.js";

const env = {
  DEMO_API_URL: "https://cop-grid-ai-demo.onrender.com",
  DEMO_WORKER_TOKEN: "x".repeat(48),
};

test("envía un tick autenticado al endpoint DEMO y valida la respuesta", async () => {
  let request;
  const result = await runTick(env, async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({ modo: "DEMO", operaciones_reales: false }), { status: 200 });
  });
  assert.equal(request.url, "https://cop-grid-ai-demo.onrender.com/background/tick");
  assert.equal(request.options.method, "POST");
  assert.equal(request.options.headers.Authorization, `Bearer ${env.DEMO_WORKER_TOKEN}`);
  assert.equal(result.modo, "DEMO");
});

test("rechaza destinos distintos del servicio Render autorizado", async () => {
  await assert.rejects(
    () => runTick({ ...env, DEMO_API_URL: "https://evil.example" }, async () => {
      throw new Error("No debe realizarse la llamada");
    }),
    /no coincide/,
  );
});

test("rechaza respuestas que no confirman DEMO sin operaciones reales", async () => {
  await assert.rejects(
    () => runTick(env, async () => new Response(JSON.stringify({
      modo: "REAL",
      operaciones_reales: true,
    }), { status: 200 })),
    /no confirmó el modo DEMO/,
  );
});

test("el endpoint de estado no revela el secreto", async () => {
  const response = await worker.fetch(new Request("https://worker.example/"), env);
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.configurado, true);
  assert.equal(body.modo, "DEMO");
  assert.equal(body.operaciones_reales, false);
  assert.equal(JSON.stringify(body).includes(env.DEMO_WORKER_TOKEN), false);
});
