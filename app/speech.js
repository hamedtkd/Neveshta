"use strict";
(() => {
  const el=id=>document.getElementById(id);
  const dialog=el("speechDialog"), audio=el("speechAudio"), status=el("speechStatus");
  let url=null, pending=null, format="wav";
  const model=el("speechModel"), setup=el("speechSetup"), info=el("modelState");
  let checkId=0;
  function clearAudio(){
    audio.pause();
    audio.removeAttribute("src");
    audio.hidden=true;
    if(url)URL.revokeObjectURL(url);
    url=null;
    el("speechDownload").disabled=true;
  }
  async function checkModel(){
    const id=++checkId;
    setup.hidden=true;
    info.textContent="در حال بررسی فایل‌های مدل…";
    try {
      const r=await fetch("voice/status",{method:"POST",headers:{"X-Transcript":"voice","Content-Type":"application/json"},body:JSON.stringify({model:model.value})});
      if(!r.ok)throw Error();
      const {ready,presets}=await r.json();
      if(id!==checkId)return;
      if(model.value==="studio"){
        for(const option of el("studioVoice").options){
          if(option.value.startsWith("persian-"))option.disabled=!presets;
        }
      }
      setup.hidden=ready;
      info.textContent=ready ? "فایل‌های مدل نصب شده‌اند · پردازش روی همین رایانه" : "برای نصب اولیه به اینترنت و پایتون ۳٫۱۱ نیاز دارید.";
    } catch {
      if(id===checkId)info.textContent="وضعیت نصب مشخص نشد. می‌توانید تولید صدا را امتحان کنید.";
    }
  }
  function changeVoice(){
    const custom=model.value==="studio" && el("studioVoice").value==="reference";
    el("customVoice").hidden=!custom;
    el("speechReference").value="";
    el("speechConsent").checked=false;
    clearAudio();
    status.textContent="";
  }
  el("studioVoice").onchange=changeVoice;
  el("speechReference").onchange=()=>{el("speechConsent").checked=false;};
  model.onchange=()=>{
    const studio=model.value==="studio";
    el("speechReferenceRow").hidden=!studio;
    el("speechSpeedRow").hidden=studio;
    el("speechVoiceRow").hidden=studio;
    el("studioVoice").value="default";
    changeVoice();
    checkModel();
  };
  el("speechOpen").onclick=()=>{dialog.showModal();model.onchange();};
  dialog.addEventListener("close",()=>{++checkId;pending?.abort();clearAudio();});
  el("speechSetup").onclick=async()=>{
    el("speechSetup").disabled=true;
    try {const response=await fetch("voice/setup",{method:"POST",headers:{"X-Transcript":"voice","Content-Type":"application/json"},body:JSON.stringify({model:el("speechModel").value})});if(!response.ok)throw Error(await response.text());status.textContent="پنجره نصب باز شد؛ پس از اتمام، دوباره تلاش کنید.";}
    catch(e){status.textContent=e.message;}finally{el("speechSetup").disabled=false;}
  };
  el("speechGenerate").onclick=async()=>{
    if(pending)return;
    const text=el("speechText").value.trim(),speed=Number(el("speechSpeed").value);
    if(!text||(model.value==="fast" && (!Number.isFinite(speed)||speed<.7||speed>1.3))){status.textContent="متن و سرعت معتبر وارد کنید.";return;}
    clearAudio();
    pending=new AbortController();
    const controls=dialog.querySelectorAll("input,select,textarea,#speechGenerate");
    controls.forEach(c=>c.disabled=true);
    const started=Date.now();
    const update=()=>{status.textContent="در حال تولید صدا… "+Math.floor((Date.now()-started)/1000).toLocaleString("fa-IR")+" ثانیه";};
    update();
    const clock=setInterval(update,1000);
    try {
      const model=el("speechModel").value;
      const body={text,model,format:el("speechFormat").value,voice:el("speechVoice").value,speed:model==="studio"?1:speed};
      if(model==="studio"){
        body.emotion=Number(el("speechEmotion").value);
        body.device=el("speechDevice").value;
        body.voice=el("studioVoice").value;
      }
      if(model==="studio" && body.voice==="reference"){
        const ref=el("speechReference").files[0];
        if(!ref||ref.size>10000000||!el("speechConsent").checked)throw Error("فایل WAV معتبر و رضایت صاحب صدا ضروری است.");
        const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(",")[1]);reader.onerror=reject;reader.readAsDataURL(ref);});
        Object.assign(body,{reference:data,consent:true});
      }
      const r=await fetch("voice",{method:"POST",headers:{"X-Transcript":"voice","Content-Type":"application/json"},body:JSON.stringify(body),signal:pending.signal});
      if(!r.ok)throw Error(await r.text());
      if(url)URL.revokeObjectURL(url);format=body.format;url=URL.createObjectURL(await r.blob());audio.src=url;audio.hidden=false;el("speechDownload").disabled=false;status.textContent="آماده";
    }catch(e){if(e.name!=="AbortError")status.textContent=String(e.message);}
    finally{clearInterval(clock);pending=null;controls.forEach(c=>c.disabled=false);}
  };
  el("speechDownload").onclick=()=>{if(!url)return;const a=document.createElement("a");a.href=url;a.download="speech."+format;a.click();};
})();
