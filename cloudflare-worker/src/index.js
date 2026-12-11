const API_URL = "https://cop-grid-ai-demo.onrender.com";
const EXPECTED_HOST = "cop-grid-ai-demo.onrender.com";

function getEndpoint(env) {
  const url = new URL(env.DEMO_API_URL || API_URL);
  if (url.protocol !== "https:" || url.hostname !== EXPECTED_HOST || url.pathname !== "/" || url.search || url.hash) {
    throw new Error("DEMO_API_URL no coincide con el servicio DEMO autorizado");
  }
  if (!env.DEMO_WORKER_TOKEN || env.DEMO_WORKER_TOKEN.length < 32) {
    throw new Error("Falta DEMO_WORKER_TOKEN o es demasiado corto");
  }
  return url.origin + "/background/tick";
}

export async function runTick(env, fetchImpl = fetch) {
  const endpoint = getEndpoint(env);
  const response = await fetchImpl(endpoint, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.DEMO_WORKER_TOKEN}`,
      "Content-Type": "application/json",
    },
    body: "{}",
    redirect: "error",
    signal: AbortSignal.timeout(25000),
  });

  if (!response.ok) {
    throw new Error(`El servidor DEMO respondió HTTP ${response.status}`);
  }

  const data = await response.json();
  if (data?.modo !== "DEMO" || data?.operaciones_reales !== false) {
    throw new Error("El servidor no confirmó el modo DEMO seguro");
  }
  return data;
}

async function runScheduled(env) {
  try {
    const result = await runTick(env);
    console.log(
      "Ciclo DEMO confirmado",
      JSON.stringify({
        modo: result.modo,
        operaciones_reales: result.operaciones_reales,
        timestamp: new Date().toISOString(),
      }),
    );
  } catch (error) {
    // Nunca registrar cabeceras, token, cuerpo completo ni datos de cartera.
    console.error("No se pudo completar el ciclo DEMO:", error?.message || "error desconocido");
  }
}

export default {
  async scheduled(_controller, env, ctx) {
    ctx.waitUntil(runScheduled(env));
  },

  async fetch(_request, env) {
    const configured =
      typeof env.DEMO_WORKER_TOKEN === "string" &&
      env.DEMO_WORKER_TOKEN.length >= 32;
    return new Response(
      JSON.stringify({
        servicio: "COP GRID AI Cloudflare Worker",
        configurado: configured,
        intervalo: "1 minuto",
        modo: "DEMO",
        operaciones_reales: false,
      }),
      {
        status: configured ? 200 : 503,
        headers: { "Content-Type": "application/json; charset=utf-8" },
      },
    );
  },
};
