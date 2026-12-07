/* 겹친 데이터 탭: SArena 정답과 SAgoge 그림을 나란히 · 종류와 겹친 방식으로 나눔 */
st.o={page:1,bench:"",kind:""};
const OB={icon:"아이콘",illustration:"일러스트"},OK={file:"파일 · SVG 글자가 같음",draw:"그리면 같음",edit:"편집 · 이해 데이터에만 있음"};
function drawO(n){const t=$("o-table"),sum=(b,k)=>(b?[b]:Object.keys(OB)).reduce((a,x)=>a+(k?[k]:Object.keys(OK)).reduce((c,y)=>c+((n[x]||{})[y]||0),0),0);t.innerHTML="";
 const tr=t.insertRow();for(const h of["",...Object.values(OK),"합계"]){const c=document.createElement("th");c.textContent=h;tr.appendChild(c)}
 for(const b of[...Object.keys(OB),""]){const r=t.insertRow();r.insertCell().textContent=OB[b]||"합계";
  for(const k of[...Object.keys(OK),""]){const e=document.createElement("button");e.textContent=sum(b,k).toLocaleString();e.title=`${OB[b]||"전체"} · ${OK[k]||"모든 방식"} 보기`;const on=st.o.bench===b&&st.o.kind===k;e.setAttribute("aria-pressed",on);e.onclick=()=>{st.o.bench=b;st.o.kind=k;st.o.page=1;loadO()};r.insertCell().appendChild(e)}}}
async function loadO(){const me=st.o.req=(st.o.req||0)+1;$("status").textContent="불러오는 중…";
 const r=await api("/api/overlap",{bench:st.o.bench,kind:st.o.kind,task:$("o-task").value,trained:$("o-trained").value,q:$("o-q").value.trim(),n:$("o-n").value,page:st.o.page});
 if(me!==st.o.req)return;$("status").textContent="";const g=$("o-grid");g.innerHTML="";if(r.error){g.innerHTML=`<p class="empty">${r.error}</p>`;return}
 drawO(r.counts);$("o-count").innerHTML=`${OB[st.o.bench]||"전체"} · ${OK[st.o.kind]||"모든 방식"} <b>${r.total.toLocaleString()}</b>개`;
 for(const x of r.items){const s=x.sagoge,c=document.createElement("div"),p=document.createElement("div"),where=s.id||x.edit.join("\n");c.className="card";p.className="pair";
  p.appendChild(img(file(x.gt_image),"SArena",()=>showDlg({src:file(x.gt_image),title:`SArena ${OB[x.bench]} #${x.id} (${x.tasks.join(" · ")})`,ins:x.instruction,text:x.gt_svg_text,meta:"SArena 정답"})));
  p.appendChild(img(svgUrl(s.svg),"SAgoge",()=>showDlg({src:svgUrl(s.svg),title:s.id||"SAgoge 편집 · 이해 데이터",ins:s.instruction,text:s.svg,meta:s.id?`같은 그림인 SAgoge 생성 문항 ${x.n_sagoge}개: ${x.sagoge_ids.join(", ")}${x.n_sagoge>x.sagoge_ids.length?" …":""}`:x.edit.join(", ")})));c.appendChild(p);
  const m=document.createElement("div");m.className="meta";const add=(t,k)=>{const e=document.createElement("span");e.textContent=t;if(k)e.className=k;m.appendChild(e)};
  add(`${OB[x.bench]} #${x.id}`);if(x.tasks.length<2)add(x.tasks[0]+" 만");add(OK[x.kind]);if(x.scaleup)add("scaleup 학습","badge bad");if(x.used)add("다른 실험 학습","badge bad");c.appendChild(m);
  const t=document.createElement("div");t.className="txt";t.textContent=x.instruction;t.title=where;t.onclick=()=>t.classList.toggle("open");c.appendChild(t);g.appendChild(c)}
 if(!r.items.length)g.innerHTML=`<p class="empty">조건에 맞는 문항이 없습니다</p>`;
 const last=Math.max(1,Math.ceil(r.total/r.n));$("o-page").textContent=`${r.page} / ${last}`;$("o-prev").disabled=r.page<=1;$("o-next").disabled=r.page>=last;st.o.last=last}
for(const id of["o-task","o-trained","o-n"])$(id).onchange=()=>{st.o.page=1;loadO()};
$("o-q").onkeydown=e=>{if(e.key==="Enter"){st.o.page=1;loadO()}};
$("o-prev").onclick=()=>{st.o.page--;loadO()};$("o-next").onclick=()=>{st.o.page++;loadO()};columns("o-cols","o-grid");
