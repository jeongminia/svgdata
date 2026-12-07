/* 데이터 고르기 탭: 그룹 · 거르기 · 카드 눌러 담기 · 저장 */
st.p={page:1,gid:0,items:[],picked:new Set(),last:1,anchor:null};
const post=async(p,b)=>{const r=await fetch(p,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}).then(r=>r.json());if(r.error)throw new Error(r.error);return r};
const say=t=>{$("p-msg").textContent=t};
const attempt=f=>async(...a)=>{try{await f(...a)}catch(e){say("실패: "+e.message)}};
async function loadGroups(){const gs=await api("/api/groups",{});if(gs.error)throw new Error(gs.error);st.p.groups=gs;
 const want=st.p.gid||Number(localStorage.getItem("svgdata-gid"));st.p.gid=(gs.find(g=>g.gid===want)||gs[0]||{gid:0}).gid;
 const s=$("p-group");s.innerHTML="";if(!gs.length)s.add(new Option("그룹 없음 — 먼저 만드세요",0));for(const g of gs)s.add(new Option(`${g.name} (${g.n}개)`,g.gid));s.value=st.p.gid;
 for(const id of["p-rename","p-delete","p-save","p-addall","p-delall"])$(id).disabled=!st.p.gid}
function setCount(n){const g=st.p.groups.find(g=>g.gid===st.p.gid);if(!g)return;g.n=n;$("p-group").selectedOptions[0].textContent=`${g.name} (${n}개)`}
function paint(){[...$("p-grid").children].forEach((c,i)=>{const x=st.p.items[i];if(x){const on=st.p.picked.has(x.id);c.classList.toggle("picked",on);c.setAttribute("aria-pressed",on)}})}
async function setPicks(ids,on){const gid=st.p.gid;if(!gid){say("먼저 그룹을 만드세요.");$("p-name").focus();return}
 ids=ids.filter(i=>st.p.picked.has(i)!==on);if(!ids.length)return;const mark=v=>{for(const i of ids)v?st.p.picked.add(i):st.p.picked.delete(i);paint()};mark(on);
 try{const r=await post("/api/pick",{gid,ids,on});if(gid===st.p.gid){setCount(r.n);say(`${ids.length}개 ${on?"담음":"뺌"}`)}}catch(e){if(gid===st.p.gid)mark(!on);say("저장하지 못했습니다: "+e.message)}}
function clickCard(i,shift){const x=st.p.items[i],on=!st.p.picked.has(x.id);
 if(shift&&st.p.anchor!=null){const [a,b]=[st.p.anchor,i].sort((p,q)=>p-q);setPicks(st.p.items.slice(a,b+1).map(x=>x.id),on)}else setPicks([x.id],on);st.p.anchor=i}
async function loadP(){const seq=st.p.seq=(st.p.seq||0)+1;await loadGroups();const all=$("p-show").value==="picked";for(const id of["p-bench","p-task","p-stage"])$(id).disabled=all;
 if($("p-bench").value==="illustration")$("p-stage").value="stage2";$("p-stage").options[0].disabled=$("p-bench").value==="illustration";
 const r=await api("/api/pool",{bench:$("p-bench").value,task:$("p-task").value,stage:$("p-stage").value,used:$("p-used").value,show:$("p-show").value,min_el:$("p-min").value,max_el:$("p-max").value,q:$("p-q").value,n:$("p-n").value,page:st.p.page,gid:st.p.gid});
 if(seq!==st.p.seq)return;if(r.error)throw new Error(r.error);
 const last=Math.max(1,Math.ceil(r.total/r.n));if(st.p.page>last){st.p.page=last;return loadP()}
 st.p.items=r.items;st.p.picked=new Set(r.picked);st.p.anchor=null;st.p.last=last;const g=$("p-grid");g.innerHTML="";
 $("p-count").innerHTML=`조건에 맞는 것 <b>${K(r.total)}</b>개`;
 r.items.forEach((x,i)=>{const c=document.createElement("div");c.className="card pick";c.tabIndex=0;c.setAttribute("role","button");const u=svgUrl(x.svg);
  c.onclick=e=>clickCard(i,e.shiftKey);c.onkeydown=e=>{if(e.target===c&&(e.key===" "||e.key==="Enter")){e.preventDefault();clickCard(i,e.shiftKey)}};
  c.appendChild(img(u));const t=document.createElement("span");t.className="tick";t.textContent="✓";c.appendChild(t);
  const z=document.createElement("button");z.className="b zoom";z.textContent="크게";z.onclick=e=>{e.stopPropagation();showDlg({src:u,title:x.id,ins:x.instruction,text:x.svg,meta:`${split(x)} · ${x.stage} · 요소 ${x.n_el}개`})};c.appendChild(z);
  const m=document.createElement("div");m.className="meta";const a=document.createElement("span"),b=document.createElement("span");a.textContent=`요소 ${x.n_el}개`;b.textContent=split(x);b.className="badge"+(x.used?"":" bad");m.append(a,b);c.appendChild(m);
  if(all){const k=document.createElement("div");k.className="cap";k.textContent=`${x.bench==="icon"?"아이콘":"일러스트"} · ${x.task} · ${x.stage}`;c.appendChild(k)}
  const d=document.createElement("div");d.className="txt";d.textContent=x.instruction;d.title=x.instruction;c.appendChild(d);g.appendChild(c)});
 if(!r.items.length)g.innerHTML=`<p class="empty">${all?"이 그룹에 고른 문항이 없습니다":"조건에 맞는 문항이 없습니다"}</p>`;
 paint();$("p-page").textContent=`${r.page} / ${last}`;$("p-prev").disabled=r.page<=1;$("p-next").disabled=r.page>=last}
const reloadP=attempt(loadP);const firstP=()=>{st.p.page=1;reloadP()};
for(const id of["p-bench","p-task","p-stage","p-used","p-show","p-min","p-max","p-n"])$(id).onchange=firstP;
$("p-q").onkeydown=e=>{if(e.key==="Enter")firstP()};
$("p-prev").onclick=()=>{st.p.page--;reloadP()};$("p-next").onclick=()=>{st.p.page++;reloadP()};
const useGroup=gid=>{st.p.gid=gid;localStorage.setItem("svgdata-gid",gid);firstP()};
$("p-group").onchange=()=>{say("");useGroup(Number($("p-group").value))};
$("p-create").onclick=attempt(async()=>{const name=$("p-name").value;const r=await post("/api/groups/create",{name});$("p-name").value="";say(`그룹 "${name.trim()}" 을 만들었습니다.`);useGroup(r.gid)});
$("p-name").onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing)$("p-create").click()};
const cur=()=>st.p.groups.find(g=>g.gid===st.p.gid);
$("p-rename").onclick=attempt(async()=>{const name=prompt("새 이름",cur().name);if(name==null)return;await post("/api/groups/rename",{gid:st.p.gid,name});await loadGroups();say("이름을 바꿨습니다.")});
$("p-delete").onclick=attempt(async()=>{const g=cur();if(!confirm(`그룹 "${g.name}" (${g.n}개) 을 지울까요?`))return;await post("/api/groups/delete",{gid:g.gid});say(`그룹 "${g.name}" 을 지웠습니다.`);useGroup(0)});
$("p-addall").onclick=()=>setPicks(st.p.items.map(x=>x.id),true);$("p-delall").onclick=()=>setPicks(st.p.items.map(x=>x.id),false);
$("p-save").onclick=attempt(async()=>{const r=await post("/api/groups/save",{gid:st.p.gid});say(`${r.n}개를 서버에 저장했습니다: ${r.path}`)});
/* 끌어서 여러 개 고르기: 사각형에 닿은 카드를 담는다. Alt 를 누르고 끌면 뺀다. 화면 어디서 시작해도 되고, 터치는 길게 누른 뒤 끈다 */
let drag=null,swallow=false;
function drawDrag(){const d=drag,x=d.cx+scrollX,y=d.cy+scrollY,l=Math.min(x,d.x),t=Math.min(y,d.y),r=Math.max(x,d.x),b=Math.max(y,d.y);
 Object.assign(d.box.style,{left:l+"px",top:t+"px",width:r-l+"px",height:b-t+"px"});
 d.hit=[];d.rects.forEach(([c,q],i)=>{const h=q.l<r&&q.r>l&&q.t<b&&q.b>t;if(h)d.hit.push(i);c.classList.toggle(d.on?"will-add":"will-del",h)});say(`${d.hit.length}개 ${d.on?"담는":"빼는"} 중…`)}
function startDrag(){const d=drag;d.rects=[...$("p-grid").querySelectorAll(".card")].map(c=>{const r=c.getBoundingClientRect();return[c,{l:r.left+scrollX,r:r.right+scrollX,t:r.top+scrollY,b:r.bottom+scrollY}]});
 d.box=document.createElement("div");d.box.className="marquee"+(d.on?"":" del");document.body.append(d.box);document.body.classList.add("dragging");swallow=true;drawDrag();requestAnimationFrame(scrollDrag)}
function scrollDrag(){if(!drag||!drag.box)return;const top=document.querySelector("header").getBoundingClientRect().bottom,e=40,v=drag.cy<top+e?-14:drag.cy>innerHeight-e?14:0;if(v){scrollBy(0,v);drawDrag()}requestAnimationFrame(scrollDrag)}
function endDrag(apply){const d=drag;drag=null;if(!d)return;clearTimeout(d.timer);if(!d.box)return;d.box.remove();document.body.classList.remove("dragging");for(const [c] of d.rects)c.classList.remove("will-add","will-del");
 say(apply?`${d.on?"새로 담을":"뺄"} 것이 없습니다.`:"끌기를 취소했습니다.");if(apply&&d.items===st.p.items)setPicks(d.hit.map(i=>d.items[i].id),d.on)}
addEventListener("pointerdown",e=>{swallow=false;endDrag(false);if(st.tab!=="select"||e.button||!e.isPrimary||e.shiftKey||$("dlg").open||e.target.closest("header,button,input,select,a,dialog")||e.clientX>=document.documentElement.clientWidth)return;
 drag={id:e.pointerId,touch:e.pointerType!=="mouse",x:e.pageX,y:e.pageY,cx:e.clientX,cy:e.clientY,on:!e.altKey,items:st.p.items,box:null,hit:[]};
 if(drag.touch)drag.timer=setTimeout(()=>{if(drag&&!drag.box)startDrag()},350)});
/* 글자 선택과 그림 끌기를 브라우저가 가로채지 않게 한다 */
addEventListener("mousedown",e=>{if(!drag||drag.touch)return;e.preventDefault();document.activeElement?.blur();e.target.closest?.(".card")?.focus({preventScroll:true})});
addEventListener("dragstart",e=>{if(st.tab==="select")e.preventDefault()});
addEventListener("contextmenu",e=>{if(drag&&drag.touch)e.preventDefault()});
addEventListener("touchmove",e=>{if(drag&&drag.box)e.preventDefault()},{passive:false});
addEventListener("pointermove",e=>{if(!drag||e.pointerId!==drag.id)return;drag.cx=e.clientX;drag.cy=e.clientY;
 if(!drag.box){const far=Math.hypot(e.pageX-drag.x,e.pageY-drag.y);if(drag.touch){if(far>10)endDrag(false);return}if(far<6)return;startDrag();try{document.documentElement.setPointerCapture(e.pointerId)}catch{}}
 drawDrag()});
addEventListener("pointerup",e=>{if(drag&&e.pointerId===drag.id)endDrag(true)});addEventListener("pointercancel",()=>endDrag(false));
addEventListener("keydown",e=>{if(e.key==="Escape")endDrag(false)});
addEventListener("click",e=>{if(swallow){swallow=false;e.stopPropagation();e.preventDefault()}},true);
