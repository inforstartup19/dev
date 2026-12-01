/* Real identity and local demonstrations are deliberately separate experiences. */
(()=>{
 const methods=[
  {id:'google',icon:'google',name:'Google',label:'Correu i serveis en línia'},
  {id:'github',icon:'github',name:'GitHub',label:'Compte de desenvolupament'},
  {id:'azure',icon:'microsoft',name:'Microsoft',label:'Correu i ofimàtica'},
  {id:'apple',icon:'apple',name:'Apple',label:'Serveis del dispositiu'}
 ];
 const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 let auth,loading,checked=false,enabled={},account=null,busy=false,message='',previousRoute='campus',returnRoute='campus';
 const isLogin=()=>['login','espai'].includes(location.hash.slice(1));
 function update(){if(isLogin())render();}
 async function initialize(){
  try{
   auth=await QuelcomSession.ready(routes);
   // The per-tab return map contains route names only, never draft contents or roles.
   sessionStorage.setItem('quelcom.auth.routes',JSON.stringify(Object.fromEntries(Object.keys(routes).map(k=>[k,true]))));
   returnRoute='campus';auth.remember('campus');
   account=await auth.user(); enabled=await auth.settings();
  }catch{message='No podem comprovar la connexió. Recarrega la pàgina per tornar-ho a provar. Campus requereix una sessió verificada.';}
  checked=true;update();
 }
 function providerButtons(){
  return methods.map(({id,icon,name,label})=>{
   const available=Boolean(enabled[id]);
   const status=!checked?'Comprovant':available?'':'En preparació';
   return `<button type="button" data-ql-provider="${id}" ${!available||busy?'disabled':''}>
    <span class="ql-icon ql-icon--${id}"><img src="assets/providers/${icon}.svg" width="22" height="22" alt="${name}" decoding="async"></span>
    <strong>${label}</strong>${status?`<small>${status}</small>`:''}</button>`;
  }).join('');
 }
 function signedIn(target,label){
  return `<h2>El meu compte</h2><p class="ql-subtitle">Sessió iniciada com a <strong class="ql-account-email">${escape(account.email||'')}</strong></p>
   <a class="ql-primary" href="#${target}">Continua a ${label}</a>
   <p class="ql-help">Les assignacions del pilot determinen quins treballs pots consultar.</p>
   <button type="button" class="ql-secondary" id="ql-logout" ${busy?'disabled':''}>Tanca la sessió en aquest navegador</button>`;
 }
 function signIn(){
  const available=Object.values(enabled).some(Boolean);
  return `<h2>Inicia sessió</h2><p class="ql-subtitle">Tria el compte que ha rebut la invitació al Campus.</p>
   <div class="ql-methods">${providerButtons()}</div>
   <form id="ql-email"><label for="ql-email-address">O continua amb correu electrònic${enabled.email?'<span class="required-mark" aria-hidden="true">*</span>':''}</label>
    <div class="ql-email-row"><input id="ql-email-address" type="email" name="email" autocomplete="email" placeholder="tu@universitat.cat" required ${!enabled.email?'disabled':''}>
    <button type="submit" ${!enabled.email||busy?'disabled':''}>Envia l’enllaç</button></div>
    <small>Obre l’enllaç en aquest mateix navegador.</small></form>
   ${checked&&!available?'<p class="ql-help">Encara no hi ha cap mètode d’accés disponible.</p>':''}`;
 }
 function page(){
  const target=QuelcomAuth.destination(returnRoute,routes), label=escape(routes[target]?.[0]||'Campus');
  return `<section class="ql-page" aria-labelledby="ql-title"><div class="ql-frame">
   <a class="ql-back" href="#entrada">Entrada a Quelcom</a>
   <div class="ql-layout"><div class="ql-story"><h1 id="ql-title">El teu espai a <em>Quelcom</em></h1>
    <p>Els teus treballs es desen a Quelcom. L’accés a cada treball depèn de la teva invitació i de les assignacions del Campus.</p>
    <div class="ql-context"><span>Destinació</span><strong>${label}</strong></div>
   </div><div class="ql-panel">${account?signedIn(target,label):signIn()}
    <p id="ql-feedback" role="status" aria-live="polite">${escape(message)}</p>
   </div></div></div></section>`;
 }
 routes.login=['Accés a Quelcom',page];routes.espai=['Accés a Quelcom',page];routes['espai-demo']=['Demostració local',workspaceHome];
 const previous=render;
 render=function(){
  const key=location.hash.slice(1);
  if(isLogin()){
   try{returnRoute=QuelcomAuth.destination(sessionStorage.getItem('quelcom.auth.return')||previousRoute,routes);}catch{}
   previousRoute=key;
  }else previousRoute=QuelcomAuth.destination(key,routes);
  previous();document.body.classList.toggle('quelcom-login',isLogin());
  if(isLogin()){document.querySelectorAll('.dimension-guide').forEach(el=>el.remove());if(!loading)loading=initialize();}
 };
 async function act(action){if(busy||!auth)return;busy=true;message='Un moment…';update();try{await action();message='';}catch{message='No s’ha pogut completar l’accés. Torna-ho a provar o escull una altra opció disponible.';}finally{busy=false;update();}}
 document.addEventListener('click',event=>{
  const button=event.target.closest('[data-ql-provider],#ql-logout');if(!button||button.disabled)return;
  if(button.id==='ql-logout')act(async()=>{await auth.logout();account=null;QuelcomSession.clear();loading=null;});
  else act(()=>auth.oauth(button.dataset.qlProvider));
 });
 document.addEventListener('submit',event=>{if(event.target.id!=='ql-email')return;event.preventDefault();if(!enabled.email)return;const address=new FormData(event.target).get('email');act(async()=>{await auth.email(address);setTimeout(()=>{message='Si el compte té accés, rebràs un enllaç. Revisa el correu i obre’l en aquest navegador.';update();},0);});});
 render();
})();
