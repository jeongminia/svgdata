/* ours300K 탭: 우리 학습 데이터 300K. 카드마다 SAgoge 원본 SVG | ours300K 답, 과제 · 구간별 개수 표 */
st.u={page:1,bin:""};
const UT={img2svg:"img2svg",text2svg:"text2svg"};
const body=a=>a?a.slice(a.indexOf("<svg")):"";
function drawU(n,meta){const t=$("u-table"),bins=meta.bins||[],pct=meta.sarena_pct||[];t.innerHTML="";
 const tot=k=>Object.values(n[k]||{}).reduce((a,b)=>a+b,0),cnt=(k,b)=>(n[k]||{})[b]||0;
 const tr=t.insertRow();for(const h of["구간 (path 수)","SArena 비율",...Object.values(UT).map(x=>x+" 개수 (비율)"),"합계"]){const c=document.createElement("th");c.textContent=h;tr.appendChild(c)}
 const cell=(r,txt,b,title)=>{const e=document.createElement("button");e.textContent=txt;e.title=title;e.setAttribute("aria-pressed",st.u.bin===b);e.onclick=()=>{st.u.bin=st.u.bin===b?"":b;st.u.page=1;loadU()};r.insertCell().appendChild(e)};
 bins.forEach((lb,b)=>{const r=t.insertRow();r.insertCell().textContent=lb;r.insertCell().textContent=(pct[b]||0).toFixed(1)+"%";
  for(const k of Object.keys(UT)){const v=cnt(k,b),s=tot(k);cell(r,`${v.toLocaleString()} (${s?(100*v/s).toFixed(1):"0.0"}%)`,String(b),`${lb} 구간 · ${k} 보기`)}
  cell(r,Object.keys(UT).reduce((a,k)=>a+cnt(k,b),0).toLocaleString(),String(b),`${lb} 구간 보기`)});
 const r=t.insertRow();r.insertCell().textContent="합계";r.insertCell().textContent="100%";for(const k of Object.keys(UT))r.insertCell().textContent=tot(k).toLocaleString();
 r.insertCell().textContent=Object.keys(UT).reduce((a,k)=>a+tot(k),0).toLocaleString()}
async function loadU(){const me=st.u.req=(st.u.req||0)+1;$("status").textContent="불러오는 중…";
 const q={bench:$("u-bench").value,task:$("u-task").value,split:$("u-split").value,bin:st.u.bin,replaced:$("u-rep").checked?"1":"",q:$("u-q").value.trim(),sort:$("u-sort").value,dir:$("u-dir").value,n:$("u-n").value,page:st.u.page};
 const r=await api("/api/ours",q);if(me!==st.u.req)return;$("status").textContent="";const g=$("u-grid");g.innerHTML="";
 if(r.error){g.innerHTML=`<p class="empty">${r.error}</p>`;return}
 const m=r.meta||{};$("u-stale").hidden=!r.stale||!r.stale.length;if(r.stale&&r.stale.length)$("u-stale").textContent=`색인을 만든 뒤 데이터 파일이 바뀌었습니다 (${r.stale.join(", ")}). python3 -m preprocess.ours_index 로 색인을 다시 만들어야 맞는 문항이 보입니다.`;
 if(!m.bins){g.innerHTML=`<p class="empty">색인이 없습니다. python3 -m preprocess.ours_index 를 먼저 실행해야 합니다.</p>`;return}
 drawU(r.counts||{},m);const bl=st.u.bin===""?"전 구간":`${m.bins[+st.u.bin]} 구간`;
 $("u-count").innerHTML=`${bl} <b>${r.total.toLocaleString()}</b>개 · 바꿔 넣은 문항 ${m.replaced||0}개 · 색인 ${m.built||"?"}`;
 for(const x of r.items){const c=document.createElement("div"),p=document.createElement("div");c.className="card";p.className="pair";
  const info=`${x.split} · ${m.bins[x.bin]} 구간 · path ${x.paths} · 부품 ${x.parts} · 답 ${K(x.tok)} 토큰 · SSIM ${x.ssim.toFixed(3)}${x.replaced?" · 바꿔 넣은 문항":""}`;
  const raw=x.raw_svg?svgUrl(x.raw_svg):null,ans=x.answer?svgUrl(body(x.answer)):null;
  p.appendChild(img(raw,"원본",()=>showDlg({src:raw,title:x.id+" · SAgoge 원본",ins:x.ins,text:x.raw_svg,meta:`원본 SVG ${K(x.raw_svg.length)} 글자`})));
  p.appendChild(img(ans,"ours",()=>showDlg({src:ans,title:x.id+" · ours300K 답",ins:x.ins,text:x.answer,meta:info})));c.appendChild(p);
  const me=document.createElement("div");me.className="meta";const add=(t,k)=>{const e=document.createElement("span");e.textContent=t;if(k)e.className=k;me.appendChild(e)};
  add(`${x.task} ${x.id.split("_").pop()}`);add(x.split,x.split==="val"?"badge bad":"badge");add(`${m.bins[x.bin]}`);add(`p${x.paths} · g${x.parts}`);add(`${K(x.tok)}tok`);add(`S ${x.ssim.toFixed(3)}`);if(x.replaced)add("바꿔 넣음","badge bad");c.appendChild(me);
  if(x.ins){const t=document.createElement("div");t.className="txt";t.textContent=x.ins;t.onclick=()=>t.classList.toggle("open");c.appendChild(t)}g.appendChild(c)}
 if(!r.items.length)g.innerHTML=`<p class="empty">조건에 맞는 문항이 없습니다</p>`;
 const last=Math.max(1,Math.ceil(r.total/r.n));$("u-page").textContent=`${r.page} / ${last}`;$("u-prev").disabled=r.page<=1;$("u-next").disabled=r.page>=last;st.u.last=last}
$("u-bench").onchange=()=>{st.u.page=1;st.u.bin="";loadU()};
for(const id of["u-task","u-split","u-rep","u-sort","u-dir","u-n"])$(id).onchange=()=>{st.u.page=1;loadU()};
$("u-q").onkeydown=e=>{if(e.key==="Enter"){st.u.page=1;loadU()}};
$("u-prev").onclick=()=>{st.u.page--;loadU()};$("u-next").onclick=()=>{st.u.page++;loadU()};columns("u-cols","u-grid");
