DEMO_HTML = r"""
<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101827">
<title>COP GRID AI — DEMO</title>
<style>
:root{font-family:system-ui,-apple-system,Segoe UI,sans-serif;color:#172033;background:#f3f5f8}
*{box-sizing:border-box}body{margin:0;padding:20px}.wrap{max-width:760px;margin:0 auto}
header{background:#101827;color:#fff;border-radius:18px;padding:22px;margin-bottom:16px}
h1{font-size:25px;margin:0 0 6px}header p{margin:0;color:#cbd5e1}
.notice{background:#fff4d6;border:1px solid #f0d58b;border-radius:12px;padding:12px;margin:14px 0;font-size:14px}
.card{background:white;border:1px solid #e2e8f0;border-radius:16px;padding:18px;margin:14px 0}
label{display:block;font-weight:650;font-size:14px;margin:12px 0 6px}
input{width:100%;padding:13px;border:1px solid #cbd5e1;border-radius:10px;font-size:16px}
.buttons{display:grid;grid-template-columns:1fr;gap:9px;margin-top:16px}
button{border:0;border-radius:10px;padding:14px;font-size:15px;font-weight:700;background:#1d4ed8;color:white}
button.secondary{background:#334155}button:disabled{opacity:.55}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1220;color:#dbeafe;padding:15px;border-radius:12px;min-height:90px;font-size:12px}
.small{font-size:13px;color:#64748b}.status{font-weight:700}
@media(min-width:560px){.buttons{grid-template-columns:repeat(3,1fr)}}
</style>
</head>
<body>
<div class="wrap">
<header><h1>COP GRID AI</h1><p>Panel de simulación adaptativa · versión DEMO</p></header>
<div class="notice"><strong>Solo dinero virtual.</strong> Esta aplicación consulta datos públicos y simula operaciones. No envía órdenes a Binance ni necesita claves API.</div>
<section class="card">
<h2>Tu cartera de prueba</h2>
<label for="cop">Saldo inicial en COP</label>
<input id="cop" type="number" min="0" step="any" value="500000">
<label for="usdt">Valor inicial de USDT en COP</label>
<input id="usdt" type="number" min="0" step="any" value="500000">
<label for="session">Identificador de tu sesión DEMO</label>
<input id="session" type="text" maxlength="80" autocomplete="off">
<p class="small">Este identificador mantiene tu saldo e historial entre simulaciones. No lo compartas. Para comenzar desde cero, genera una sesión nueva.</p>
<div class="buttons">
<button id="analyze" class="secondary">Analizar mercado</button>
<button id="simulate">Simular estrategia</button>
<button id="grid" class="secondary">Simular GRID</button>
</div>
<p class="small status" id="status" aria-live="polite">Listo para probar.</p>
</section>
<section class="card">
<h2>Resultado</h2>
<pre id="result">Los resultados aparecerán aquí.</pre>
<p class="small"><a href="/docs">Abrir documentación de la API</a> · <a href="/salud">Estado del servicio</a></p>
</section>
</div>
<script>
(() => {
 const $ = (id) => document.getElementById(id);
 const STORAGE_KEY = "cop-grid-ai-demo-session-v1";
 const newSession = () => "demo-" + (crypto.randomUUID ? crypto.randomUUID() : Date.now()+"-"+Math.random().toString(16).slice(2));
 const savedSession = localStorage.getItem(STORAGE_KEY);
 if (savedSession && savedSession.length <= 80) $("session").value = savedSession;
 else {
   $("session").value = newSession();
   localStorage.setItem(STORAGE_KEY, $("session").value);
 }
 const setStatus = (value) => $("status").textContent = value;
 async function verificarSesion() {
   const id = $("session").value.trim();
   if (!id) return;
   try {
     const response = await fetch("/sesion/" + encodeURIComponent(id) + "/estado");
     const data = await response.json();
     if (response.ok && data.existe) setStatus("Sesión anterior recuperada desde " + data.persistencia + ".");
     else if (response.ok) setStatus("Sesión nueva: se guardará al realizar la primera simulación.");
     else setStatus("No se pudo comprobar la sesión. Puedes continuar en DEMO.");
   } catch (_) {
     setStatus("Sin conexión para comprobar la sesión. El identificador quedó guardado en este dispositivo.");
   }
 }
 $("session").addEventListener("change", () => {
   localStorage.setItem(STORAGE_KEY, $("session").value.trim());
   verificarSesion();
 });
 const show = (value) => $("result").textContent = JSON.stringify(value,null,2);
 async function request(path, body) {
   for (const id of ["analyze","simulate","grid"]) $(id).disabled = true;
   localStorage.setItem(STORAGE_KEY, $("session").value.trim());
   setStatus("Consultando datos y ejecutando la simulación...");
   try {
     const response = await fetch(path, body ? {
       method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)
     } : {});
     const data = await response.json();
     show(data);
     setStatus(response.ok ? "Operación DEMO completada." : "No se pudo completar. Revisa el resultado.");
   } catch (error) {
     show({error:"No se pudo conectar con el servidor. Intenta de nuevo."});
     setStatus("Error de conexión.");
   } finally {
     for (const id of ["analyze","simulate","grid"]) $(id).disabled = false;
   }
 }
 function payload() {
   const cop = $("cop").value, usdt = $("usdt").value, sesion_id = $("session").value.trim();
   if (!cop || !usdt || !sesion_id || Number(cop)<0 || Number(usdt)<0 || (Number(cop)===0 && Number(usdt)===0)) {
     setStatus("Revisa los saldos y el identificador de sesión."); return null;
   }
   return {cop,usdt_valor_cop:usdt,sesion_id};
 }
 $("analyze").addEventListener("click", () => request("/analisis"));
 $("simulate").addEventListener("click", () => {const p=payload();if(p)request("/simular",p);});
 $("grid").addEventListener("click", () => {const p=payload();if(p)request("/simular/grid",p);});
 const session = $("session");
 const regenerate = document.createElement("button");
 regenerate.type="button";regenerate.className="secondary";regenerate.textContent="Crear sesión nueva";
 regenerate.addEventListener("click",()=>{session.value=newSession();localStorage.setItem(STORAGE_KEY,session.value);setStatus("Sesión nueva creada; comenzará con los saldos indicados.");});
 $("session").insertAdjacentElement("afterend",regenerate);
 verificarSesion();
})();
</script>
</body>
</html>
"""
