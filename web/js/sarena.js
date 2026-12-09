/* SArena 탭: 모델 고르기 · 점수표 · 문항 비교 */
const SC=["success","DINO","SSIM","LPIPS","PSNR","FID","FID-C","T2I","I2I","gen_tokens","hit_budget","svg_len","n"];
async function loadRuns(){const bench=$("s-bench").value,task=$("s-task").value;const rs=await api("/api/runs",{bench,task});st.s.all=rs;
 const box=$("s-runs");box.innerHTML="";const have=new Set(rs.map(r=>r.run));for(const r of[...st.s.runs])if(!have.has(r))st.s.runs.delete(r);
 if(!st.s.runs.size)for(const d of["scaleup","v14","CTRL-S","InternSVG-ours","s8-copy","s2-icon-grid05"])if(have.has(d)&&rs.find(x=>x.run===d).images)st.s.runs.add(d);
 for(const r of rs){if(!r.images)continue;const l=document.createElement("label");const c=document.createElement("input");c.type="checkbox";c.checked=st.s.runs.has(r.run);c.onchange=()=>{c.checked?st.s.runs.add(r.run):st.s.runs.delete(r.run);drawScores();loadS()};l.appendChild(c);l.append(`${r.run} (${K(r.n_images)})`);l.title=r.note;box.appendChild(l)}
 drawScores()}
function drawScores(){let rs=[...(st.s.all||[])];const k=st.s.sort;if(k){const dir=st.s.sortDir;rs.sort((a,b)=>{const x=a.scores[k],y=b.scores[k];if(x==null&&y==null)return 0;if(x==null)return 1;if(y==null)return -1;return (x>y?1:x<y?-1:0)*dir})}const cols=SC.filter(k=>rs.some(r=>k in r.scores));const t=$("s-scores");
 t.innerHTML=`<tr><th>모델 (열 머리를 누르면 정렬)</th>${cols.map(c=>`<th data-k="${c}">${c}${st.s.sort===c?(st.s.sortDir>0?" ▲":" ▼"):""}</th>`).join("")}<th>출력 그림</th><th>채점</th></tr>`+rs.map(r=>`<tr class="${st.s.runs.has(r.run)?"sel":""}"><td title="${(r.note||"").replace(/"/g,"'")}">${r.run}</td>${cols.map(c=>`<td>${r.scores[c]??""}</td>`).join("")}<td class="${r.images?"":"noimg"}">${r.images?K(r.n_images):"없음"}</td><td>${(r.scored||"").slice(0,10)}</td></tr>`).join("");for(const th of t.querySelectorAll("th[data-k]"))th.onclick=()=>{const k=th.dataset.k;st.s.sortDir=st.s.sort===k?-st.s.sortDir:-1;st.s.sort=k;drawScores()}}
const MV=(k,v)=>v==null?"":k==="tokens"?K(v):k==="PSNR"?v.toFixed(2):v.toFixed(3);          // 문항별 값 적기 (없으면 공란)
st.s.keys=new Set();
function drawKeys(ms,runs){const box=$("s-keys");box.innerHTML="";for(const k of[...st.s.keys])if(!ms.includes(k))st.s.keys.delete(k);
 for(const k of ms){const l=document.createElement("label"),c=document.createElement("input");c.type="checkbox";c.checked=st.s.keys.has(k);c.onchange=()=>{c.checked?st.s.keys.add(k):st.s.keys.delete(k);loadS()};l.append(c,k);box.appendChild(l)}
 const sr=$("s-sort-run"),v=sr.value;sr.innerHTML='<option value="">문항 번호순</option>'+runs.map(r=>`<option>${r}</option>`).join("");sr.value=runs.includes(v)?v:"";
 const sk=$("s-sort-key"),kv=sk.value;sk.innerHTML=ms.map(k=>`<option>${k}</option>`).join("");sk.value=ms.includes(kv)?kv:ms[0];sk.disabled=$("s-sort-dir").disabled=!sr.value}
async function loadS(){const bench=$("s-bench").value,task=$("s-task").value;if(!st.s.all||st.s.key!==bench+task){st.s.key=bench+task;await loadRuns()}
 const runs=[...st.s.runs];const q={bench,task,q:$("s-q").value,ids:$("s-ids").value.replace(/\s/g,""),fail:$("s-fail").checked?"1":"0",n:$("s-n").value,page:st.s.page,runs:runs.join(","),keys:[...st.s.keys].join(","),sort_run:runs.includes($("s-sort-run").value)?$("s-sort-run").value:"",sort_key:$("s-sort-key").value,sort_dir:$("s-sort-dir").value};
 $("status").textContent="불러오는 중…";const r=await api("/api/sarena",q);$("status").textContent="";const box=$("s-rows");box.innerHTML="";box.style.setProperty("--cw",$("s-cw").value+"px");box.style.setProperty("--per",$("s-per").value);drawKeys(r.metrics||[],runs);
 if(r.error){box.innerHTML=`<p class="empty">${r.error}</p>`;return}
 $("s-count").innerHTML=`SArena ${bench}/${task} <b>${K(r.total)}</b>개 · 비교 모델 <b>${runs.length}</b>개`;
 const open=(run,x,src,extra)=>async()=>{const a=await api("/api/answer",{bench,task,run,id:x.id});showDlg({src,title:`${run} · id ${x.id}`,ins:x.instruction,text:a.answer||a.error||"",meta:extra||(a.n_tokens?`${K(a.n_tokens)} 토큰${a.hit_budget?" · 상한에 닿음":""}`:"")})};
 for(const x of r.items){const row=document.createElement("div");row.className="row";const left=document.createElement("div");
  left.appendChild(img(file(x.gt_image),"정답",open("GT",x,file(x.gt_image),"SArena 정답 (저자 수정판 v2)")));
  const me=document.createElement("div");me.className="meta";me.innerHTML=`<span>id ${x.id}</span><span>${task==="text2svg"?"지시문만":"그림 + 지시문"}</span>`;left.appendChild(me);
  const t=document.createElement("div");t.className="txt";t.textContent=x.instruction;t.onclick=()=>t.classList.toggle("open");left.appendChild(t);
  if(x.caption){const c=document.createElement("div");c.className="cap";c.textContent="캡션: "+x.caption;left.appendChild(c)}
  row.appendChild(left);const strip=document.createElement("div");strip.className="strip";
  for(const run of runs){const o=x.outputs[run]||{};const cell=document.createElement("div");cell.className="cell";cell.appendChild(img(o.image?file(o.image):null,null,o.image?open(run,x,file(o.image)):null));
   const nm=document.createElement("div");nm.className="nm";nm.textContent=run;nm.title=run;cell.appendChild(nm);
   const ks=[...st.s.keys].filter(k=>(r.metrics||[]).includes(k));if(ks.length){const mv=document.createElement("div");mv.className="mv";mv.innerHTML=ks.map(k=>`<i>${k}</i><b>${MV(k,(o.values||{})[k])}</b>`).join("");cell.appendChild(mv)}strip.appendChild(cell)}
  row.appendChild(strip);box.appendChild(row)}
 if(!r.items.length)box.innerHTML=`<p class="empty">문항이 없습니다</p>`;
 const last=Math.max(1,Math.ceil(r.total/r.n));$("s-page").textContent=`${r.page} / ${last}`;$("s-prev").disabled=r.page<=1;$("s-next").disabled=r.page>=last;st.s.last=last}
for(const id of["s-bench","s-task"])$(id).onchange=()=>{st.s.page=1;st.s.all=null;st.s.runs.clear();loadS()};
for(const id of["s-fail","s-n","s-cw","s-per","s-sort-run","s-sort-key","s-sort-dir"])$(id).onchange=()=>{st.s.page=1;loadS()};
for(const id of["s-q","s-ids"])$(id).onkeydown=e=>{if(e.key==="Enter"){st.s.page=1;loadS()}};
$("s-prev").onclick=()=>{st.s.page--;loadS()};$("s-next").onclick=()=>{st.s.page++;loadS()};
