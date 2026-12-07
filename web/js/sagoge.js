/* SAgoge 탭 */
const split=x=>x.used==null?"학습 여부 확인 전":x.used?"SAgoge-train":"SAgoge-others";
async function loadG(){const q={bench:$("g-bench").value,task:$("g-task").value,stage:$("g-stage").value,used:$("g-used").value,q:$("g-q").value,n:$("g-n").value,page:st.g.page};
 $("status").textContent="불러오는 중…";const r=await api("/api/sagoge",q);$("status").textContent="";const g=$("g-grid");g.innerHTML="";
 if(r.error){g.innerHTML=`<p class="empty">${r.error}</p>`;return}
 const m=r.meta||{};$("g-count").innerHTML=`원본 <b>${m.total?K(m.total):"?"}</b>개 중 표본 <b>${K(m.sampled||0)}</b>개 · 조건에 맞는 것 <b>${K(r.total)}</b>개`;
 if(!r.items.length)g.innerHTML=`<p class="empty">표본이 없습니다 (preprocess/sample_sagoge.py 로 만들어야 합니다: ${q.bench}/${q.task}/${q.stage})</p>`;
 for(const x of r.items){const c=document.createElement("div");c.className="card";const u=svgUrl(x.svg);
  const open=()=>showDlg({src:u,title:x.id,ins:x.instruction,text:x.svg,meta:`${split(x)} · ${x.stage} · ${K(x.svg.length)} 글자`});
  if(x.image){const p=document.createElement("div");p.className="pair";p.appendChild(img(file(x.image),"입력 그림",()=>showDlg({src:file(x.image),title:x.id+" · 입력 그림",ins:x.instruction,text:x.svg,meta:"img2svg 입력 (SAgoge media)"})));p.appendChild(img(u,"정답 SVG",open));c.appendChild(p)}
  else c.appendChild(img(u,"정답 SVG",open));
  const me=document.createElement("div");me.className="meta";me.innerHTML=`<span>${x.id.split("_").pop()}</span><span class="badge ${x.used?"":"bad"}">${split(x)}</span>`;c.appendChild(me);
  const t=document.createElement("div");t.className="txt";t.textContent=x.instruction;t.onclick=()=>t.classList.toggle("open");c.appendChild(t);g.appendChild(c)}
 const last=Math.max(1,Math.ceil(r.total/r.n));$("g-page").textContent=`${r.page} / ${last}`;$("g-prev").disabled=r.page<=1;$("g-next").disabled=r.page>=last;st.g.last=last}
for(const id of["g-bench","g-task","g-stage","g-used","g-n"])$(id).onchange=()=>{st.g.page=1;loadG()};
$("g-q").onkeydown=e=>{if(e.key==="Enter"){st.g.page=1;loadG()}};
$("g-prev").onclick=()=>{st.g.page--;loadG()};$("g-next").onclick=()=>{st.g.page++;loadG()};
