const agentConfig = {
  curriculum:{title:"Curriculum plan",heading:"Plan a learning journey",description:"Turn a subject and topic into a structured lesson plan.",formTitle:"Build a curriculum plan",formDescription:"Share the learning context and lesson duration.",fields:["durationField"],button:"Generate lesson plan"},
  content:{title:"Learning content",heading:"Create learning content",description:"Generate clear, level-appropriate materials for your learners.",formTitle:"Create study material",formDescription:"Provide the topic and optional lesson outline.",fields:["lessonField","contentField"],button:"Generate learning content"},
  assessment:{title:"Assessment",heading:"Design an assessment",description:"Create relevant questions, answer keys, and explanations.",formTitle:"Build an assessment",formDescription:"Add learning material to keep questions on topic.",fields:["contentField","questionField"],button:"Generate assessment"},
  review:{title:"Quality review",heading:"Educational content review",description:"Check lesson plans, learning material, and assessments for clarity and quality.",formTitle:"Review learning materials",formDescription:"Provide the materials you want the educational review agent to evaluate.",fields:["lessonField","contentField","assessmentField"],button:"Run quality review"}
};
let activeAgent="review";
const form=document.querySelector("#agentForm");
const submitButton=form.querySelector('button[type="submit"]');
const emptyState=document.querySelector("#emptyState");
const outputState=document.querySelector("#outputState");
const errorState=document.querySelector("#errorState");

function formatResult(result){
  if(typeof result==="string")return result;
  if(Array.isArray(result))return result.map(function(item){
    if(typeof item==="string")return item;
    if(item&&typeof item.text==="string")return item.text;
    return JSON.stringify(item,null,2);
  }).join("\n\n");
  if(result&&typeof result.text==="string")return result.text;
  if(result&&Array.isArray(result.content))return formatResult(result.content);
  return result==null?"No result was returned.":JSON.stringify(result,null,2);
}

function selectAgent(key){
  activeAgent=key;
  const config=agentConfig[key];
  document.querySelectorAll(".nav-item").forEach(function(item){item.classList.toggle("active",item.dataset.agent===key)});
  document.querySelector("#crumbAgent").textContent=config.title;
  document.querySelector("#pageTitle").textContent=config.heading;
  document.querySelector("#pageIntro").textContent=config.description;
  document.querySelector("#formTitle").textContent=config.formTitle;
  document.querySelector("#formDescription").textContent=config.formDescription;
  document.querySelector("#submitLabel").textContent=config.button;
  ["lessonField","contentField","assessmentField","durationField","questionField"].forEach(function(id){document.querySelector("#"+id).hidden=!config.fields.includes(id)});
  emptyState.hidden=false;outputState.hidden=true;errorState.hidden=true;
}
document.querySelectorAll(".nav-item").forEach(function(item){item.addEventListener("click",function(){selectAgent(item.dataset.agent)})});

form.addEventListener("submit",async function(event){
  event.preventDefault();submitButton.disabled=true;submitButton.querySelector("#submitLabel").textContent="Working…";emptyState.hidden=true;outputState.hidden=true;errorState.hidden=true;
  try{
    const fields=Object.fromEntries(new FormData(form).entries());
    const response=await fetch("/api/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({agent:activeAgent,fields:fields})});
    const data=await response.json();
    if(!response.ok)throw Object.assign(new Error(data.error||"The request could not be completed."),{code:data.code});
    document.querySelector("#outputAgent").textContent=data.agent;document.querySelector("#outputText").textContent=formatResult(data.result);outputState.hidden=false;document.querySelector("#connectionState").textContent="Connected";
  }catch(error){
    const isUnavailable=/temporarily unavailable|service unavailable|\b503\b/i.test(error.message);
    const isTimeout=error.code==="DEADLINE_EXCEEDED"||/deadline_exceeded|\b504\b|timed out/i.test(error.message);
    document.querySelector("#errorTitle").textContent=error.code==="RESOURCE_EXHAUSTED"?"Gemini daily quota reached":isUnavailable?"Gemini is temporarily unavailable":isTimeout?"Gemini request timed out":"Generation needs attention";
    document.querySelector("#errorText").textContent=error.message;errorState.hidden=false;document.querySelector("#connectionState").textContent=error.code==="RESOURCE_EXHAUSTED"?"Daily limit reached":isUnavailable?"Provider unavailable":isTimeout?"Provider response delayed":"Check configuration";
  }finally{submitButton.disabled=false;submitButton.querySelector("#submitLabel").textContent=agentConfig[activeAgent].button}
});
document.querySelector("#copyButton").addEventListener("click",async function(){
  const button=this;
  try{await navigator.clipboard.writeText(document.querySelector("#outputText").textContent);button.textContent="Copied";setTimeout(function(){button.textContent="Copy"},1500)}
  catch(_error){button.textContent="Select text to copy"}
});
selectAgent("review");
fetch("/api/status")
  .then(function(response) { return response.json(); })
  .then(function(status) {
    document.querySelector("#connectionState").textContent = status.configured ? "Key detected" : "Add API key";
  })
  .catch(function() {
    document.querySelector("#connectionState").textContent = "Server unavailable";
  });

