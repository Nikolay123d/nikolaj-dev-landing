"use strict";
(()=>{
 const modal=document.querySelector("#downloadDialog"), form=document.querySelector("#agreement");
 const box=document.querySelector("#allowStats"), choice=document.querySelector("#statsChoice");
 const terms=document.querySelector("#acceptTerms"), build=document.querySelector("#chosenBuild");
 function privateMode(){return navigator.globalPrivacyControl||navigator.doNotTrack==="1"||window.doNotTrack==="1"}
 let link;
 function open(a){
   if(modal.open||a.getAttribute("aria-busy")==="true")return;
   link=a;form.reset();terms.checked=false;box.checked=false;
   const file=a.dataset.astraDownload.split("/").pop();
   build.textContent=({win:"Windows x64 · EXE",linux:"Ubuntu 24.04 · DEB"})[a.dataset.os]||
     (file.endsWith(".deb")?"Ubuntu · RC3 для Dot":file.includes("Chess")?"Шахматы · ZIP":"Исходники Linux · ZIP");
   choice.hidden=!a.dataset.os||!!privateMode()||!window.fetch||!URL.createObjectURL;
   modal.showModal();terms.focus();
 }
 for(const a of document.querySelectorAll("a[data-astra-download]")){
   a.addEventListener("click",ev=>{ev.preventDefault();open(a)});
   a.addEventListener("keydown",ev=>{
     if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();open(a)}
   });
 }
 document.querySelector("#closeGate").onclick=()=>modal.close();
 form.onsubmit=ev=>{
   ev.preventDefault();
   if(!link||!terms.checked||!modal.open)return;
   const detail={link,stats:!choice.hidden&&box.checked&&!privateMode()};
   modal.close();
   document.dispatchEvent(new CustomEvent("astra-download",{detail}));
 };
 window.addEventListener("pagehide",()=>{modal.close();form.reset()});
})();
