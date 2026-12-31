/* Closing the final tool page stops only its own managed local server. */
(function(root){
 'use strict';
 const page=root.ReviewUtils.randomId();let timer=null,connected=false,active=true,pending=false;
 function start(){if(timer===null)timer=root.setInterval(()=>ping(connected?'ping':'connect'),3000);}
 function send(action){
  const headers={'Content-Type':'application/json'},csrf=document.cookie.split('; ').find(cookie=>cookie.startsWith('tool3d_csrf='));
  if(csrf)headers['X-CSRF-Token']=decodeURIComponent(csrf.slice('tool3d_csrf='.length));
  return fetch('/api/app-lifetime',{method:'POST',headers,body:JSON.stringify({page,action}),keepalive:true,credentials:'same-origin'});
 }
 async function ping(action='ping'){
  if(!active||pending)return;pending=true;
  try{const response=await send(action);
   if(!response.ok)return;const result=await response.json();connected=result.managed===true;
   if(!connected&&timer!==null){root.clearInterval(timer);timer=null;}
  }catch(error){}finally{pending=false;}
 }
  function disconnect(){
   active=false;
   if(timer!==null)root.clearInterval(timer);timer=null;
   send('disconnect').catch(()=>{});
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
