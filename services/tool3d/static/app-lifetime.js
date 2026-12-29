/* Closing the final tool page stops only its own managed local server. */
(function(root){
 'use strict';
 const page=root.ReviewUtils.randomId();let timer=null,connected=false,active=true,pending=false;
 function start(){if(timer===null)timer=root.setInterval(()=>ping(connected?'ping':'connect'),3000);}
 async function ping(action='ping'){
  if(!active||pending)return;pending=true;
  try{const response=await fetch('/api/app-lifetime',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({page,action}),keepalive:true});
   if(!response.ok)return;const result=await response.json();connected=result.managed===true;
   if(!connected&&timer!==null){root.clearInterval(timer);timer=null;}
  }catch(error){}finally{pending=false;}
 }
  function disconnect(){
   active=false;
   if(timer!==null)root.clearInterval(timer);timer=null;
   const body=JSON.stringify({page,action:'disconnect'});
   if(!navigator.sendBeacon?.('/api/app-lifetime',new Blob([body],{type:'application/json'})))
    fetch('/api/app-lifetime',{method:'POST',headers:{'Content-Type':'application/json'},body,keepalive:true}).catch(()=>{});
  }
 root.addEventListener('pagehide',event=>{
  if(event.persisted)return; // Back/forward cache keeps this tool page alive.
   disconnect();
 });
 root.addEventListener('pageshow',()=>{active=true;start();void ping('connect');});
 document.addEventListener('visibilitychange',()=>ping(connected?'ping':'connect'));
  root.AppLifetime={disconnect};
 start();void ping('connect');
})(window);
