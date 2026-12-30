document.addEventListener("DOMContentLoaded", function () {
  const panel=document.getElementById("lunaPanel");
  const launcher=document.getElementById("lunaLauncher");
  const closeButton=document.getElementById("lunaClose");
  const minimizeButton=document.getElementById("lunaMinimize");
  const newChatButton=document.getElementById("lunaNewChat");
  const form=document.getElementById("lunaForm");
  const input=document.getElementById("lunaInput");
  const sendButton=document.getElementById("lunaSend");
  const messages=document.getElementById("lunaMessages");
  const welcome=document.getElementById("lunaWelcome");
  if(!panel||!launcher||!form||!input||!messages)return;

  let history=[];
  function openLuna(){
    panel.classList.add("is-open");
    panel.setAttribute("aria-hidden","false");
    launcher.setAttribute("aria-expanded","true");
    input.focus();
  }
  function closeLuna(){
    panel.classList.remove("is-open");
    panel.setAttribute("aria-hidden","true");
    launcher.setAttribute("aria-expanded","false");
    launcher.focus();
  }
  function resetChat(){
    history=[];
    messages.replaceChildren(welcome);
    welcome.hidden=false;
    input.value="";
    input.style.height="auto";
    input.focus();
  }
  function addMessage(role,text,retailers){
    const row=document.createElement("div");
    row.className="luna-message "+role;
    const bubble=document.createElement("div");
    bubble.className="bubble";
    String(text||"").split(/\n\s*\n/).forEach(function(part){
      const paragraph=document.createElement("div");
      paragraph.textContent=part;
      bubble.appendChild(paragraph);
    });
    if(Array.isArray(retailers)&&retailers.length){
      const links=document.createElement("div");
      links.className="luna-retailers";
      retailers.forEach(function(item){
        if(!item||!item.url||!/^https:\/\//i.test(item.url))return;
        const anchor=document.createElement("a");
        anchor.href=item.url;
        anchor.target="_blank";
        anchor.rel="noopener noreferrer";
        anchor.textContent="Search "+(item.name||"retailer")+" ↗";
        links.appendChild(anchor);
      });
      if(links.childNodes.length)bubble.appendChild(links);
    }
    row.appendChild(bubble);
    messages.appendChild(row);
    messages.scrollTop=messages.scrollHeight;
  }
  async function sendMessage(raw){
    const text=String(raw||"").trim();
    if(!text||sendButton.disabled)return;
    openLuna();
    welcome.hidden=true;
    addMessage("user",text);
    history.push({role:"user",content:text});
    input.value="";
    input.style.height="auto";
    sendButton.disabled=true;
    const typing=document.createElement("div");
    typing.className="luna-typing";
    typing.textContent="Luna is thinking…";
    messages.appendChild(typing);
    messages.scrollTop=messages.scrollHeight;
    try{
      const response=await fetch("/api/chat",{
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({messages:history,language:(document.getElementById("siteLanguage")||{}).value||"en"})
      });
      const data=await response.json();
      typing.remove();
      if(!response.ok)throw new Error(data.error||"Luna couldn't respond just now. Please try again.");
      addMessage("assistant",data.answer,data.retailers||[]);
      history.push({role:"assistant",content:data.answer});
      if(history.length>12)history=history.slice(-12);
    }catch(error){
      typing.remove();
      addMessage("assistant",error.message||"Something went wrong. Please try again.");
      history.pop();
    }finally{
      sendButton.disabled=false;
      input.focus();
    }
  }
  launcher.addEventListener("click",function(){if(panel.classList.contains("is-open"))closeLuna();else openLuna();});
  closeButton.addEventListener("click",closeLuna);
  minimizeButton.addEventListener("click",closeLuna);
  newChatButton.addEventListener("click",resetChat);
  form.addEventListener("submit",function(event){event.preventDefault();sendMessage(input.value);});
  input.addEventListener("input",function(){input.style.height="auto";input.style.height=Math.min(input.scrollHeight,95)+"px";});
  document.querySelectorAll("[data-luna-prompt]").forEach(function(button){
    button.addEventListener("click",function(){sendMessage(button.getAttribute("data-luna-prompt"));});
  });
  document.addEventListener("keydown",function(event){if(event.key==="Escape"&&panel.classList.contains("is-open"))closeLuna();});
  window.LUNELLE_OPEN_LUNA=function(prompt){openLuna();if(prompt)sendMessage(prompt);};
});