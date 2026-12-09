/* 공통: 상태 · API · 그림 칸 · 크게 보기 창 */
const $=id=>document.getElementById(id);const st={tab:"sagoge",g:{page:1},s:{page:1,runs:new Set()}};
const api=(p,q)=>fetch(p+"?"+new URLSearchParams(q)).then(r=>r.json());
const file=p=>"/file"+p;
const svgUrl=s=>{if(!/xmlns=/.test(s))s=s.replace(/<svg\b/,'<svg xmlns="http://www.w3.org/2000/svg"');return "data:image/svg+xml;charset=utf-8,"+encodeURIComponent(s)};
const K=n=>n>=1e6?(n/1e6).toFixed(2)+"M":n>=1e3?(n/1e3).toFixed(n>=1e4?0:1)+"K":String(n);
function setTab(t){st.tab=t;for(const x of["sagoge","sarena","select","overlap","draw"]){$("t-"+x).classList.toggle("on",x===t);$("bar-"+x).hidden=x!==t;$("v-"+x).hidden=x!==t}({sagoge:loadG,sarena:loadS,select:reloadP,overlap:loadO,draw:showR})[t]()}
$("t-sagoge").onclick=()=>setTab("sagoge");$("t-sarena").onclick=()=>setTab("sarena");$("t-select").onclick=()=>setTab("select");$("t-overlap").onclick=()=>setTab("overlap");$("t-draw").onclick=()=>setTab("draw");
function img(src,tag,onclick){const d=document.createElement("div");if(!src){d.className="img none";d.textContent="출력 없음";return d}
 d.className="img";const i=document.createElement("img");i.loading="lazy";i.draggable=false;i.src=src;i.alt=tag||"";d.appendChild(i);if(tag){const t=document.createElement("span");t.className="tag";t.textContent=tag;d.appendChild(t)}if(onclick)d.onclick=onclick;return d}
function showDlg({src,title,ins,text,meta}){$("d-img").src=src||"";$("d-title").textContent=title;$("d-ins").textContent=ins||"";$("d-pre").textContent=text||"";$("d-meta").textContent=meta||"";$("dlg").showModal()}
$("d-close").onclick=()=>$("dlg").close();$("d-copy").onclick=()=>navigator.clipboard.writeText($("d-pre").textContent);
/* 한 줄에 놓을 개수: 격자마다 기억한다 */
function columns(input,grid){const k="svgdata-"+input,f=()=>{const n=Math.min(30,Math.max(2,Number($(input).value)||10));$(input).value=n;$(grid).style.setProperty("--cols",n);localStorage.setItem(k,n)};
 if(localStorage.getItem(k))$(input).value=localStorage.getItem(k);$(input).onchange=f;f()}
columns("g-cols","g-grid");columns("p-cols","p-grid");
