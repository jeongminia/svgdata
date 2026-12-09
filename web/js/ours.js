/* ours300K 탭: 우리 학습 데이터 300K. 카드마다 SAgoge 원본 SVG | ours300K 답 */
st.u={page:1};
const body=a=>a?a.slice(a.indexOf("<svg")):"";
async function loadU(){const me=st.u.req=(st.u.req||0)+1;$("status").textContent="불러오는 중…";
 const q={bench:$("u-bench").value,task:$("u-task").value,split:$("u-split").value,bin:$("u-bin").value,replaced:$("u-rep").checked?"1":"",q:$("u-q").value.trim(),sort:$("u-sort").value,dir:$("u-dir").value,n:$("u-n").value,page:st.u.page};
 const r=await api("/api/ours",q);if(me!==st.u.req)return;$("status").textContent="";const g=$("u-grid");g.innerHTML="";
 if(r.error){g.innerHTML=`<p class="empty">${r.error}</p>`;return}
 const m=r.meta||{};$("u-stale").hidden=!r.stale||!r.stale.length;if(r.stale&&r.stale.length)$("u-stale").textContent=`색인을 만든 뒤 데이터 파일이 바뀌었습니다 (${r.stale.join(", ")}). python3 -m preprocess.ours_index 로 색인을 다시 만들어야 맞는 문항이 보입니다.`;
 if(!m.bins){g.innerHTML=`<p class="empty">색인이 없습니다. python3 -m preprocess.ours_index 를 먼저 실행해야 합니다.</p>`;return}
 const sb=$("u-bin");if(sb.options.length!==m.bins.length+1){const v=sb.value;sb.length=1;m.bins.forEach((b,k)=>sb.add(new Option(b,k)));sb.value=v}
 const bl=sb.value===""?"전 구간":`${m.bins[+sb.value]} 구간`;
 $("u-count").innerHTML=`${bl} <b>${r.total.toLocaleString()}</b>개 · 바꿔 넣은 문항 ${m.replaced||0}개 · 색인 ${m.built||"?"}`;
 for(const x of r.items){const c=document.createElement("div"),p=document.createElement("div");c.className="card";p.className="pair";
  const info=`${x.split} · ${m.bins[x.bin]} 구간 · path ${x.paths} · 부품 ${x.parts} · 토큰 기존 ${x.raw_tok==null?"?":K(x.raw_tok)} > 우리 ${K(x.tok)} · SSIM ${x.ssim.toFixed(3)}${x.replaced?" · 바꿔 넣은 문항":""}`;
  const raw=x.raw_svg?svgUrl(x.raw_svg):null,ans=x.answer?svgUrl(body(x.answer)):null;
  p.appendChild(img(raw,"원본",()=>showDlg({src:raw,title:x.id+" · SAgoge 원본",ins:x.ins,text:x.raw_svg,meta:`원본 SVG ${K(x.raw_svg.length)} 글자`})));
  p.appendChild(img(ans,"ours",()=>showDlg({src:ans,title:x.id+" · ours300K 답",ins:x.ins,text:x.answer,meta:info})));c.appendChild(p);
  const me=document.createElement("div");me.className="meta";const add=(t,k)=>{const e=document.createElement("span");e.textContent=t;if(k)e.className=k;me.appendChild(e)};
  add(`${x.task} ${x.id.split("_").pop()}`);add(x.split,x.split==="val"?"badge bad":"badge");add(`p${x.paths} · g${x.parts}`);add(`S ${x.ssim.toFixed(3)}`);if(x.replaced)add("바꿔 넣음","badge bad");c.appendChild(me);
  const tk=document.createElement("div");tk.className="meta";tk.textContent=`기존 ${x.raw_tok==null?"?":K(x.raw_tok)} > 우리 ${K(x.tok)} 토큰`;tk.title="SAgoge 원본 SVG > ours300K 답 (학습 토크나이저로 셈)";c.appendChild(tk);
  if(x.ins){const t=document.createElement("div");t.className="txt";t.textContent=x.ins;t.onclick=()=>t.classList.toggle("open");c.appendChild(t)}g.appendChild(c)}
 if(!r.items.length)g.innerHTML=`<p class="empty">조건에 맞는 문항이 없습니다</p>`;
 const last=Math.max(1,Math.ceil(r.total/r.n));$("u-page").textContent=`${r.page} / ${last}`;$("u-prev").disabled=r.page<=1;$("u-next").disabled=r.page>=last;st.u.last=last}
$("u-bench").onchange=()=>{st.u.page=1;$("u-bin").value="";loadU()};
for(const id of["u-task","u-split","u-bin","u-rep","u-sort","u-dir","u-n"])$(id).onchange=()=>{st.u.page=1;loadU()};
$("u-q").onkeydown=e=>{if(e.key==="Enter"){st.u.page=1;loadU()}};
$("u-prev").onclick=()=>{st.u.page--;loadU()};$("u-next").onclick=()=>{st.u.page++;loadU()};columns("u-cols","u-grid");
