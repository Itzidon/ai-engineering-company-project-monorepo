const labels = {client_name:"Cliente",location:"Lugar del servicio",service_type:"Servicio",deadline:"Plazo de respuesta",budget_range:"Presupuesto",scope:"Alcance"};
const teams = {marketing:"Marketing",operaciones:"Operaciones",procurement:"Procurement",training:"Training"};
function add(parent,tag,text){
  const element=document.createElement(tag);
  element.textContent=text;
  parent.append(element);
  return element;
}
export function mount(root) {
  let stopped=false, timer, version=0;
  root.replaceChildren();
  add(root,"a","← Incidencias").href="/incidents";
  add(root,"h1","Solicitudes de propuesta");
  add(root,"p","Marketing · Camila Ospina · PDF con texto, máximo 10 MB");
  const form=add(root,"form","");
  const input=add(form,"input","");
  input.type="file"; input.accept=".pdf"; input.required=true;
  input.setAttribute("aria-label","Solicitud PDF");
  const send=add(form,"button","Analizar PDF");
  send.style.cssText="background:#893317;color:white;padding:10px 20px;border-radius:8px;cursor:pointer";
  const alert=add(root,"p","");
  alert.setAttribute("role","status");
  add(root,"h2","Mis últimos tickets");
  const list=add(root,"div","");
  async function api(path="",options={}){
    const token=localStorage.getItem("brasaland_token");
    const res=await fetch("/api/rfps"+path,{...options,cache:"no-store",headers:{Authorization:"Bearer "+token}});
    if(res.status===401) {location.assign("/login?next=/rfps");throw Error("Inicia sesión");}
    if(!res.ok) throw Error((await res.json()).detail || "No se pudo consultar la API");
    return res.json();
  }
  function card(t){
    const box=add(list,"article","");
    box.style.cssText="padding:18px;margin:16px 0;border:1px solid #b9b7ac;border-radius:12px;overflow-wrap:anywhere";
    const m=t.handoff?.metadata;
    add(box,"h3",(m?.client_name||"Solicitud")+" · "+t.status);
    add(box,"small","Ticket "+t.ticket_id);
    if(t.error || t.reason)add(box,"p",t.error||t.reason);
    if(t.retryable)add(box,"button","Reintentar").onclick=()=>submit("/"+t.ticket_id+"/retry");
    if(!m)return;
    const final=t.handoff.part3;
    if(t.status==="analisis_completo" || t.retry_response){
      const start=add(box,"button",t.retry_response?"Reintentar generación":"Generar borrador");
      start.style.cssText="display:block;margin:14px 0;padding:10px 16px;color:white;background:#893317;border-radius:8px;cursor:pointer";
      start.onclick=async()=>{start.disabled=true;try{await submit("/"+t.ticket_id+"/response");}finally{start.disabled=false;}};
    }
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
      const tickets=await api();
      if(stopped||seq!==version)return;
      list.replaceChildren();
      if(!tickets.length)add(list,"p","Todavía no hay solicitudes.");
      tickets.forEach(card);
      if(tickets.some(t=>(t.status==="analizando"&&!t.retryable)||(["generando_borrador","en_evaluación"].includes(t.status)&&!t.handoff?.part3&&!t.retry_response)))timer=setTimeout(refresh,1800);
    }catch(e){if(!stopped){alert.textContent=e.message;timer=setTimeout(refresh,5000);}}
  }
  async function submit(path,body){
    send.disabled=true;
    try{
      const t=await api(path,{method:"POST",body});
      if(stopped)return;
      alert.textContent="Ticket recibido · "+t.ticket_id;
      form.reset();
      await refresh();
    }catch(e){alert.textContent=e.message;}
    finally{send.disabled=false;}
  }
  form.onsubmit=e=>{
    e.preventDefault();
    const body=new FormData();
    body.append("file",input.files[0]);
    submit("",body);
  };
  refresh();
  return ()=>{stopped=true;clearTimeout(timer);};
}
