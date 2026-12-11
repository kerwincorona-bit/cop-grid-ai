DEMO_HTML = r"""
<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0b1220"><title>COP GRID AI · Panel DEMO</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script><script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.2/dist/lightweight-charts.standalone.production.js"></script>
<style>
:root{font-family:system-ui,-apple-system,Segoe UI,sans-serif;color:#e5e7eb;background:#080f1d}
*{box-sizing:border-box}body{margin:0;padding:14px}.wrap{max-width:1100px;margin:auto}
header{background:#111c30;border:1px solid #26364f;border-radius:16px;padding:18px;margin-bottom:12px}
h1{margin:0;font-size:24px}header p,.muted{color:#9caec7;margin:5px 0}
.pill{display:inline-block;background:#14532d;color:#bbf7d0;border-radius:20px;padding:5px 10px;font-size:12px;font-weight:700}
.notice{background:#302510;color:#fde68a;border:1px solid #71551c;padding:11px;border-radius:12px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.card{background:#111c30;border:1px solid #26364f;border-radius:14px;padding:14px;margin:10px 0;min-width:0}
.kpi{font-size:22px;font-weight:750;margin-top:6px;overflow-wrap:anywhere}.label{font-size:12px;color:#9caec7}
input{width:100%;background:#0b1424;color:#fff;border:1px solid #34445d;border-radius:9px;padding:11px;font-size:15px}
label{display:block;margin:10px 0 5px;font-size:13px;color:#cbd5e1}
button{border:0;border-radius:9px;padding:12px;background:#2563eb;color:white;font-weight:700}\nbutton.refresh-success{background:#15803d!important;color:#fff}\nbutton.refresh-error{background:#b91c1c!important;color:#fff}
button.alt{background:#334155}
button#refresh.refresh-success{background:#15803d!important;color:#fff}
button#refresh.refresh-error{background:#b91c1c!important;color:#fff}.buttons{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.chartbox{height:440px;position:relative}.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:9px;border-bottom:1px solid #26364f;white-space:nowrap}th{color:#9caec7}
pre{white-space:pre-wrap;overflow-wrap:anywhere;color:#cbd5e1;background:#080f1d;padding:10px;border-radius:8px;font-size:11px}
.good{color:#86efac}.warn{color:#fcd34d}.bad{color:#fca5a5}
@media(min-width:700px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}.layout{display:grid;grid-template-columns:2fr 1fr;gap:10px}}

/* Rediseño móvil compacto: panel claro de leer y con menos desplazamiento */
body{padding:8px}
.wrap{max-width:1180px}
header{padding:12px 14px;border-radius:12px;margin-bottom:8px}
h1{font-size:20px;letter-spacing:.2px}
header p,.muted{font-size:12px;line-height:1.35}
.pill{padding:4px 8px;font-size:10px}
.notice{padding:8px 10px;margin:8px 0;font-size:12px;line-height:1.4}
.card{padding:10px;border-radius:11px;margin:7px 0}
h2{font-size:16px;margin:3px 0 8px}
h3{font-size:13px;margin:4px 0}
.grid{gap:7px}
.kpi{font-size:19px;margin-top:3px}
.label{font-size:11px}
input{padding:9px;font-size:14px}
label{font-size:12px;margin:7px 0 4px}
button{padding:9px 11px;font-size:12px;border-radius:8px}
.buttons{gap:6px;margin-top:8px}
.chartbox{height:280px}
#marketChart{height:280px!important}
th,td{padding:7px;font-size:11px}
@media(max-width:699px){
 body{padding:6px}
 header>div{align-items:flex-start!important}
 header .pill{white-space:nowrap}
 .grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .card{padding:9px}
 .layout{display:block}
 #marketChart{height:245px!important}
 .chartbox{height:245px}
 #timeframes button{flex:1 1 18%;padding:8px 5px}
 .buttons button{flex:1 1 auto}
 #cop,#usdt{font-size:16px}
 #session,#worker-token{font-size:12px}
 .scroll{max-width:100%}
}
@media(min-width:700px){
 .chartbox{height:320px}
 #marketChart{height:320px!important}
}
</style></head>
<body><div class="wrap">
<header><div style="display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap"><div><h1>COP GRID AI</h1><p>Mercado · estrategia adaptativa · simulador</p></div><span class="pill">● SOLO DEMO · SIN ÓRDENES REALES</span></div></header>
<div class="notice">Capital virtual. Los precios y velas proceden de datos públicos de Binance. No envía órdenes a Binance: las compras y ventas que aparecen aquí son simulaciones, no órdenes enviadas al mercado.</div>
<section class="card"><h2>Sesión de prueba</h2>
<div class="grid"><div><label>Saldo inicial COP</label><input id="cop" type="number" value="500000" min="0"></div><div><label>Valor inicial USDT en COP</label><input id="usdt" type="number" value="500000" min="0"></div><div style="grid-column:1/-1"><label>Identificador de sesión DEMO</label><input id="session" maxlength="80"></div><div style="grid-column:1/-1"><label>Token de acceso del trabajador (solo si está configurado)</label><input id="worker-token" type="password" autocomplete="off" placeholder="Pega aquí el token configurado en Render"></div></div>
<div class="buttons"><button id="analyze" class="alt">Analizar mercado</button><button id="simulate">Simular estrategia</button><button id="grid" class="alt">Simular GRID</button><button id="refresh" class="alt">Actualizar panel</button></div><p id="status" class="muted">Conectando al mercado…</p><div class="card" style="margin-top:12px;background:#0b1424"><div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap"><div><strong>Estrategia adaptativa automática DEMO</strong><p id="auto-state" class="muted">Preparando simulación automática…</p></div><button id="auto-toggle" class="alt" type="button">Pausar automático</button></div><p id="auto-last" class="muted">El trabajador del servidor intenta ejecutar un ciclo DEMO aproximadamente cada 5 minutos, aunque GitHub puede retrasarlo.</p></div></section>
<div class="grid">
<div class="card"><div class="label">USDTCOP · último precio</div><div id="price" class="kpi">—</div><div id="market-time" class="muted">Esperando datos</div></div>
<div class="card"><div class="label">Régimen detectado</div><div id="regime" class="kpi">—</div><div id="action" class="muted">Sin análisis reciente</div></div>
<div class="card"><div class="label">Saldo COP</div><div id="balance-cop" class="kpi">—</div><div class="muted">Cartera virtual</div></div>
<div class="card"><div class="label">Saldo USDT</div><div id="balance-usdt" class="kpi">—</div><div class="muted">Cartera virtual</div></div>
</div>
<div class="layout">
<div>
<section class="card"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap"><h2>Mercado USDTCOP</h2><span class="pill">DATOS PÚBLICOS</span></div><p class="muted">Selecciona el marco temporal. 5s agrupa operaciones públicas reales cada cinco segundos; las órdenes DEMO se evalúan con el precio actual.</p><div class="buttons" id="timeframes"><button data-interval="5s">5s</button><button class="alt" data-interval="1m">1m</button><button class="alt" data-interval="5m">5m</button><button class="alt" data-interval="15m">15m</button><button data-interval="1h">1h</button><button class="alt" data-interval="4h">4h</button><button class="alt" data-interval="1d">1D</button></div><div class="grid" style="margin-top:10px"><div><div class="label">Máximo del periodo</div><strong id="market-high">—</strong></div><div><div class="label">Mínimo del periodo</div><strong id="market-low">—</strong></div><div><div class="label">Volumen base</div><strong id="market-volume">—</strong></div><div><div class="label">Velas visibles</div><strong id="market-count">—</strong></div></div><div class="chartbox" id="marketChart" style="margin-top:12px"></div></section>
<section class="card"><h2>Libro de órdenes USDTCOP</h2><p class="muted">Profundidad pública de Binance · solo lectura · no son órdenes de COP GRID AI</p><div class="grid"><div><h3 class="good">Compras (BID)</h3><div class="scroll"><table><thead><tr><th>Precio COP</th><th>Cantidad USDT</th></tr></thead><tbody id="bids"><tr><td colspan="2">Cargando…</td></tr></tbody></table></div></div><div><h3 class="bad">Ventas (ASK)</h3><div class="scroll"><table><thead><tr><th>Precio COP</th><th>Cantidad USDT</th></tr></thead><tbody id="asks"><tr><td colspan="2">Cargando…</td></tr></tbody></table></div></div></div><p id="book-time" class="muted">Esperando profundidad…</p></section>
<section class="card"><h2>Historial de operaciones simuladas</h2><div class="scroll"><table><thead><tr><th>Fecha UTC</th><th>Régimen</th><th>Tipo</th><th>Precio</th><th>COP utilizados</th><th>USDT</th><th>Comisión COP</th><th>Ganancia neta COP</th><th>Rentabilidad</th></tr></thead><tbody id="orders"><tr><td colspan="9">Todavía no hay operaciones registradas.</td></tr></tbody></table></div></section>
</div>
<div>
<section class="card"><h2>Distribución de cartera</h2><div class="chartbox" style="height:210px"><canvas id="portfolioChart"></canvas></div><p id="total" class="kpi">—</p><p class="muted">Valor total estimado en COP</p></section>
<section class="card"><h2>Estado de la prueba</h2><p id="session-state" class="muted">Comprobando sesión…</p><p id="last-result" class="muted">Sin simulaciones en esta carga.</p><p id="pending-state" class="muted">El gráfico muestra únicamente órdenes GRID pendientes. Las ejecutadas pasan al historial.</p></section>
<section class="card"><h2>Diagnóstico de niveles GRID</h2><p id="grid-diagnostic" class="muted">Pulsa “Simular GRID” para consultar los niveles calculados.</p><div class="grid"><div><div class="label">Precio de referencia</div><strong id="grid-price">—</strong></div><div><div class="label">Límite inferior</div><strong id="grid-lower">—</strong></div><div><div class="label">Nivel de compra</div><strong id="grid-buy">—</strong></div><div><div class="label">Nivel de venta</div><strong id="grid-sell">—</strong></div><div><div class="label">Límite superior</div><strong id="grid-upper">—</strong></div><div><div class="label">Distancia a compra</div><strong id="grid-buy-distance">—</strong></div><div><div class="label">Distancia a venta</div><strong id="grid-sell-distance">—</strong></div><div><div class="label">Velas analizadas</div><strong id="grid-candles">—</strong></div></div><p class="muted" id="grid-reason">Los niveles se calculan con velas horarias cerradas.</p></section>
</div></div>

<p class="muted">API: <a href="/docs" style="color:#93c5fd">documentación</a> · <a href="/salud" style="color:#93c5fd">salud</a></p>
</div>
<script>
(() => {
const $=id=>document.getElementById(id), KEY="cop-grid-ai-demo-session-v1", TOKEN_KEY="cop-grid-ai-worker-token-v1";
const newId=()=>"demo-"+(crypto.randomUUID?crypto.randomUUID():"xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g,c=>{const r=crypto.getRandomValues(new Uint8Array(1))[0]%16;return(c==="x"?r:(r&3|8)).toString(16)}));
$("session").value=localStorage.getItem(KEY)||newId();localStorage.setItem(KEY,$("session").value);
try{$("worker-token").value=localStorage.getItem(TOKEN_KEY)||"";}catch(e){}
$("worker-token").addEventListener("input",()=>{try{const token=$("worker-token").value.trim();if(token)localStorage.setItem(TOKEN_KEY,token);else localStorage.removeItem(TOKEN_KEY);}catch(e){}});
let marketChart=null,candleSeries=null,marketPriceLine=null,pendingPriceLines=[],marketHasInitialData=false,portfolioChart=null,lastPortfolio=null,lastAnalysis=null,marketInterval="5s";
let autoEnabled=false,autoTimer=null,marketTimer=null,runBusy=false,autoStarted=false,marketBusy=false,bookBusy=false;
let backgroundConfigured=false;
async function backgroundStatus(){
 try{
  const token=$("worker-token").value.trim();
  const d=await get("/background/status",token?{headers:{Authorization:"Bearer "+token}}:undefined);
  backgroundConfigured=!!d.configurado;
  if(!backgroundConfigured)return;
  $("auto-toggle").disabled=true;
  $("auto-toggle").textContent="Automático en servidor";
  $("simulate").disabled=true;
  $("grid").disabled=true;
  $("session").disabled=true;
  if(!d.autorizado){
   $("session-state").textContent="Trabajador configurado. Introduce el token de acceso para sincronizar la sesión y consultar el saldo e historial.";
   $("auto-state").textContent="El trabajador está protegido; falta autenticar el panel.";
   return;
  }
  if(d.sesion_id && $("session").value.trim()!==d.sesion_id){
   $("session").value=d.sesion_id;
   localStorage.setItem(KEY,d.sesion_id);
  }
  $("session-state").textContent="Sesión del trabajador sincronizada · "+(d.persistencia||"persistencia pendiente")+".";
  if(d.existe){
   const price=Number(($("price").textContent||"").replace(/[^0-9,.-]/g,"").replace(/\./g,"").replace(",", "."))||0;
   drawPortfolio(d.portafolio,price);
   const tick=d.ultimo_ciclo_utc?Date.parse(d.ultimo_ciclo_utc):0;
   const reciente=tick>0&&(Date.now()-tick)<360000;
   if(!autoEnabled)$("auto-state").textContent=reciente?"Trabajador del servidor activo · último ciclo confirmado hace menos de 6 minutos.":"Sesión del servidor disponible; no se ha confirmado un ciclo reciente del trabajador.";
   $("auto-last").textContent="Historial del servidor: "+(d.historial_total||0)+" operaciones · Persistencia: "+(d.persistencia||"pendiente")+".";
  }else if(!autoEnabled){
   $("auto-state").textContent="Trabajador del servidor configurado; esperando su primer ciclo DEMO.";
  }
 }catch(e){backgroundConfigured=false;}
}
let pendingOrders=[],pendingFetchedAt=0;
const money=v=>Number(v||0).toLocaleString("es-CO",{maximumFractionDigits:2});
const show=()=>{};
async function get(url,opts){const r=await fetch(url,opts);const d=await r.json();if(!r.ok)throw Error(d.detail||"Error de servidor");return d;}
function drawPortfolio(p,price){
 if(!p)return;lastPortfolio=p;
 const cop=Number(p.cop||0),usdt=Number(p.usdt||0),usdtCop=usdt*Number(price||0);
 $("balance-cop").textContent=money(cop)+" COP";$("balance-usdt").textContent=money(usdt)+" USDT";
 $("total").textContent=money(cop+usdtCop)+" COP";
 if(portfolioChart)portfolioChart.destroy();
 portfolioChart=new Chart($("portfolioChart"),{type:"doughnut",data:{labels:["COP","USDT (valor COP)"],datasets:[{data:[cop,usdtCop]}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{labels:{color:"#dbeafe"}}}}});
 const rows=(p.historial||[]).slice().reverse();
 $("orders").innerHTML=rows.length?rows.map(o=>{
  const tipo=String(o.tipo||"OPERACIÓN");
  const esCompra=tipo.includes("COMPRA");
  const color=esCompra?"#22c55e":"#ef4444";
  const ganancia=o.ganancia_neta_cop;
  const rentabilidad=o.rentabilidad_pct;
  const resultado=ganancia===undefined||ganancia===null?"No calculable":money(ganancia)+" COP";
  const claseResultado=ganancia===undefined||ganancia===null?"muted":(Number(ganancia)>=0?"good":"bad");
  const porcentaje=rentabilidad===undefined||rentabilidad===null?"—":Number(rentabilidad).toFixed(2)+"%";
  return '<tr><td>'+(o.fecha_utc||"—")+'</td><td>'+(o.regimen||"—")+'</td><td style="color:'+color+';font-weight:800">'+tipo+'</td><td>'+money(o.precio)+'</td><td>'+money(o.cop_utilizados||o.cop_recibidos||0)+'</td><td>'+money(o.usdt_recibidos||o.usdt_utilizados||0)+'</td><td>'+money(o.comision_cop||0)+' COP ('+String(Number(o.comision||0)*100)+'%)</td><td class="'+claseResultado+'">'+resultado+'</td><td class="'+claseResultado+'">'+porcentaje+'</td></tr>';
 }).join(""):'<tr><td colspan="9">No hay operaciones ejecutadas todavía. Una decisión ESPERAR o SIN_NIVEL_ACTIVADO es válida y no crea una orden.</td></tr>';
}
async function refreshAnalysis(){
 try{
  const d=await get("/analisis");
  const a=d.analisis||d.resultado?.analisis;
  const dec=d.decision||d.resultado?.decision;
  if(a){
   lastAnalysis=a;
   $("regime").textContent=a.regimen||a.regimen_detectado||"Sin clasificar";
   $("action").textContent=(dec?.accion||"Análisis actualizado")+(dec?.explicacion?" · "+dec.explicacion:"");
   $("action").dataset.updatedAt=new Date().toISOString();
  }else{
   $("regime").textContent="Sin datos";
   $("action").textContent="La API respondió sin datos de análisis.";
  }
 }catch(e){
  $("action").textContent="No se pudo actualizar el análisis: "+e.message;
 }
}
async function market(){
 if(marketBusy)return;
 marketBusy=true;
 try{const d=marketInterval==="5s"?await get("/mercado/velas/5s?segundos=60"):await get("/mercado/grafica?intervalo="+encodeURIComponent(marketInterval));$("price").textContent=money(d.precio_actual)+" COP";$("market-time").textContent="Datos públicos · "+marketInterval+" · "+new Date().toLocaleTimeString("es-CO");
 const highs=d.velas.map(x=>Number(x.high)),lows=d.velas.map(x=>Number(x.low));$("market-high").textContent=highs.length?money(Math.max(...highs)):"—";$("market-low").textContent=lows.length?money(Math.min(...lows)):"—";$("market-volume").textContent=money(d.velas.reduce((s,x)=>s+Number(x.volume||0),0));$("market-count").textContent=String(d.velas.length);
 const labels=d.velas.map(x=>new Date(x.open_time).toLocaleString("es-CO",{day:"2-digit",hour:"2-digit",minute:"2-digit"}));
 if(!marketChart){
  marketChart=LightweightCharts.createChart($("marketChart"),{autoSize:true,height:440,layout:{background:{color:"#111c30"},textColor:"#9caec7"},grid:{vertLines:{color:"#26364f"},horzLines:{color:"#26364f"}},rightPriceScale:{borderColor:"#34445d"},timeScale:{borderColor:"#34445d",timeVisible:true,secondsVisible:marketInterval==="5s"},crosshair:{mode:LightweightCharts.CrosshairMode.Normal},handleScroll:true,handleScale:true});
  candleSeries=marketChart.addCandlestickSeries({upColor:"#16a34a",downColor:"#ef4444",borderUpColor:"#16a34a",borderDownColor:"#ef4444",wickUpColor:"#16a34a",wickDownColor:"#ef4444",priceFormat:{type:"price",precision:0,minMove:1}});
 }
 candleSeries.setData(d.velas.map(x=>({time:Math.floor(Number(x.open_time)/1000),open:Number(x.open),high:Number(x.high),low:Number(x.low),close:Number(x.close)})));
 if(marketPriceLine){candleSeries.removePriceLine(marketPriceLine);marketPriceLine=null;}
 pendingPriceLines.forEach(line=>candleSeries.removePriceLine(line));pendingPriceLines=[];
 if(d.velas.length){
  marketPriceLine=candleSeries.createPriceLine({price:Number(d.precio_actual),color:"#facc15",lineWidth:1,lineStyle:LightweightCharts.LineStyle.Dashed,axisLabelVisible:true,title:"Actual"});
 }else{
  $("market-time").textContent+=" · Sin operaciones públicas en este intervalo; no se inventan velas.";
 }
 try{
  // El cálculo de niveles GRID consulta velas horarias: actualizarlo cada
  // actualizar cada 5 segundos sería innecesario y aumentaría la carga sobre Binance.
  if(Date.now()-pendingFetchedAt>=5000){
   const token=$("worker-token").value.trim();
   const pending=await get(backgroundConfigured?"/background/pending":("/grid/pendientes?sesion_id="+encodeURIComponent($("session").value.trim())),backgroundConfigured&&token?{headers:{Authorization:"Bearer "+token}}:undefined);
   pendingOrders=pending.ordenes_pendientes||[];
   pendingFetchedAt=Date.now();
  }
  pendingOrders.forEach(order=>{
   const isBuy=order.tipo==="COMPRA";
   pendingPriceLines.push(candleSeries.createPriceLine({
    price:Number(order.precio),
    color:isBuy?"#22c55e":"#ef4444",
    lineWidth:2,
    lineStyle:LightweightCharts.LineStyle.Dashed,
    axisLabelVisible:true,
    title:isBuy?"COMPRA PENDIENTE":"VENTA PENDIENTE"
   }));
  });
  $("pending-state").textContent=pendingOrders.length
   ?"Órdenes pendientes en el gráfico: "+pendingOrders.map(o=>o.tipo+" · "+money(o.precio)+" COP").join(" | ")+". Las ejecutadas solo aparecen en el historial."
   :"No hay órdenes pendientes para mostrar. Las operaciones ejecutadas están únicamente en el historial.";
 }catch(e){
  $("pending-state").textContent="No se pudieron actualizar las órdenes pendientes: "+e.message;
 }
 if(!marketHasInitialData&&d.velas.length){marketChart.timeScale().fitContent();marketHasInitialData=true;}
 if(lastPortfolio)drawPortfolio(lastPortfolio,d.precio_actual);
 }catch(e){$("market-time").textContent="No se pudo cargar el mercado: "+e.message;}
 finally{marketBusy=false;}
}

async function book(){
 if(bookBusy)return;
 bookBusy=true;
 try{
  const d=await get("/mercado/libro");
  const rows=side=>d[side].map(x=>'<tr><td>'+money(x.precio)+'</td><td>'+money(x.cantidad)+'</td></tr>').join("");
  $("bids").innerHTML=rows("bids")||'<tr><td colspan="2">Sin niveles disponibles</td></tr>';
  $("asks").innerHTML=rows("asks")||'<tr><td colspan="2">Sin niveles disponibles</td></tr>';
  $("book-time").textContent="Libro público actualizado · "+new Date().toLocaleTimeString("es-CO")+" · Solo lectura";
 }catch(e){$("book-time").textContent="Libro no disponible: "+e.message;}
 finally{bookBusy=false;}
}

async function sessionState(){
 try{const id=$("session").value.trim();const d=await get("/sesion/"+encodeURIComponent(id)+"/estado");$("session-state").textContent=d.existe?"Sesión recuperada en "+d.persistencia+".":"Sesión nueva; se inicializará al simular.";if(d.existe){const s=await get("/sesion/"+encodeURIComponent(id)+"/resumen");drawPortfolio(s.portafolio,Number($("price").textContent.replace(/[^0-9,.-]/g,"").replace(".","").replace(",", "."))||0);}}
 catch(e){$("session-state").textContent="No se pudo recuperar la sesión: "+e.message;}
}
async function run(path,body){
 if(runBusy)return null;runBusy=true;
 ["analyze","simulate","grid","refresh","auto-toggle"].forEach(x=>$(x).disabled=true);$("status").textContent="Ejecutando consulta DEMO…";
 try{const d=await get(path,body?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}:undefined);show(d);
 const a=d.analisis||d.resultado?.analisis,dec=d.decision||d.resultado?.decision;
 if(a){lastAnalysis=a;$("regime").textContent=a.regimen||a.regimen_detectado||"Analizado";}
 if(dec){$("action").textContent=(dec.accion||"")+(dec.explicacion?" · "+dec.explicacion:"");}
 if(d.simulacion?.portafolio)drawPortfolio(d.simulacion.portafolio,d.precio_referencia);
 if(d.simulacion){$("last-result").textContent="Estado: "+(d.simulacion.estado||"registrado")+" · Operación: "+(d.simulacion.operacion||"ninguna");}
 if(d.rango_grid){const g=d.rango_grid,price=Number(d.precio_referencia),buy=Number(g.nivel_compra),sell=Number(g.nivel_venta);$("grid-price").textContent=money(price)+" COP";$("grid-lower").textContent=money(g.limite_inferior);$("grid-buy").textContent=money(buy);$("grid-sell").textContent=money(sell);$("grid-upper").textContent=money(g.limite_superior);$("grid-buy-distance").textContent=money(Math.abs(price-buy))+" COP";$("grid-sell-distance").textContent=money(Math.abs(sell-price))+" COP";$("grid-candles").textContent=String(g.velas_analizadas||"—");let reason="El precio está dentro del rango, pero no ha alcanzado ningún nivel de entrada.";if(price<Number(g.limite_inferior)||price>Number(g.limite_superior))reason="El precio está fuera del rango calculado; no se simula una operación.";else if(price>buy&&price<sell)reason="El precio está entre los niveles de compra y venta; se espera un movimiento hasta un nivel.";else if(price<=buy)reason="El precio alcanzó el nivel de compra. Si no hubo compra, revisa el saldo y el límite de protección COP.";else if(price>=sell)reason="El precio alcanzó el nivel de venta. Si no hubo venta, revisa el saldo USDT y el límite de protección COP.";$("grid-diagnostic").textContent="Rango actualizado · "+(g.intervalo||"1h")+" · "+(g.fuente||"Binance pública");$("grid-reason").textContent=reason;}
 $("status").textContent="Consulta completada · "+new Date().toLocaleTimeString("es-CO");
 return d;
 }catch(e){$("status").textContent="No se completó: "+e.message;show({error:e.message});return null;}
 finally{runBusy=false;$("analyze").disabled=false;$("refresh").disabled=false;$("simulate").disabled=backgroundConfigured;$("grid").disabled=backgroundConfigured;$("auto-toggle").disabled=backgroundConfigured;$("session").disabled=backgroundConfigured;}
}
function payload(){const cop=$("cop").value,usdt=$("usdt").value,id=$("session").value.trim();if(!cop||!usdt||!id||Number(cop)<0||Number(usdt)<0||(!Number(cop)&&!Number(usdt))){$("status").textContent="Revisa los saldos y la sesión.";return null;}localStorage.setItem(KEY,id);return {cop,usdt_valor_cop:usdt,sesion_id:id};}
$("session").addEventListener("change",()=>{localStorage.setItem(KEY,$("session").value.trim());sessionState();});
$("analyze").onclick=()=>run("/analisis");$("simulate").onclick=()=>{const p=payload();if(p)run("/simular",p);};$("grid").onclick=()=>{const p=payload();if(p)run("/simular/grid",p);};
$("refresh").onclick=async()=>{
 const button=$("refresh");
 if(button.dataset.busy==="1")return;
 button.dataset.busy="1";button.disabled=true;
 button.classList.remove("refresh-error");button.classList.add("refresh-success");
 $("status").textContent="Actualizando mercado, libro e información de la sesión DEMO…";
 try{
  pendingFetchedAt=0;
  await market();
  await book();
  await sessionState();
  await backgroundStatus();
  $("status").textContent="Panel actualizado · "+new Date().toLocaleTimeString("es-CO");
 }catch(e){
  button.classList.remove("refresh-success");button.classList.add("refresh-error");
  $("status").textContent="No se pudo actualizar el panel: "+e.message;
 }finally{
  button.dataset.busy="0";
  button.disabled=false;
 }
};
document.querySelectorAll("#timeframes button").forEach(b=>b.addEventListener("click",async()=>{marketInterval=b.dataset.interval;document.querySelectorAll("#timeframes button").forEach(x=>x.classList.toggle("alt",x!==b));if(marketTimer)clearInterval(marketTimer);marketTimer=setInterval(market,marketInterval==="5s"?5000:30000);await market();}));
async function automaticTick(){
 if(!autoEnabled||document.hidden||runBusy)return;
 const p=payload();
 if(!p){$("auto-state").textContent="Automático pausado: revisa los saldos o el identificador de sesión.";return;}
 $("auto-state").textContent="Activo · detectando el régimen y ejecutando la estrategia adaptativa DEMO…";
 const result=await run("/simular",p);
 if(result===null)return;
 $("auto-last").textContent="Última evaluación: "+new Date().toLocaleTimeString("es-CO")+" · "+(result&&result.simulacion?("Resultado: "+(result.simulacion.estado||result.simulacion.operacion||"registrado")):"consulta completada");
 if(autoEnabled)$("auto-state").textContent="Activo · próxima evaluación en 5 segundos.";
}
function startAutomatic(){
 if(autoTimer)clearInterval(autoTimer);
 autoEnabled=true;$("auto-toggle").textContent="Pausar automático";$("auto-state").textContent="Activo · análisis de régimen y estrategia adaptativa cada 5 segundos.";
 if(!autoStarted){autoStarted=true;automaticTick();}
 autoTimer=setInterval(automaticTick,5000);
}
function stopAutomatic(){
 autoEnabled=false;if(autoTimer){clearInterval(autoTimer);autoTimer=null;}
 $("auto-toggle").textContent="Reanudar automático";$("auto-state").textContent="Pausado · no se ejecutarán nuevas simulaciones.";
}
$("auto-toggle").addEventListener("click",()=>{if(autoEnabled)stopAutomatic();else startAutomatic();});
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&autoEnabled){automaticTick();}});

backgroundStatus().then(async()=>{await market();await sessionState();if(!backgroundConfigured){$("auto-toggle").textContent="Reanudar automático";$("auto-state").textContent="Pausado por seguridad · pulsa Reanudar automático cuando quieras iniciar la simulación DEMO."; }});
setInterval(backgroundStatus,5000);
refreshAnalysis();setInterval(refreshAnalysis,30000);
book();
marketTimer=setInterval(market,5000);
setInterval(book,10000);
})();
</script></body></html>
"""
