/* =====================================================================
   ACCESO POR ROL + PORTALES DE USUARIO Y EMPRESA
   (usa utilidades de app.js: $, val, esc, api, toast, openModal, buildTabs, showPage...)
   ===================================================================== */
let SESS=null,ACC_ROL="usuario",ACC_MODO="ingresar";

const TABS_POR_ROL={
  admin:()=>PAGES,
  usuario:()=>[["u-ofertas","Ofertas para mí"],["u-notif","Notificaciones"],["u-post","Mis postulaciones"],["u-red","Personas"],["u-chat","Mensajes"],["u-emp","Empresas"],["u-perfil","Mi perfil"]],
  empresa:()=>[["e-ofertas","Mis ofertas"],["e-cand","Candidatos"],["e-sol","Solicitudes"],["e-notif","Notificaciones"],["e-perfil","Mi empresa"]]
};
const ROL_TXT={admin:"Admin",usuario:"Usuario",empresa:"Empresa"};

/* ---------- pantalla de acceso ---------- */
async function mostrarAcceso(){
  const s=await api("/api/session");
  if(s&&s.rol){entrarComo(s);return}
  $("app").classList.remove("show");$("who").style.display="";
  $("acceso").classList.add("show");renderAcceso();
}
function renderAcceso(){
  $("acc-h").innerHTML="¿Cómo quieres <span>entrar</span>?";
  $("acc-roles").style.display="";$("acc-modes").style.display="";
  $("acc-go").onclick=enviarAcceso;
  $("acc-roles").innerHTML=[["usuario","Soy artista"],["empresa","Soy empresa"],["admin","Admin"]].map(([r,t])=>`<div class="chip${ACC_ROL===r?" sel":""}" data-r="${r}">${t}</div>`).join("");
  $("acc-roles").querySelectorAll(".chip").forEach(c=>c.onclick=()=>{ACC_ROL=c.dataset.r;if(ACC_ROL==="admin")ACC_MODO="ingresar";renderAcceso()});
  $("acc-modes").innerHTML=ACC_ROL==="admin"?"":`<button class="${ACC_MODO==="ingresar"?"on":""}" data-m="ingresar">Ingresar</button><button class="${ACC_MODO==="crear"?"on":""}" data-m="crear">Crear cuenta</button>`;
  $("acc-modes").querySelectorAll("button").forEach(b=>b.onclick=()=>{ACC_MODO=b.dataset.m;renderAcceso()});
  const f=(id,lbl,type="text",ph="",extra="")=>`<div class="field tl"><label class="lbl">${lbl}</label><input type="${type}" id="${id}" placeholder="${ph}" autocomplete="off" ${extra}></div>`;
  const enter=`onkeydown="if(event.key==='Enter')enviarAcceso()"`;
  let h="";
  if(ACC_ROL==="admin"){
    $("acc-sub").textContent="Acceso completo a la administración de la red.";
    h=f("ac-pwd","Clave de administrador","password","",enter);
  }else if(ACC_MODO==="ingresar"){
    $("acc-sub").textContent=ACC_ROL==="usuario"?"Entra para ver ofertas, personas y empresas que encajan contigo.":"Entra para publicar ofertas y elegir candidatos.";
    h=f("ac-ident","Correo o nombre","text",ACC_ROL==="usuario"?"correo@ejemplo.com":"correo@empresa.com")+f("ac-pwd","Contraseña","password","",enter)+
      `<p class="hint" style="margin:-.4rem 0 1rem;font-size:.8rem">¿Tu cuenta ya existía y nunca pusiste contraseña? La que escribas aquí será la tuya (mín. 6 caracteres).</p>`;
  }else if(ACC_ROL==="usuario"){
    $("acc-sub").textContent="Crea tu perfil para recibir recomendaciones.";
    h=f("ac-nombre","Nombre","text","Ej: Valentina Rojas")+f("ac-email","Correo","email","correo@ejemplo.com")+
      `<div class="row">${f("ac-ciudad","Ciudad","text","Ej: Barranquilla")}<div class="field tl"><label class="lbl">Rol</label><select id="ac-x">${ROLES.map(r=>`<option>${esc(r)}</option>`).join("")}</select></div></div>`+
      f("ac-pwd","Contraseña (mín. 6)","password","",enter);
  }else{
    $("acc-sub").textContent="Registra tu empresa para publicar ofertas.";
    h=f("ac-nombre","Nombre de la empresa","text","Ej: Sonora Records")+f("ac-email","Correo","email","contacto@empresa.com")+
      `<div class="row">${f("ac-ciudad","Ciudad","text","Ej: Bogotá")}<div class="field tl"><label class="lbl">Tipo</label><select id="ac-x"><option>label</option><option>estudio</option><option>festival</option><option>otro</option></select></div></div>`+
      f("ac-pwd","Contraseña (mín. 6)","password","",enter);
  }
  $("acc-form").innerHTML=h;
  $("acc-go").textContent=ACC_ROL!=="admin"&&ACC_MODO==="crear"?"Crear cuenta":"Entrar";
}
async function enviarAcceso(){
  const b=$("acc-go");b.disabled=true;
  let j;
  if(ACC_ROL!=="admin"&&ACC_MODO==="crear"){
    j=await api("/api/registro",{rol:ACC_ROL,nombre:val("ac-nombre"),email:val("ac-email"),ciudad:val("ac-ciudad"),pwd:val("ac-pwd"),
      rol_musical:ACC_ROL==="usuario"?val("ac-x"):undefined,tipo_empresa:ACC_ROL==="empresa"?val("ac-x"):undefined},
      {nombre:"ac-nombre",email:"ac-email",ciudad:"ac-ciudad",pwd:"ac-pwd"});
  }else{
    j=await api("/api/login",{rol:ACC_ROL,ident:ACC_ROL==="admin"?"":val("ac-ident"),pwd:val("ac-pwd")},{ident:"ac-ident",pwd:"ac-pwd"});
  }
  b.disabled=false;
  if(!j||!j.ok)return;
  if(ACC_ROL==="usuario"&&ACC_MODO==="crear")pasoHabilidades(j);else entrarComo(j);
}

/* ---------- paso 2 del registro de artista: habilidades ---------- */
let HP={sel:new Map(),cat:[],ses:null};
async function pasoHabilidades(ses){
  HP={sel:new Map(),cat:[],ses};
  const j=await api("/api/u/perfil");
  if(j)HP.cat=j.catalogo;
  $("acc-h").innerHTML="¿Qué sabes <span>hacer</span>?";
  $("acc-sub").textContent=`¡Cuenta creada, ${ses.nombre}! Marca tus habilidades y elige tu nivel: así te mostraremos las ofertas que más te convienen.`;
  $("acc-roles").style.display="none";$("acc-modes").style.display="none";
  $("acc-form").innerHTML=`<div class="chips" id="hp-chips" style="margin-bottom:1rem"></div>
    <div class="inline-add" style="margin-bottom:1rem"><input type="text" id="hp-nueva" placeholder="¿Otra habilidad? Escríbela" onkeydown="if(event.key==='Enter'){hpNueva();event.preventDefault()}"><button class="btn ghost sm" onclick="hpNueva()">Añadir</button></div>
    <div class="skill-list hp-list" id="hp-list"></div>
    <p style="text-align:center;margin:.8rem 0 0"><a href="#" style="color:var(--muted);font-size:.85rem" onclick="entrarComo(HP.ses);return false">Omitir por ahora</a></p>`;
  $("acc-go").textContent="Guardar y entrar";$("acc-go").onclick=hpGuardar;
  hpPintar();
}
function hpPintar(){
  $("hp-chips").innerHTML=HP.cat.length?HP.cat.map(h=>`<div class="chip${HP.sel.has(h)?" sel":""}" data-h="${esc(h)}">${esc(h)}</div>`).join(""):`<span class="hint">Aún no hay habilidades en la red; escribe la primera abajo.</span>`;
  $("hp-chips").querySelectorAll(".chip").forEach(c=>c.onclick=()=>{const h=c.dataset.h;HP.sel.has(h)?HP.sel.delete(h):HP.sel.set(h,3);hpPintar()});
  $("hp-list").innerHTML=[...HP.sel].map(([h,n])=>`<div class="skill-row"><span class="nm">${esc(h)}</span>
    <select data-h="${esc(h)}" onchange="HP.sel.set(this.dataset.h,+this.value)" style="width:auto;padding:.4rem 2rem .4rem .7rem">${NIVELES.map((t,i)=>`<option value="${i+1}"${i+1===n?" selected":""}>${t}</option>`).join("")}</select>
    <button title="Quitar" data-h="${esc(h)}" onclick="HP.sel.delete(this.dataset.h);hpPintar()">✕</button></div>`).join("");
}
function hpNueva(){
  const h=val("hp-nueva").trim();if(!h)return;
  const ya=HP.cat.find(x=>x.toLowerCase()===h.toLowerCase())||h;
  if(!HP.cat.includes(ya))HP.cat.push(ya);
  HP.sel.set(ya,HP.sel.get(ya)||3);$("hp-nueva").value="";hpPintar();
}
async function hpGuardar(){
  if(!HP.sel.size){toast("Elige al menos una habilidad (o pulsa «Omitir por ahora»)");return}
  const b=$("acc-go");b.disabled=true;
  const j=await api("/api/u/habilidades",{items:[...HP.sel].map(([h,nivel])=>({h,nivel}))});
  b.disabled=false;
  if(j&&j.ok){ACC_MODO="ingresar";entrarComo(HP.ses)}
}
async function entrarComo(s){
  SESS=s;
  $("acceso").classList.remove("show");
  $("who-name").textContent=s.nombre||"";$("who-rol").textContent=ROL_TXT[s.rol]||"";
  document.body.dataset.rol=s.rol;
  const lista=TABS_POR_ROL[s.rol]();
  buildTabs(lista);
  $("app").classList.add("show");
  if(s.rol==="admin"){await refreshAll()}
  showPage(lista[0][0]);
  toast(`¡Hola, ${s.nombre}!`);
  iniciarAvisos();
}
async function salir(){
  detenerAvisos();CH={con:null,lista:[],ult:null};
  await api("/api/logout",{});
  SESS=null;document.body.dataset.rol="";
  ACC_MODO="ingresar";
  mostrarAcceso();
}

/* ---------- helpers de las pantallas ---------- */
const ESTADO_UI={enviada:["Pendiente","warn"],aceptada:["Aceptada","ok"],rechazada:["Rechazada","bad"]};
const estadoPill=e=>{const [t,c]=ESTADO_UI[e||"enviada"]||ESTADO_UI.enviada;return `<span class="pill ${c}">${t}</span>`};
const matchBar=p=>`<div class="match"><div class="match-bar"><i style="width:${p}%"></i></div><b>${p}%</b></div>`;
const pills=(list,have)=>`<div class="pills">${list.map(h=>{const ok=have&&have.includes(h);return `<span class="pill${have?(ok?"":" dim"):""}">${ok?"✓ ":""}${esc(h)}</span>`}).join("")}</div>`;
const dots=n=>`<span class="dots" title="${esc(NIVELES[(n||1)-1]||"")}">${[1,2,3,4,5].map(i=>`<i class="${i<=n?"on":""}"></i>`).join("")}</span>`;
const habsConNivel=l=>l.length?`<div class="pills">${l.map(h=>`<span class="pill dim">${esc(h.nombre)} · ${esc(NIVELES[(h.nivel||1)-1]||"")}</span>`).join("")}</div>`:"";
const vacio=t=>`<div class="empty" style="grid-column:1/-1">${esc(t)}</div>`;
/* Avatar: inicial del nombre; si la persona/empresa subió foto o logo, se dibuja encima (si no hay, onerror la quita) */
let FOTO_V=Date.now();     // se renueva al subir una imagen para saltarse la caché del navegador
const avatar=(n,tipo="usuario",id=null,cls="")=>`<div class="avatar ${tipo==="empresa"?"emp ":""}${cls}">${esc((n||"?")[0])}${id?`<img src="/api/foto/${tipo}/${encodeURIComponent(id)}?v=${FOTO_V}" alt="" loading="lazy" onerror="this.remove()">`:""}</div>`;
async function pact(url,data,refresh,ids){
  const j=await api(url,data,ids);
  if(!j)return null;
  if(j.modal)openModal(j.modal.escena,j.modal.titulo,j.modal.detalle);
  if(refresh)await refresh();
  return j;
}
function irA(id){if(TABBTN[id])showPage(id)}

/* =====================================================================
   PORTAL USUARIO
   ===================================================================== */
let UO=[],UO_TIENE=true,uoFiltro="todas",uoEmpresa=null;

async function cargarUOfertas(){
  const j=await api("/api/u/ofertas");if(!j)return;
  UO=j.ofertas;UO_TIENE=j.tengo_habilidades;renderUOfertas();
}
function renderUOfertas(){
  const F=[["todas","Todas"],["rec","Recomendadas (≥ 50%)"],["cont","Con contactos en la empresa"]];
  $("u-of-filtros").innerHTML=F.map(([k,t])=>`<div class="chip${uoFiltro===k?" sel":""}" data-k="${k}">${t}</div>`).join("")+
    (uoEmpresa?`<div class="chip sel" data-k="__emp">Empresa: ${esc((UO.find(o=>o.empresa_id===uoEmpresa)||{}).empresa||"")} ✕</div>`:"");
  $("u-of-filtros").querySelectorAll(".chip").forEach(c=>c.onclick=()=>{
    if(c.dataset.k==="__emp")uoEmpresa=null;else uoFiltro=c.dataset.k;renderUOfertas()});
  $("u-of-banner").innerHTML=UO_TIENE?"":`<div class="banner">Aún no tienes habilidades en tu perfil, así que no podemos medir qué ofertas te encajan. <a href="#" style="color:var(--green)" onclick="irA('u-perfil');return false">Agrégalas en Mi perfil</a>.</div>`;
  let rows=UO;
  if(uoFiltro==="rec")rows=rows.filter(o=>o.compat>=50);
  if(uoFiltro==="cont")rows=rows.filter(o=>o.contactos.length);
  if(uoEmpresa)rows=rows.filter(o=>o.empresa_id===uoEmpresa);
  $("u-of-list").innerHTML=rows.length?rows.map(o=>{
    const rec=o.compat>=50&&o.requisitos.length;
    return `<div class="offer-card${rec?" con-badge":""}">${rec?`<span class="badge">Para ti</span>`:""}
      <div class="who-row perfil-link" data-perfil="empresa:${esc(o.empresa_id)}">${avatar(o.empresa,"empresa",o.empresa_id)}<div><h4 style="padding:0">${esc(o.titulo)}</h4>
      <div class="meta">${esc(o.empresa)}${o.ciudad?" · "+esc(o.ciudad):""} · ${esc(o.tipo||"")}</div></div></div>
      ${o.requisitos.length?matchBar(o.compat)+`<div class="nt">Habilidades requeridas (✓ = ya las tienes)</div>`+pills(o.requisitos,o.cumples):`<div class="nt">La empresa no definió requisitos.</div>`}
      ${o.contactos.length?`<div class="nt">Conoces a <b>${o.contactos.map(esc).join(", ")}</b> en esta empresa.</div>`:""}
      <div class="foot">${o.estado
        ?estadoPill(o.estado)+(o.estado==="enviada"?`<button class="btn ghost sm" data-o="${esc(o.id)}" onclick="uRetirar(this.dataset.o)">Retirar</button>`:"")
        :`<button class="btn sm" data-o="${esc(o.id)}" onclick="uPostular(this.dataset.o)">Postularme</button>`}</div>
    </div>`}).join(""):vacio(UO.length?"Ninguna oferta cumple ese filtro.":"Todavía no hay ofertas publicadas.");
}
const uPostular=o=>pact("/api/u/postular",{o},cargarUOfertas);
async function uRetirar(o){if(confirm("¿Retirar tu postulación?")){await api("/api/u/retirar",{o});cargarUOfertas();cargarUPost()}}

async function cargarUPost(){
  const j=await api("/api/u/postulaciones");if(!j)return;
  $("u-post-t").innerHTML=j.rows.length?`<thead><tr><th>Oferta</th><th>Empresa</th><th>Fecha</th><th>Estado</th><th></th></tr></thead><tbody>`+
    j.rows.map(r=>`<tr><td><b>${esc(r.oferta)}</b></td><td>${esc(r.empresa)}</td><td>${esc(r.fecha||"")}</td><td>${estadoPill(r.estado)}${r.estado==="aceptada"?`<div class="nt" style="margin-top:.35rem">📧 La empresa te contactará por correo</div>`:""}</td>
      <td>${(r.estado||"enviada")==="enviada"?`<button class="btn ghost sm" data-o="${esc(r.oferta_id)}" onclick="uRetirar(this.dataset.o)">Retirar</button>`:""}</td></tr>`).join("")+`</tbody>`
    :tablaHTML([],"Aún no te has postulado a ninguna oferta.");
}

let PBUS={t:null};
const uBuscarPersonas=()=>{clearTimeout(PBUS.t);PBUS.t=setTimeout(cargarURed,250)};
async function cargarURed(){
  const buscar=($("u-buscar")?.value||"").trim();
  const j=await api("/api/u/personas"+(buscar?"?q="+encodeURIComponent(buscar):""));if(!j)return;
  $("u-personas").innerHTML=j.sugeridos.length?j.sugeridos.map(p=>`<div class="person-card">
      <div class="who-row perfil-link" data-perfil="usuario:${esc(p.id)}">${avatar(p.nombre,"usuario",p.id)}<div><h4 style="padding:0">${esc(p.nombre)}</h4><div class="meta">${esc(p.rol||"")}${p.ciudad?" · "+esc(p.ciudad):""}${p.misma_ciudad?" · <b style='color:var(--green)'>tu ciudad</b>":""}</div></div></div>
      ${p.via.length?`<div class="nt"><b>${p.via.length}</b> contacto(s) en común: ${p.via.map(esc).join(", ")}</div>`:`<div class="nt">Sin contactos en común todavía.</div>`}
      ${p.complementarias.length?`<div class="nt">Te complementa con:</div>${pills(p.complementarias.slice(0,6))}`:""}
      <div class="foot"><button class="btn sm" data-b="${esc(p.id)}" onclick="uConectar(this.dataset.b)">Conectar</button></div>
    </div>`).join(""):vacio(buscar?`No encontramos personas para «${buscar}». Prueba con otro nombre, rol, ciudad o habilidad.`:"Ya estás conectado con toda la red. ¡Bien!");
  pintarSolicitudes(j.recibidas||[],j.enviadas||[]);
  $("u-conex-n").textContent=`${j.conexiones.length} conexión(es)`;
  $("u-conex").innerHTML=j.conexiones.length?j.conexiones.map(c=>`<div class="del-item"><div class="who perfil-link" data-perfil="usuario:${esc(c.id)}">${avatar(c.nombre,"usuario",c.id)}<div><b>${esc(c.nombre)}</b><small>${esc(c.rol||"")}${c.ciudad?" · "+esc(c.ciudad):""}</small></div></div><button class="btn sm" data-c="${esc(c.id)}" onclick="abrirChat(this.dataset.c)">Chatear</button></div>`).join(""):`<div class="empty">Aún no tienes conexiones. Conecta con alguien de arriba.</div>`;
}
const uConectar=b=>pact("/api/u/conectar",{b},cargarURed);

function pintarSolicitudes(rec,env){
  let h="";
  if(rec.length)h+=`<div class="req-card"><h3>📩 Solicitudes de conexión (${rec.length})</h3>${rec.map(r=>`<div class="req-row">${avatar(r.nombre,"usuario",r.id)}
      <div class="info"><b>${esc(r.nombre)}</b> quiere conectar contigo<small>${esc(r.rol||"")}${r.ciudad?" · "+esc(r.ciudad):""}${r.via&&r.via.length?" · contactos en común: "+r.via.map(esc).join(", "):""}</small></div>
      <div class="acts"><button class="btn sm" data-d="${esc(r.id)}" onclick="uResponder(this.dataset.d,true)">Aceptar</button>
      <button class="btn ghost sm" data-d="${esc(r.id)}" onclick="uResponder(this.dataset.d,false)">Rechazar</button></div></div>`).join("")}</div>`;
  if(env.length)h+=`<div class="req-card" style="border-color:var(--line)"><h3>⏳ Solicitudes enviadas (${env.length})</h3>${env.map(r=>`<div class="req-row">${avatar(r.nombre,"usuario",r.id)}
      <div class="info"><b>${esc(r.nombre)}</b><small>Esperando respuesta${r.fecha?" · enviada el "+esc(r.fecha):""}</small></div>
      <div class="acts"><button class="btn ghost sm" data-b="${esc(r.id)}" onclick="uCancelarSol(this.dataset.b)">Cancelar</button></div></div>`).join("")}</div>`;
  $("u-solic").innerHTML=h;
}
async function uResponder(de,aceptar){
  const j=await api("/api/u/solicitud/responder",{de,aceptar});
  if(!j)return;
  if(j.aceptada){if(AV.prev)AV.prev.conexiones++;toast(`Ahora estás conectado con ${j.nombre}. ¡Ya pueden chatear!`);abrirChat(j.id)}
  else{toast(`Rechazaste la solicitud de ${j.nombre}`);cargarURed()}
  refrescarAvisos();
}
async function uCancelarSol(b){await api("/api/u/solicitud/cancelar",{b});toast("Solicitud cancelada");cargarURed()}

/* ---------- chat ---------- */
let CH={con:null,lista:[],ult:null};
const horaMsg=ts=>{const d=new Date(ts),hoy=new Date(),h=d.toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"});
  return d.toDateString()===hoy.toDateString()?h:d.toLocaleDateString([],{day:"2-digit",month:"short"})+" "+h};
function abrirChat(id){CH.con=id;irA("u-chat")}
async function cargarUChat(){
  const j=await api("/api/u/chats");if(!j)return;
  CH.lista=j.rows;
  if(CH.con&&!CH.lista.some(c=>c.id===CH.con))CH.con=null;
  if(!CH.con&&CH.lista.length&&window.innerWidth>760)CH.con=CH.lista[0].id;
  pintarListaChat();
  await cargarConversacion(true);
}
function pintarListaChat(){
  $("ch-list").innerHTML=CH.lista.length?CH.lista.map(c=>`<div class="chat-item${c.id===CH.con?" sel":""}" data-c="${esc(c.id)}">${avatar(c.nombre,"usuario",c.id)}
      <div class="tx"><b>${esc(c.nombre)}</b><small>${c.ultimo?(c.ultimo_mio?"Tú: ":"")+esc(c.ultimo):"Di hola 👋"}</small></div>
      ${c.sin_leer?`<span class="tab-badge">${c.sin_leer}</span>`:""}</div>`).join("")
    :`<div class="empty" style="padding:1.5rem">Aún no tienes conexiones. Envía una solicitud en <a href="#" style="color:var(--green)" onclick="irA('u-red');return false">Personas</a>: cuando la acepten podrán chatear.</div>`;
  $("ch-list").querySelectorAll(".chat-item").forEach(el=>el.onclick=()=>{CH.con=el.dataset.c;pintarListaChat();cargarConversacion(true)});
}
async function cargarConversacion(abajo){
  const box=$("ch-msgs");
  if(!CH.con){$("ch-head").innerHTML=`<span class="hint" style="margin:0">Elige una conversación.</span>`;box.innerHTML="";$("ch-input").style.display="none";return}
  const j=await api("/api/u/chat?con="+encodeURIComponent(CH.con));if(!j)return;
  const c=j.con;
  $("ch-head").innerHTML=`<div class="perfil-link" style="display:flex;gap:.8rem;align-items:center" data-perfil="usuario:${esc(CH.con)}" title="Ver perfil">${avatar(c.n,"usuario",CH.con)}<div><b>${esc(c.n)}</b><small>${esc(c.rol||"")}${c.ciudad?" · "+esc(c.ciudad):""}</small></div></div>`;
  $("ch-input").style.display="";
  const firma=j.mensajes.map(m=>m.id).join(",");
  if(firma!==CH.ult||abajo){
    CH.ult=firma;
    box.innerHTML=j.mensajes.length?j.mensajes.map(m=>`<div class="msg ${m.mio?"mio":"otro"}">${esc(m.texto)}<small>${horaMsg(m.ts)}</small></div>`).join("")
      :`<div class="chat-empty">Ustedes ya están conectados.<br>¡Escribe el primer mensaje!</div>`;
    // Cada vez que se abre o actualiza una conversación, mostrar el mensaje más reciente.
    requestAnimationFrame(()=>{box.scrollTop=box.scrollHeight;});
  }
  if(j.mensajes.some(m=>!m.mio))refrescarAvisos();
}
async function uChatEnviar(){
  const i=$("ch-texto"),texto=i.value.trim();if(!texto||!CH.con)return;
  i.value="";
  const j=await api("/api/u/chat/enviar",{con:CH.con,texto},{texto:"ch-texto"});
  if(!j){i.value=texto;return}
  await cargarConversacion(true);cargarUChat_lista();
}
async function cargarUChat_lista(){const j=await api("/api/u/chats");if(j){CH.lista=j.rows;pintarListaChat()}}

/* ---------- avisos (insignias y notificaciones) ---------- */
let AV={t:null,prev:null};
function iniciarAvisos(){detenerAvisos();if(!SESS||!["usuario","empresa"].includes(SESS.rol))return;AV.prev=null;refrescarAvisos();AV.t=setInterval(tickAvisos,4000)}
function detenerAvisos(){if(AV.t)clearInterval(AV.t);AV={t:null,prev:null}}
function insignia(id,n,base){const b=TABBTN[id];if(b)b.innerHTML=esc(base)+(n?`<span class="tab-badge">${n}</span>`:"")}
async function refrescarAvisos(){
  if(SESS&&SESS.rol==="empresa"){
    const r=await fetch("/api/e/avisos").then(x=>x.ok?x.json():null).catch(()=>null);
    if(!r||r.error)return;
    insignia("e-notif",r.notificaciones,"Notificaciones");
    if(AV.prev&&r.notificaciones>AV.prev.notificaciones)toast("🔔 Un artista mostró interés en una de tus ofertas");
    AV.prev=r;return;
  }
  if(!SESS||SESS.rol!=="usuario")return;
  const r=await fetch("/api/u/avisos").then(x=>x.ok?x.json():null).catch(()=>null);
  if(!r||r.error)return;
  insignia("u-red",r.solicitudes,"Personas");insignia("u-chat",r.sin_leer,"Mensajes");insignia("u-notif",r.notificaciones,"Notificaciones");
  if(AV.prev){
    if(r.notificaciones>AV.prev.notificaciones)toast("🔔 Tienes una notificación nueva");
    if(r.solicitudes>AV.prev.solicitudes)toast("📩 Tienes una nueva solicitud de conexión");
    if(r.conexiones>AV.prev.conexiones)toast("🤝 Se aceptó una conexión: ya pueden chatear");
    if(r.sin_leer>AV.prev.sin_leer&&!document.getElementById("p-u-chat").classList.contains("active"))toast("💬 Tienes mensajes nuevos");
  }
  AV.prev=r;
  mostrarAceptacion(r.aceptaciones||[]);
}
/* Cuando una empresa acepta la postulación: avisa que la empresa contactará por correo */
function mostrarAceptacion(lista){
  if(!lista.length||document.getElementById("modal").classList.contains("show"))return;
  const a=lista[0];
  openModal("vincular",`¡${a.empresa} te aceptó!`,
    `Tu postulación a «${a.oferta}» fue aceptada. La empresa te contactará por correo${a.email?` a ${a.email}`:""}. Revisa tu bandeja de entrada.`);
  api("/api/u/aceptacion/visto",{o:a.oferta_id});
}
async function tickAvisos(){
  if(!SESS||!["usuario","empresa"].includes(SESS.rol))return;
  await refrescarAvisos();
  const activa=id=>document.getElementById("p-"+id).classList.contains("active");
  if(SESS.rol==="empresa"){if(activa("e-notif"))cargarENotif();return}
  if(activa("u-notif"))cargarUNotif();
  if(activa("u-chat")){await cargarUChat_lista();await cargarConversacion(false)}
  else if(activa("u-red"))cargarURed();
}

async function cargarUEmp(){
  const j=await api("/api/u/empresas");if(!j)return;
  $("u-emp-list").innerHTML=j.rows.length?j.rows.map(e=>`<div class="person-card">
      <div class="who-row perfil-link" data-perfil="empresa:${esc(e.id)}">${avatar(e.nombre,"empresa",e.id)}<div><h4 style="padding:0">${esc(e.nombre)}</h4><div class="meta">${esc(e.tipo||"")}${e.ciudad?" · "+esc(e.ciudad):""}</div></div></div>
      ${e.contactos.length?`<div class="nt">Tus contactos allí: <b>${e.contactos.map(esc).join(", ")}</b></div>`:`<div class="nt">Ningún contacto directo trabaja allí.</div>`}
      <div class="nt">${e.saltos==null?"Sin camino en la red todavía.":`Distancia en la red: <b>${e.saltos} ${e.saltos===1?"salto":"saltos"}</b>`}</div>
      ${e.ofertas?`<div class="nt">${e.ofertas} oferta(s) · mejor encaje: <b>${e.mejor_compat}%</b> (${esc(e.mejor_oferta||"")})</div>`:`<div class="nt">Sin ofertas publicadas.</div>`}
      <div class="foot">${e.ofertas?`<button class="btn sm" data-e="${esc(e.id)}" onclick="uVerOfertasDe(this.dataset.e)">Ver sus ofertas</button>`:""}</div>
    </div>`).join(""):vacio("Aún no hay empresas registradas.");
}
function uVerOfertasDe(id){uoEmpresa=id;uoFiltro="todas";irA("u-ofertas")}

let PF_CAT=[];
async function cargarUPerfil(){
  const j=await api("/api/u/perfil");if(!j)return;
  const p=j.perfil;PF_CAT=j.catalogo;
  pintarFotoBox("pf-foto-box","usuario",SESS.id,p.nombre,p.tiene_foto,"/api/u/foto","/api/u/foto/quitar","foto",cargarUPerfil);
  $("pf-resumen").textContent=`${p.nombre} · ${j.conexiones} conexión(es)`;
  const roles=[...new Set([...ROLES.filter(r=>r!=="Otro"),p.rol].filter(Boolean))];
  $("pf-rol").innerHTML=roles.map(r=>`<option${r===p.rol?" selected":""}>${esc(r)}</option>`).join("");
  $("pf-ciudad").value=p.ciudad||"";$("pf-email").value=p.email||"";
  $("dl-habs").innerHTML=PF_CAT.map(h=>`<option value="${esc(h)}">`).join("");
  $("pf-n").innerHTML=NIVELES.map((n,i)=>`<option value="${i+1}"${i===2?" selected":""}>${n}</option>`).join("");
  $("pf-habs").innerHTML=j.habilidades.length?j.habilidades.map(h=>`<div class="skill-row"><span class="nm">${esc(h.nombre)}</span>${dots(h.nivel)}<button title="Quitar" data-h="${esc(h.nombre)}" onclick="uQuitarHab(this.dataset.h)">✕</button></div>`).join(""):`<div class="empty" style="padding:1rem">Aún no tienes habilidades.</div>`;
  const _acep=j.aceptadas||[];
  $("pf-acep-n").textContent=_acep.length?`${_acep.length} oferta(s) en las que fuiste elegido.`:"Las ofertas en las que una empresa te elija aparecerán aquí.";
  $("pf-aceptadas").innerHTML=_acep.length?_acep.map(a=>`<div class="offer-card"><span class="badge">Aceptada</span>
      <h4>${esc(a.oferta)}</h4>
      <div class="meta">${esc(a.empresa)}${a.ciudad?" · "+esc(a.ciudad):""}${a.tipo?" · "+esc(a.tipo):""}</div>
      <div class="nt">Te postulaste el ${esc(a.fecha||"-")}${a.decidido&&a.decidido!=="null"?` · aceptada el ${esc(a.decidido)}`:""}</div>
      <div class="nt">📧 La empresa te contactará por correo.</div></div>`).join(""):`<div class="empty" style="grid-column:1/-1;padding:1.2rem">Aún no tienes postulaciones aceptadas.</div>`;

}
const uGuardarPerfil=()=>pact("/api/u/perfil",{rol:val("pf-rol"),ciudad:val("pf-ciudad"),email:val("pf-email")},cargarUPerfil,{ciudad:"pf-ciudad",email:"pf-email"});
async function uAgregarHab(){
  const j=await pact("/api/u/habilidad",{h:val("pf-h"),nivel:+val("pf-n")},cargarUPerfil,{h:"pf-h"});
  if(j&&j.ok)$("pf-h").value="";
}
async function uQuitarHab(h){await api("/api/u/habilidad/quitar",{h});cargarUPerfil()}

/* =====================================================================
   PORTAL EMPRESA
   ===================================================================== */
let EO=[],E_CAT=[],E_SEL=new Set(),EP_PRE={};

async function cargarEOfertas(){
  const [c,o]=await Promise.all([api("/api/e/catalogo"),api("/api/e/ofertas")]);
  if(c){E_CAT=c.habilidades;pintarHabsForm()}
  if(!o)return;
  EO=o.rows;
  $("e-of-list").innerHTML=EO.length?EO.map(x=>`<div class="offer-card">
      <h4>${esc(x.titulo)}</h4>
      <div class="meta">${esc(x.tipo||"")}</div>
      ${x.descripcion?`<div class="nt">${esc(x.descripcion)}</div>`:""}
      <div class="nt">Habilidades requeridas:</div>
      <div class="pills">${x.requisitos.length?x.requisitos.map(h=>`<span class="pill">${esc(h)}<span class="x" title="Quitar" data-o="${esc(x.id)}" data-h="${esc(h)}" onclick="eQuitarReq(this.dataset.o,this.dataset.h)">✕</span></span>`).join(""):`<span class="nt">Ninguna aún</span>`}</div>
      <div class="inline-add"><input type="text" list="dl-e-habs" placeholder="Añadir requisito" id="rq-${esc(x.id)}"><button class="btn ghost sm" data-o="${esc(x.id)}" onclick="eAddReq(this.dataset.o)">+</button></div>
      <div class="nt"><b>${x.solicitudes}</b> solicitud(es) · <b>${x.pendientes}</b> pendiente(s) · <b>${x.aceptadas}</b> aceptada(s)</div>
      <div class="foot">
        <button class="btn sm" data-o="${esc(x.id)}" onclick="eVerCand(this.dataset.o)">Ver candidatos</button>
        <button class="btn ghost sm" data-o="${esc(x.id)}" onclick="eVerSol(this.dataset.o)">Solicitudes</button>
        <button class="btn danger sm" data-o="${esc(x.id)}" data-t="${esc(x.titulo)}" onclick="eEliminar(this.dataset.o,this.dataset.t)">Eliminar</button>
      </div>
    </div>`).join("")+`<datalist id="dl-e-habs">${E_CAT.map(h=>`<option value="${esc(h)}">`).join("")}</datalist>`
    :vacio("Aún no has publicado ofertas. Crea la primera arriba.");
  const opts=EO.map(x=>`<option value="${esc(x.id)}">${esc(x.titulo)}</option>`).join("");
  const c1=$("ec-o").value,c2=$("es-o").value;
  $("ec-o").innerHTML=opts;$("es-o").innerHTML=`<option value="">Todas mis ofertas</option>`+opts;
  if(EO.some(x=>x.id===c1))$("ec-o").value=c1;
  if([...$("es-o").options].some(o=>o.value===c2))$("es-o").value=c2;
}
function pintarHabsForm(){
  $("eo-habs").innerHTML=E_CAT.length?E_CAT.map(h=>`<div class="chip${E_SEL.has(h)?" sel":""}" data-h="${esc(h)}">${esc(h)}</div>`).join(""):`<span class="hint">Aún no hay habilidades; crea una abajo.</span>`;
  $("eo-habs").querySelectorAll(".chip").forEach(c=>c.onclick=()=>{const h=c.dataset.h;E_SEL.has(h)?E_SEL.delete(h):E_SEL.add(h);c.classList.toggle("sel")});
}
function eHabNueva(){
  const h=val("eo-hn").trim();if(!h)return;
  if(!E_CAT.includes(h))E_CAT.push(h);E_SEL.add(h);$("eo-hn").value="";pintarHabsForm();
}
async function ePublicar(){
  const j=await pact("/api/e/oferta",{titulo:val("eo-t"),tipo:val("eo-tipo"),descripcion:val("eo-d"),habilidades:[...E_SEL]},cargarEOfertas,{titulo:"eo-t",descripcion:"eo-d"});
  if(j&&j.ok){$("eo-t").value="";$("eo-d").value="";E_SEL=new Set();pintarHabsForm()}
}
const eAddReq=async o=>{const i=$("rq-"+o);const j=await pact("/api/e/requisito",{o,h:i.value},cargarEOfertas,{h:"rq-"+o})};
async function eQuitarReq(o,h){await api("/api/e/requisito/quitar",{o,h});cargarEOfertas()}
function eEliminar(o,t){if(confirm(`¿Eliminar la oferta "${t}" y sus postulaciones?`))pact("/api/e/oferta/eliminar",{o},cargarEOfertas)}
function eVerCand(o){EP_PRE.cand=o;irA("e-cand")}
function eVerSol(o){EP_PRE.sol=o;irA("e-sol")}

async function asegurarOfertasE(){if(!EO.length||!$("ec-o").options.length)await cargarEOfertas()}

async function cargarECand(){
  await asegurarOfertasE();
  if(EP_PRE.cand){$("ec-o").value=EP_PRE.cand;EP_PRE.cand=null}
  const o=val("ec-o");
  if(!o){$("ec-aviso").innerHTML=`<div class="banner">Primero publica una oferta.</div>`;$("ec-list").innerHTML="";return}
  const j=await api("/api/e/candidatos?o="+encodeURIComponent(o));if(!j)return;
  $("ec-aviso").innerHTML=j.aviso?`<div class="banner">${esc(j.aviso)}</div>`:"";
  $("ec-list").innerHTML=j.rows.length?j.rows.map(c=>`<div class="person-card${c.estado?" con-badge":""}">
      ${c.estado?`<span class="badge" style="background:var(--card2);color:#fff">Se postuló</span>`:""}
      <div class="who-row perfil-link" data-perfil="usuario:${esc(c.id)}">${avatar(c.nombre,"usuario",c.id)}<div><h4 style="padding:0">${esc(c.nombre)}</h4><div class="meta">${esc(c.rol||"")}${c.ciudad?" · "+esc(c.ciudad):""}</div></div></div>
      ${matchBar(c.compat)}
      <div class="nt">Cumple (${c.cumple.length}/${j.reqs.length}):</div>${pills(j.reqs,c.cumple)}
      ${c.contactos.length?`<div class="nt">Conoce a <b>${c.contactos.map(esc).join(", ")}</b> de tu empresa.</div>`:""}
      <div class="nt">Todas sus habilidades:</div>${habsConNivel(c.habilidades)}
      <div class="foot">${c.estado?estadoPill(c.estado)
        :c.invitado?`<span class="pill dim">Invitado/a</span>`
        :`<button class="btn sm" data-u="${esc(c.id)}" data-o="${esc(o)}" onclick="eInvitar(this)">Invitar a postularse</button>`}</div>
    </div>`).join(""):(j.aviso?"":vacio("Nadie en la red tiene todavía esas habilidades."));
}

const eInvitar=b=>pact("/api/e/invitar",{o:b.dataset.o,u:b.dataset.u},cargarECand);

async function cargarESol(){
  await asegurarOfertasE();
  if(EP_PRE.sol){$("es-o").value=EP_PRE.sol;EP_PRE.sol=null}
  const o=val("es-o");
  const j=await api("/api/e/solicitudes"+(o?"?o="+encodeURIComponent(o):""));if(!j)return;
  $("es-list").innerHTML=j.rows.length?j.rows.map(r=>{
    const est=r.estado||"enviada",d=(e,t,cls="")=>`<button class="btn ${cls} sm" data-u="${esc(r.uid)}" data-o="${esc(r.oferta_id)}" data-s="${e}" onclick="eDecidir(this)">${t}</button>`;
    return `<div class="person-card con-badge">
      <span class="badge" style="background:transparent;padding:0">${estadoPill(est)}</span>
      <div class="who-row perfil-link" data-perfil="usuario:${esc(r.uid)}">${avatar(r.nombre,"usuario",r.uid)}<div><h4 style="padding:0">${esc(r.nombre)}</h4><div class="meta">${esc(r.rol||"")}${r.ciudad?" · "+esc(r.ciudad):""}</div></div></div>
      <div class="nt">Para: <b>${esc(r.oferta)}</b> · ${esc(r.fecha||"")}${r.email?" · "+esc(r.email):""}</div>
      ${matchBar(r.compat)}
      ${r.faltan.length?`<div class="nt">Le faltan: ${r.faltan.map(esc).join(", ")}</div>`:`<div class="nt">Cumple todos los requisitos.</div>`}
      ${habsConNivel(r.habilidades)}
      <div class="foot">${est==="enviada"?d("aceptada","Aceptar")+d("rechazada","Rechazar","danger"):d("enviada","Dejar pendiente","ghost")+(est==="aceptada"?d("rechazada","Rechazar","danger"):d("aceptada","Aceptar"))}</div>
    </div>`}).join(""):vacio("Aún no hay solicitudes para esta selección.");
}
async function eDecidir(b){
  await pact("/api/e/decidir",{u:b.dataset.u,o:b.dataset.o,estado:b.dataset.s},async()=>{await cargarESol();await cargarEOfertas()});
}

/* =====================================================================
   FOTO / LOGO
   ===================================================================== */
function pintarFotoBox(boxId,tipo,id,nombre,tiene,urlSubir,urlQuitar,txt,recargar){
  const b=$(boxId);
  b.innerHTML=`${avatar(nombre,tipo,tiene?id:null,"lg")}<div class="acts">
    <label class="btn sm" for="${boxId}-f">${tiene?"Cambiar":"Subir"} ${txt}</label>
    <input type="file" id="${boxId}-f" accept="image/png,image/jpeg,image/gif,image/webp">
    ${tiene?`<button class="btn ghost sm" id="${boxId}-q">Quitar ${txt}</button>`:""}
    <span class="hint" style="margin:0;font-size:.8rem">PNG, JPG, GIF o WEBP · máx. 2 MB</span></div>`;
  $(boxId+"-f").onchange=e=>subirImagen(e.target,urlSubir,recargar);
  if(tiene)$(boxId+"-q").onclick=async()=>{if(await api(urlQuitar,{})){FOTO_V=Date.now();toast("Imagen eliminada");recargar()}};
}
/* Reduce a 512 px antes de subir (la imagen pesa menos y carga rápido). Si ya es pequeña se sube tal cual. */
function reducirImagen(file,max=512){
  return new Promise((ok,fail)=>{
    const url=URL.createObjectURL(file),img=new Image();
    img.onload=()=>{
      URL.revokeObjectURL(url);
      const k=Math.min(1,max/Math.max(img.width,img.height));
      if(k===1)return ok(file);
      const c=document.createElement("canvas");c.width=Math.round(img.width*k);c.height=Math.round(img.height*k);
      c.getContext("2d").drawImage(img,0,0,c.width,c.height);
      c.toBlob(b=>b?ok(b):fail(),file.type==="image/jpeg"?"image/jpeg":"image/png",.88);
    };
    img.onerror=()=>{URL.revokeObjectURL(url);fail()};
    img.src=url;
  });
}
async function subirImagen(inp,url,recargar){
  const f=inp.files[0];if(!f)return;inp.value="";
  if(!/^image\//.test(f.type)){toast("Elige un archivo de imagen (PNG, JPG, GIF o WEBP)","err");return}
  let blob=f;try{blob=await reducirImagen(f)}catch(e){}
  if(blob.size>2*1024*1024){toast("La imagen pesa más de 2 MB. Elige una más liviana.","err");return}
  const fd=new FormData();fd.append("foto",blob,"imagen");
  let j;
  try{j=await (await fetch(url,{method:"POST",body:fd})).json()}catch(e){toast("No se pudo subir la imagen","err");return}
  if(j.warn||j.error){toast(j.warn||j.error,"err");return}
  FOTO_V=Date.now();toast("¡Imagen guardada!");recargar();
}
async function cargarEPerfil(){
  const j=await api("/api/e/perfil");if(!j)return;
  const p=j.perfil;
  pintarFotoBox("ep-logo-box","empresa",SESS.id,p.nombre,p.tiene_logo,"/api/e/logo","/api/e/logo/quitar","logo",cargarEPerfil);
  $("ep-datos").innerHTML=`<h4 style="margin-bottom:.3rem">${esc(p.nombre)}</h4><div class="meta" style="color:var(--muted)">${esc(p.tipo||"")}${p.ciudad?" · "+esc(p.ciudad):""}${p.email?" · "+esc(p.email):""}</div>`;
}

/* =====================================================================
   NOTIFICACIONES
   ===================================================================== */
const cuando=iso=>{const d=new Date(iso);return isNaN(d)?"":d.toLocaleString("es-CO",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})};
async function notifLeer(w,id){await api(w==="u"?"/api/u/notificaciones/leer":"/api/e/notificaciones/leer",{id});refrescarAvisos()}
async function notifLeerTodas(w){
  await api(w==="u"?"/api/u/notificaciones/leer":"/api/e/notificaciones/leer",{todas:true});
  await (w==="u"?cargarUNotif():cargarENotif());refrescarAvisos();
}
const notifResumen=rows=>{const n=rows.filter(x=>!x.leida).length;return rows.length?`${n} sin leer · ${rows.length} en total`:""};
async function cargarUNotif(){
  const j=await api("/api/u/notificaciones");if(!j)return;
  $("un-resumen").textContent=notifResumen(j.rows);
  $("un-list").innerHTML=j.rows.length?j.rows.map(n=>{
    let acc="";
    if(n.tipo==="invitacion"){
      acc=!n.oferta_id?"":n.estado?estadoPill(n.estado)
        :`<button class="btn sm" data-o="${esc(n.oferta_id)}" data-n="${n.id}" onclick="uPostularNotif(this)">Postularme</button>`;
    }else if(n.estado)acc=estadoPill(n.estado);
    return `<div class="notif${n.leida?"":" nueva"}" data-n="${n.id}" onclick="if(!this.classList.contains('nueva'))return;this.classList.remove('nueva');notifLeer('u',+this.dataset.n)">
      <span class="dot"></span><span class="perfil-link" data-perfil="empresa:${esc(n.empresa_id)}" title="Ver perfil">${avatar(n.empresa,"empresa",n.empresa_id)}</span>
      <div class="tx"><b>${esc(n.mensaje)}</b><small>${n.tipo==="invitacion"?"Invitación":n.tipo==="decision"?"Respuesta a tu postulación":"Aviso"} · ${cuando(n.fecha)}</small></div>
      <div class="acts">${acc}</div></div>`}).join(""):`<div class="empty">Aún no tienes notificaciones. Cuando una empresa te invite o responda a una postulación, aparecerá aquí.</div>`;
}
async function uPostularNotif(b){
  await api("/api/u/notificaciones/leer",{id:+b.dataset.n});
  await pact("/api/u/postular",{o:b.dataset.o},cargarUNotif);refrescarAvisos();
}
async function cargarENotif(){
  const j=await api("/api/e/notificaciones");if(!j)return;
  $("en-resumen").textContent=notifResumen(j.rows);
  $("en-list").innerHTML=j.rows.length?j.rows.map(n=>`<div class="notif${n.leida?"":" nueva"}" data-n="${n.id}" onclick="if(!this.classList.contains('nueva'))return;this.classList.remove('nueva');notifLeer('e',+this.dataset.n)">
      <span class="dot"></span><span class="perfil-link" data-perfil="usuario:${esc(n.usuario_id)}" title="Ver perfil">${avatar(n.usuario,"usuario",n.usuario_id)}</span>
      <div class="tx"><b>${esc(n.mensaje)}</b><small>${esc(n.rol||"")}${n.ciudad?" · "+esc(n.ciudad):""} · ${cuando(n.fecha)}</small></div>
      <div class="acts">${n.estado?estadoPill(n.estado):""}${n.oferta_id?`<button class="btn ghost sm" data-o="${esc(n.oferta_id)}" onclick="eVerSol(this.dataset.o)">Ver solicitud</button>`:""}</div></div>`).join("")
    :`<div class="empty">Aún no hay notificaciones. Cuando un artista se postule a una de tus ofertas, aparecerá aquí.</div>`;
}


/* =====================================================================
   VER PERFIL DE OTROS (artistas y empresas)
   Cualquier elemento con data-perfil="usuario:U1" o "empresa:E2" abre la ventana.
   ===================================================================== */
const REL_TXT={yo:"Este eres tú",conectado:"Conectados",enviada:"Solicitud enviada",recibida:"Te envió una solicitud"};
const TIPO_EMP={label:"Sello",estudio:"Estudio",festival:"Festival",otro:"Otro"};
function cerrarPerfil(){$("perfil-modal").classList.remove("show");PF_ABIERTO=null}
let PF_ABIERTO=null;
document.addEventListener("click",ev=>{
  const el=ev.target.closest("[data-perfil]");
  if(!el)return;
  const v=el.dataset.perfil,i=v.indexOf(":");
  verPerfil(v.slice(0,i),v.slice(i+1));
});
document.addEventListener("keydown",ev=>{if(ev.key==="Escape"&&$("perfil-modal").classList.contains("show"))cerrarPerfil()});

async function verPerfil(tipo,id){
  PF_ABIERTO={tipo,id};
  const box=$("perfil-body");
  $("perfil-modal").classList.add("show");
  box.innerHTML=`<div class="pf-load">Cargando perfil…</div>`;
  const j=await api(`/api/ver/${tipo}/${encodeURIComponent(id)}`);
  if(!j){cerrarPerfil();return}
  if(!PF_ABIERTO||PF_ABIERTO.id!==id)return;          // se abrió otro perfil mientras cargaba
  box.innerHTML=tipo==="usuario"?htmlPerfilUsuario(j.perfil):htmlPerfilEmpresa(j.perfil);
  $("perfil-modal").scrollTop=0;
}
const refrescarPerfil=()=>PF_ABIERTO&&verPerfil(PF_ABIERTO.tipo,PF_ABIERTO.id);
const pfLink=(tipo,id,txt)=>`<a href="#" class="perfil-link" style="color:var(--green)" data-perfil="${tipo}:${esc(id)}" onclick="return false">${esc(txt)}</a>`;

function htmlPerfilUsuario(p){
  const rol=SESS&&SESS.rol;
  const rel=p.relacion;
  let acts="";
  if(rol==="usuario"){
    if(rel==="ninguna")acts=`<button class="btn sm" onclick="pfConectar('${esc(p.id)}')">Conectar</button>`;
    else if(rel==="conectado")acts=`<button class="btn sm" onclick="cerrarPerfil();abrirChat('${esc(p.id)}')">Enviar mensaje</button>`;
    else if(rel==="recibida")acts=`<button class="btn sm" onclick="cerrarPerfil();irA('u-red')">Responder solicitud</button>`;
    else if(rel==="yo")acts=`<button class="btn ghost sm" onclick="cerrarPerfil();irA('u-perfil')">Editar mi perfil</button>`;
  }
  const badges=[
    rel&&REL_TXT[rel]?`<span class="pill">${REL_TXT[rel]}</span>`:"",
    `<span class="pill warm">${p.conexiones} conexión(es)</span>`,
    p.misma_ciudad?`<span class="pill warm">Misma ciudad</span>`:""].join("");
  const enComun=new Set(p.en_comun||[]);
  const habs=p.habilidades.length?`<div class="pf-skills">${p.habilidades.map(h=>`<span class="pf-skill${enComun.has(h.nombre)?" comun":""}" title="${enComun.has(h.nombre)?"La tienes tú también":""}">${esc(h.nombre)} ${dots(h.nivel)}</span>`).join("")}</div>`
    :`<div class="pf-note">Aún no ha agregado habilidades.</div>`;
  let h=`<div class="pf-head">${avatar(p.nombre,"usuario",p.tiene_foto?p.id:null,"lg")}
      <div><h2>${esc(p.nombre)}</h2><div class="sub">${esc(p.rol||"")}${p.ciudad?" · "+esc(p.ciudad):""}</div><div class="pf-badges">${badges}</div></div></div>`;
  if(acts)h+=`<div class="pf-acts">${acts}</div>`;
  h+=`<div class="pf-sec"><h3>Habilidades</h3>${habs}${enComun.size?`<div class="hint" style="margin-top:.6rem">Resaltadas: las que ustedes dos tienen.</div>`:""}</div>`;
  if(p.contactos_comunes&&p.contactos_comunes.length)
    h+=`<div class="pf-sec"><h3>Contactos en común</h3><div class="pf-note">${p.contactos_comunes.map(esc).join(", ")}</div></div>`;
  if(p.trabajo.length)
    h+=`<div class="pf-sec"><h3>Trabaja en</h3><div class="pf-list">${p.trabajo.map(t=>`<div class="pf-item"><div class="t"><b>${pfLink("empresa",t.id,t.nombre)}</b><small>${esc(t.cargo||"")}</small></div></div>`).join("")}</div></div>`;
  if(p.proyectos.length)
    h+=`<div class="pf-sec"><h3>Proyectos</h3><div class="pf-list">${p.proyectos.map(x=>`<div class="pf-item"><div class="t"><b>${esc(x.nombre)}</b><small>${esc(x.tipo)} · ${x.anio}</small></div></div>`).join("")}</div></div>`;
  if(p.trayectoria.length)
    h+=`<div class="pf-sec"><h3>Trabajos conseguidos</h3><div class="pf-list">${p.trayectoria.map(x=>`<div class="pf-item"><div class="t"><b>${esc(x.oferta)}</b><small>${esc(x.empresa)} · ${esc(x.tipo||"")}</small></div><span class="pill">Aceptada</span></div>`).join("")}</div></div>`;
  if(rol==="empresa")h+=htmlOfertasDelArtista(p);
  h+=`<div class="pf-sec"><h3>Contacto</h3>${p.email?`<div class="pf-note">${esc(p.email)}</div>`
    :`<div class="pf-note">${rol==="empresa"?"El correo se muestra cuando el artista se postula a una de tus ofertas o acepta una invitación.":"El correo es privado: lo verás cuando estén conectados."}</div>`}</div>`;
  return h;
}

function htmlOfertasDelArtista(p){
  if(!p.mis_ofertas.length)return `<div class="pf-sec"><h3>Tus ofertas</h3><div class="pf-note">Aún no has publicado ofertas para invitarle.</div></div>`;
  return `<div class="pf-sec"><h3>Encaje con tus ofertas</h3><div class="pf-list">${p.mis_ofertas.map(o=>{
    let der;
    if(o.estado)der=estadoPill(o.estado);
    else if(o.invitado)der=`<span class="pill dim">Invitado/a</span>`;
    else der=`<button class="btn sm" data-o="${esc(o.id)}" data-u="${esc(p.id)}" onclick="pfInvitar(this)">Invitar a postularse</button>`;
    return `<div class="pf-item"><div class="t"><b>${esc(o.titulo)}</b><small><span class="pf-pct">${o.compat}%</span> de los requisitos${o.faltan.length?" · le faltan: "+o.faltan.map(esc).join(", "):""}</small></div><div class="r">${der}</div></div>`}).join("")}</div></div>`;
}

function htmlPerfilEmpresa(e){
  const art=SESS&&SESS.rol==="usuario";
  const sal=e.saltos==null?"":e.saltos===0?"":`<span class="pill warm">A ${e.saltos} salto(s) de ti</span>`;
  let h=`<div class="pf-head">${avatar(e.nombre,"empresa",e.tiene_logo?e.id:null,"lg")}
      <div><h2>${esc(e.nombre)}</h2><div class="sub">${esc(TIPO_EMP[e.tipo]||e.tipo||"")}${e.ciudad?" · "+esc(e.ciudad):""}${e.email?" · "+esc(e.email):""}</div>
      <div class="pf-badges"><span class="pill">${e.ofertas.length} oferta(s)</span><span class="pill warm">${e.aceptados} artista(s) aceptados</span>${sal}</div></div></div>`;
  if(e.es_mia)h+=`<div class="pf-note" style="margin-bottom:1rem">Así ven tu empresa los artistas. <a href="#" style="color:var(--green)" onclick="cerrarPerfil();irA('e-perfil');return false">Cambiar logo</a></div>`;
  if(e.contactos&&e.contactos.length)
    h+=`<div class="pf-sec"><h3>Tus contactos que trabajan aquí</h3><div class="pf-note">${e.contactos.map(esc).join(", ")}</div></div>`;
  h+=`<div class="pf-sec"><h3>Ofertas</h3>${e.ofertas.length?`<div class="pf-list">${e.ofertas.map(o=>{
    const reqs=(o.requisitos||[]).map(r=>`<span class="pf-req${art&&o.cumple&&o.cumple.includes(r)?" ok":""}">${esc(r)}</span>`).join("");
    let der="";
    if(art){der=o.estado?estadoPill(o.estado):`<button class="btn sm" data-o="${esc(o.id)}" onclick="pfPostular(this)">Postularme</button>`}
    return `<div class="pf-item"><div class="t"><b>${esc(o.titulo)}</b><small>${esc(o.tipo||"")}${art?` · <span class="pf-pct">${o.compat}%</span> de encaje`:""}</small>${o.descripcion?`<small style="display:block">${esc(o.descripcion)}</small>`:""}<div>${reqs}</div></div><div class="r">${der}</div></div>`}).join("")}</div>`
    :`<div class="pf-note">Esta empresa aún no tiene ofertas publicadas.</div>`}</div>`;
  if(e.equipo.length)
    h+=`<div class="pf-sec"><h3>Equipo</h3><div class="pf-list">${e.equipo.map(m=>`<div class="pf-item"><div class="t"><b>${pfLink("usuario",m.id,m.nombre)}</b><small>${esc(m.cargo||m.rol||"")}</small></div></div>`).join("")}</div></div>`;
  return h;
}

async function pfConectar(id){await pact("/api/u/conectar",{b:id},cargarURed);refrescarPerfil()}
async function pfPostular(b){await pact("/api/u/postular",{o:b.dataset.o},null);refrescarAvisos();refrescarPerfil()}
async function pfInvitar(b){await pact("/api/e/invitar",{o:b.dataset.o,u:b.dataset.u},null);refrescarPerfil()}

/* ---------- registro de hooks de cada pestaña ---------- */
HOOKS["u-ofertas"]=cargarUOfertas;
HOOKS["u-post"]=cargarUPost;
HOOKS["u-notif"]=cargarUNotif;
HOOKS["e-notif"]=cargarENotif;
HOOKS["e-perfil"]=cargarEPerfil;
HOOKS["u-red"]=cargarURed;
HOOKS["u-chat"]=cargarUChat;
HOOKS["u-emp"]=cargarUEmp;
HOOKS["u-perfil"]=cargarUPerfil;
HOOKS["e-ofertas"]=cargarEOfertas;
HOOKS["e-cand"]=cargarECand;
HOOKS["e-sol"]=cargarESol;

