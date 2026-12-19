import { subscribe } from "./events.mjs";
const labels = {client_name:"Cliente",location:"Lugar del servicio",service_type:"Servicio",deadline:"Plazo de respuesta",budget_range:"Presupuesto",scope:"Alcance"};
const teams = {marketing:"Marketing",operaciones:"Operaciones",procurement:"Procurement",training:"Training"};
function add(parent,tag,text){
  const element=document.createElement(tag);
  element.textContent=text;
  parent.append(element);
  return element;
}
export function mount(root) {
  let stopped=false, timer, version=0, lastId=null;
  root.replaceChildren();
  root.classList.add("rfp-demo");

  add(root,"style",`
    .rfp-demo{color:#40261c}

    .rfp-demo>a{
      float:right;
      font-size:14px
    }

    .rfp-demo>strong{
      color:#963e1f;
      letter-spacing:2px;
      font-size:13px
    }

    .rfp-demo>h1{
      font-size:clamp(26px,4vw,36px);
      margin:8px 0
    }

    .rfp-demo .stats{
      display:grid;
      grid-template-columns:repeat(auto-fit,minmax(145px,1fr));
      gap:10px;
      margin-top:8px
    }

    .rfp-demo .stats div{
      padding:12px 16px;
      background:white;
      border:1px solid #e8d9cb;
      border-radius:12px;
      font-size:14px
    }

    .rfp-demo .stats b{
      display:block;
      color:#913b1e;
      font-size:28px
    }

    .rfp-demo>form{
      display:flex;
      flex-wrap:wrap;
      gap:12px;
      align-items:center;
      padding:16px;
      border:2px dashed #bb9177;
      border-radius:14px;
      background:white
    }

    .rfp-demo>form input{
      flex:1;
      min-width:0;
      max-width:100%
    }

    .rfp-demo button,
    .rfp-demo input::file-selector-button{
      background:#78351b;
      color:white;
      padding:8px 14px;
      border:0;
      border-radius:8px;
      cursor:pointer
    }

    .rfp-demo button:hover{
      filter:brightness(1.15)
    }

    .rfp-demo button:disabled{
      opacity:.6;
      cursor:wait
    }

    .rfp-demo section article small:first-child{
      color:#843616;
      font-weight:700
    }

    @media(prefers-reduced-motion:no-preference){
      .rfp-demo section article{
        animation:rfpArrival .35s ease-out
      }
    }

    @keyframes rfpArrival{
      from{
        opacity:0;
        transform:translateY(8px)
      }
    }
  `);

  add(root,"strong","BRASALAND");
  add(root,"a","← Incidencias").href="/incidents";
  add(root,"h1","Solicitudes de propuesta");
  root.style.margin="8px auto";

  add(root,"small","Marketing · Últimas 20 solicitudes propias y firmas asignadas");

  const stats=add(root,"div","");
  stats.className="stats";

  const phases={
    analizando:"En análisis",
    analisis_completo:"Análisis completo",
    generando_borrador:"En redacción",
    en_evaluación:"En evaluación",
    needs_human_review:"En revisión",
    esperando_aprobación:"Por aprobar",
    terminado:"Finalizadas",
    descartado:"Descartadas"
  };

  function summary(rows){
    stats.replaceChildren();

    function metric(label,n){
      add(add(stats,"div",label),"b",n);
    }

    metric("Total visible",rows.length);

    const counts=new Map();

    for(const {status} of rows){
      counts.set(status,(counts.get(status)||0)+1);
    }

    for(const [key,label] of Object.entries(phases)){
      if(counts.has(key))
        metric(label,counts.get(key));

      counts.delete(key);
    }

    if(counts.size)
      metric(
        "Otros estados",
        [...counts.values()].reduce((a,b)=>a+b,0)
      );
  }

  add(root,"style",`
    .rfp-demo>h1{
      margin:2px 0;
      font-size:30px
    }

    .rfp-demo .stats div{
      padding:9px 15px
    }

    .rfp-demo .stats div:first-child{
      background:#56291e;
      color:white
    }

    .rfp-demo .stats div:first-child b{
      color:#fff4de
    }

    .rfp-demo>section{
      padding:14px 18px!important;
      margin:14px 0!important
    }

    .rfp-demo>section>h2{
      display:inline-block;
      margin:0 12px 0 0!important
    }

    .rfp-demo>section article{
      position:relative;
      padding:12px 16px!important
    }

    .rfp-demo>section article p{
      margin:0
    }

    .rfp-demo>section article p+p{
      font-size:13px;
      color:#70584d
    }

    .rfp-demo>section article details{
      font-size:13px;
      cursor:pointer
    }

    .rfp-demo>form{
      padding:10px 14px
    }

    .rfp-demo>form input{
      background:white;
      color:#40261c
    }

    @media(min-width:700px){
      .rfp-demo>section article{
        padding-right:158px!important
      }

      .rfp-demo>section article button{
        position:absolute;
        right:14px;
        top:8px
      }
    }
  `);
  const panel=add(root,"section","");
  panel.style.cssText="background:#fff8f1;color:#482718;padding:20px;border:1px solid #ead7c6;border-radius:16px;margin:20px 0";

  const title=add(panel,"h2","Centro de notificaciones");
  title.style.cssText="font-size:20px;font-weight:700;margin-bottom:10px";

  const live=add(panel,"small","Conectando…");
  live.setAttribute("role","status");

  const warning=add(panel,"p","");
  const notices=add(panel,"div","");
  notices.setAttribute("aria-live","polite");

  const unsubscribe=subscribe(t=>{
    const card=add(notices,"article","");

    card.style.cssText="background:white;border-left:4px solid #ac4925;padding:16px;margin-top:14px;border-radius:10px;overflow-wrap:anywhere";

    add(card,"small","NUEVA SOLICITUD · ANÁLISIS INICIADO");

    const client=add(card,"h3",t.client_name || "Cliente pendiente");

    client.style.cssText="font-size:21px;font-weight:700;margin:6px 0";

    add(card,"p",[t.location,t.service_type].filter(Boolean).join(" · "));

    add(card,"p",new Date(t.created_at).toLocaleString("es-ES"));

    const detail=add(card,"details","");
    add(detail,"summary","Ver identificador");
    add(detail,"code",t.ticket_id);

    const close=add(card,"button","Cerrar aviso");

    close.type="button";

    close.style.cssText="display:block;margin-top:12px;background:#78351b;color:white;padding:7px 14px;border-radius:8px;cursor:pointer";

    close.onclick=()=>card.remove();

    notices.prepend(card);

    if(notices.childElementCount>10)
      notices.lastElementChild.remove();

  },text=>{
    const online=text.includes("en directo");

    live.textContent="● "+text;

    live.style.cssText="display:inline-block;padding:6px 12px;border-radius:20px;font-weight:600;"+(online?"background:#dcfce7;color:#166534":"background:#ffedd5;color:#853600");

  },()=>{
    warning.textContent="Historial parcial tras el corte. Revisa los tickets recientes.";
    refresh();
  });

  const form=add(root,"form","");
  const input=add(form,"input","");
  input.type="file"; input.accept=".pdf"; input.required=true;
  input.setAttribute("aria-label","Solicitud PDF");
  const hint=add(form,"strong","Arrastra un PDF con texto · Máx. 10 MB");

  form.prepend(hint);

  form.ondragover=e=>{
    e.preventDefault();
    form.style.background="#ffeedc";
  };

  form.ondragleave=()=>{
    form.style.background="";
  };

  form.ondrop=e=>{
    e.preventDefault();
    form.style.background="";

    const files=e.dataTransfer.files;

    if(
      files.length!==1 ||
      !files[0].name.toLowerCase().endsWith(".pdf") ||
      files[0].size>10485760
    ){
      input.value="";
      window.alert("Selecciona un solo PDF de hasta 10 MB.");
      return;
    }

    input.files=files;
  };

  const send=add(form,"button","Analizar PDF");
  send.style.cssText="background:#893317;color:white;padding:10px 20px;border-radius:8px;cursor:pointer";
  const alert=add(root,"p","");
  alert.setAttribute("role","status");
  add(root,"h2","Mis tickets y firmas asignadas");
  add(root,"button","Actualizar tickets").onclick=refresh;
  const list=add(root,"div","");
  async function api(path="",options={}){
    const token=localStorage.getItem("brasaland_token");
    const res=await fetch("/api/rfps"+path,{...options,cache:"no-store",headers:{...(typeof options.body==="string"?{"Content-Type":"application/json"}:{}),Authorization:"Bearer "+token}});
    if(res.status===401) {location.assign("/login?next=/rfps");throw Error("Inicia sesión");}
    if(!res.ok) throw Error((await res.json()).detail || "No se pudo consultar la API");
    return res.json();
  }
  function card(t){
    const box=add(list,"article","");
    box.style.cssText="padding:18px;margin:16px 0;border:1px solid #b9b7ac;border-radius:12px;overflow-wrap:anywhere";
    const m=t.handoff?.metadata;
    add(box,"h3",(m?.client_name||"Solicitud")+" · "+(phases[t.status]||t.status));
    add(box,"small","Ticket "+t.ticket_id);
    if(!t.handoff?.approval && (t.error || t.reason))add(box,"p",t.error||t.reason);
    if(t.retryable)add(box,"button","Reintentar").onclick=()=>submit("/"+t.ticket_id+"/retry");
    if(!m)return;
    const final=t.handoff.part3;
    if(t.status==="analisis_completo" || t.retry_response){
      const start=add(box,"button",t.retry_response?"Reintentar generación":"Generar borrador");
      start.style.cssText="display:block;margin:14px 0;padding:10px 16px;color:white;background:#893317;border-radius:8px;cursor:pointer";
      start.onclick=async()=>{start.disabled=true;try{await submit("/"+t.ticket_id+"/response");}finally{start.disabled=false;}};
    }
    if(final)approvals(box,t,submit);
    if(t.handoff.approval){add(box,"p","Alcance · "+(m.scope||[]).join(" "));return;}
    if(!final){
      for(const [dept,step] of Object.entries(t.handoff.progress||{})){
        add(box,"p",teams[dept]+" · intento "+step.iteration+" · "+(step.evaluation_results?.overall_pass?"Evaluación superada":step.phase));
      }
    }else{
      add(box,"h3",final.needs_human_review?"Borrador provisional · requiere revisión humana":"Borrador evaluado · disponible para la Parte 3");
      if(final.ceo_policy?.requires_ceo_by_estimate===true)add(box,"p","Parte 3 · El valor anual estimado exige revisión de Mariana Restrepo (CEO).");
      if(final.ceo_policy?.requires_ceo_by_estimate==null)add(box,"p","Parte 3 · Confirmar el valor anual en USD antes de decidir si corresponde revisión de la CEO.");
      for(const section of final.sections){
        const result=section.evaluation_results;
        const panel=add(box,"section","");
        panel.style.cssText="margin:12px 0;padding:14px;border-left:4px solid "+(section.needs_human_review?"#af5800":"#197450");
        add(panel,"strong",teams[section.department_id]+" · "+section.contact+" · "+(section.needs_human_review?"Provisional":"Evaluación superada"));
        add(panel,"p",section.draft_content);
        add(panel,"small","Intentos "+section.iterations+" · Legibilidad "+result.readability.score+"/100 · Pertinencia "+(result.relevance.pass?"✓":"×")+" · Cumplimiento "+(result.compliance.pass?"✓":"×"));
        if(result.feedback_for_generator)add(panel,"p",result.feedback_for_generator);
        const info=add(panel,"details","");
        add(info,"summary","Ver evaluación");
        add(info,"pre",JSON.stringify(result,null,2)).style.whiteSpace="pre-wrap";
      }
    }
    add(box,"small",m.mode==="openai"?"Análisis con OpenAI":"Análisis por reglas");
    if(t.handoff.overview)add(box,"p",t.handoff.overview);
    for(const c of t.handoff.conflicts||[])add(box,"p","Revisar con Marketing · "+c);
    for(const [key,label] of Object.entries(labels)){
      const value=m[key];
      add(box,"p",label+" · "+((Array.isArray(value)?value.join(" "):value)||"Sin indicar"));
    }
    const r=m.readability;
    add(box,"small",r.words+" palabras · ≈ "+r.estimated_tokens+" tokens · Flesch-Kincaid aproximado "+r.flesch_kincaid_approx);
    for(const s of t.handoff.workstreams){
      const k=s.key_aspects;
      add(box,"h4",teams[s.department_id]+" · "+s.contact);
      add(box,"p",k.task);
      if(k.open_questions.length)add(box,"p","Por confirmar · "+k.open_questions.map(x=>labels[x]||x).join(", "));
      const details=add(box,"details","");
      add(details,"summary","Extractos de la solicitud");
      for(const line of k.evidence)add(details,"p",line);
    }
  }
  async function refresh(){
    const seq=++version;
    clearTimeout(timer);
    try{
      const [mine,queue]=await Promise.all([api(),api("/approval/inbox")]);
      const tickets=[...new Map([...mine,...queue].map(t=>[t.ticket_id,t])).values()];
      if(stopped||seq!==version)return;
      summary(tickets);
      list.replaceChildren();
      if(!tickets.length)add(list,"p","Todavía no hay solicitudes.");
      tickets.forEach(card);
      const current=tickets.find(row=>row.ticket_id===lastId);
      alert.textContent=current ? (phases[current.status]||current.status) : "";
      if(tickets.some(t=>(t.status==="analizando"&&!t.retryable)||(["generando_borrador","en_evaluación"].includes(t.status)&&!t.handoff?.part3&&!t.retry_response)))timer=setTimeout(refresh,1800);
    }catch(e){if(!stopped){alert.textContent=e.message;timer=setTimeout(refresh,5000);}}
  }
  async function submit(path,body){
    send.disabled=true;
    try{
      const t=await api(path,{method:"POST",body});
      if(stopped)return;
      lastId=t.ticket_id;
      form.reset();
      await refresh();
    }catch(e){alert.textContent=e.message;window.alert(e.message);}
    finally{send.disabled=false;}
  }
  form.onsubmit=e=>{
    e.preventDefault();
    const body=new FormData();
    body.append("file",input.files[0]);
    submit("",body);
  };
  refresh();
  return ()=>{stopped=true;unsubscribe();clearTimeout(timer);};
}
function approvals(box,t,submit){
  const c=t.handoff.approval, roles=t.roles||[], base="/"+t.ticket_id+"/approval";
  const button=(p,label,click)=>{
    const b=add(p,"button",label);
    b.style.cssText="background:#71351f;color:white;border-radius:6px;padding:8px 12px;margin:6px;cursor:pointer";
    b.onclick=async()=>{b.disabled=true;try{await click()}finally{b.disabled=false}};
  };
  if(c?.document){
    add(box,"h3","Propuesta final · firmas completas");
    const doc=add(box,"pre",c.document.markdown);
    doc.style.whiteSpace="pre-wrap";
    button(box,"Descargar propuesta (.md)",()=>{
      const a=document.createElement("a");
      a.href=URL.createObjectURL(new Blob([c.document.markdown],{type:"text/markdown;charset=utf-8"}));
      a.download="Brasaland-"+t.ticket_id+".md";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    });
  }else if(roles.includes("marketing")){
    const wrap=add(box,"details","");wrap.open=!c;
    add(wrap,"summary",c?"Modificar condiciones y renovar todas las firmas":"Confirmar importes e iniciar firmas");
    add(wrap,"p","Usa importes verificados. Compara el coste de Procurement y el precio de Operaciones para la misma unidad.");
    const fields={};
    const both=["operaciones","procurement"].every(d=>t.handoff.metadata.departments_needed.includes(d));
    for(const [k,label] of Object.entries({annual_usd:"Total anual USD",annual_cop:"Total anual COP",...(both?{cost:"Coste USD",price:"Precio USD"}:{}),source:"Fuente de los importes"})){
      const l=add(wrap,"label",label+" ");l.style.display="block";
      const i=fields[k]=add(l,"input","");i.type=k==="source"?"text":"number"; i.step="any";i.value=c?.terms[k]??"";i.style.border="1px solid #aaa";
    }
    const unit=add(wrap,"select","");
    for(const u of ["evento","cubierto"])add(unit,"option",u).value=u;
    unit.value=c?.terms.unit||"evento";
    button(wrap,c?"Renovar firmas":"Iniciar firmas",()=>{
      if(Object.values(fields).some(x=>!x.value.trim()))return window.alert("Completa los importes y su fuente.");
      if(c&&!confirm("Se renovarán todas las firmas. ¿Continuar?"))return;
      return submit(base,JSON.stringify({unit:unit.value,...Object.fromEntries(Object.entries(fields).map(([k,i])=>[k,i.value]))}));
    });
  }else if(!c)add(box,"p","Pendiente de confirmación económica por Camila Ospina.");
  if(!c)return;
  add(box,"p","Condiciones · "+JSON.stringify(c.terms));
  if(c.conflicts.length)add(box,"p","Pendiente · "+c.conflicts.join(", "));
  for(const [d,s] of Object.entries(c.items)){
    const p=add(box,"section","");p.style.cssText="border-left:4px solid #97642d;padding:12px;margin:10px 0";
    add(p,"strong",(teams[d]||"CEO")+" · "+(t.names?.[d]||s.contact||"Mariana Restrepo")+" · "+s.approval_status);
    add(p,"p",s.draft_content);
    if(s.note)add(p,"p",s.note);
    if(s.approved_at)add(p,"small",s.approved_at);
    if(d!=="ceo"){
      const detail=add(p,"details","");add(detail,"summary",s.evaluation_results.overall_pass?"Ver evaluación":"Revisar evaluación provisional");
      add(detail,"pre",JSON.stringify(s.evaluation_results,null,2)).style.whiteSpace="pre-wrap";
    }
    if(!roles.includes(d)||s.approval_status==="aprobado")continue;
    const field=add(p,"textarea","");field.style.cssText="display:block;width:100%;border:1px solid #aaa;padding:8px";
    const act=action=>submit(base+"/"+d+"/resume",JSON.stringify({token:s.token,action,[action==="revise"?"draft":"note"]:field.value}));
    if(s.approval_status==="rechazado"){
      field.value=s.draft_content;field.rows=8;
      if(s.rounds<3)button(p,"Presentar corrección",()=>act("revise"));
      else add(p,"p","Límite de correcciones alcanzado. Contacta con Marketing.");
    }else{
      field.placeholder="Motivo obligatorio al devolver o rechazar";
      for(const [k,v] of Object.entries({approve:"Aprobar",reject:"Rechazar",request_changes:"Solicitar cambios"}))button(p,v,()=>act(k));
    }
  }
  const audit=add(box,"details","");add(audit,"summary","Historial del flujo RFP");
  add(audit,"pre",JSON.stringify(c.trace,null,2)).style.whiteSpace="pre-wrap";
}
