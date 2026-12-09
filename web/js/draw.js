/* SVG 그려보기 탭: 붙여 넣은 코드를 바로 그린다. <img> 로 그리므로 SVG 안의 스크립트는 실행되지 않는다. */
const R_KEY="svgdata.draw.src";let rTimer=0,rUrl="";
function rInfo(doc,src){const s=doc.documentElement,vb=s.getAttribute("viewBox"),w=s.getAttribute("width"),h=s.getAttribute("height"),n=s.querySelectorAll("*").length,p=s.querySelectorAll("path").length;
 return [`글자 ${src.length.toLocaleString()}개`,`요소 ${n.toLocaleString()}개 (path ${p.toLocaleString()})`,vb?`viewBox ${vb}`:"viewBox 없음",w||h?`크기 ${w||"?"}×${h||"?"}`:""].filter(Boolean).join(" · ")}
function unesc(t){if(!/\\["n\/u]/.test(t))return [t,false];const q=t.replace(/^"|"$/g,"");try{return [JSON.parse('"'+q+'"'),true]}catch{return [t,false]}}          // jsonl 에서 복사한 "…\"…" 문자열
function drawR(){const [src,un]=unesc($("r-src").value.trim()),im=$("r-img");localStorage.setItem(R_KEY,$("r-src").value);$("r-err").textContent="";
 if(!src){im.src="";$("r-info").textContent="";return}
 const m=src.match(/<svg\b[\s\S]*<\/svg>/i);if(!m){im.src="";$("r-err").textContent="<svg …> … </svg> 를 찾지 못했습니다.";$("r-info").textContent="";return}
 let s=m[0];if(!/xmlns\s*=/.test(s))s=s.replace(/<svg\b/i,'<svg xmlns="http://www.w3.org/2000/svg"');
 const doc=new DOMParser().parseFromString(s,"image/svg+xml"),bad=doc.querySelector("parsererror");
 if(bad){$("r-err").textContent="SVG 문법 오류: "+bad.textContent.replace(/This page contains the following errors:|Below is a rendering[\s\S]*/g,"").replace(/\s+/g," ").trim().slice(0,300)}
 else $("r-info").textContent=rInfo(doc,s)+(m[0].length<src.length?" · SVG 앞뒤 글자는 빼고 그림":"")+(un?" · 이스케이프(\\\") 풀어서 그림":"");
 if(rUrl)URL.revokeObjectURL(rUrl);rUrl=URL.createObjectURL(new Blob([s],{type:"image/svg+xml"}));im.src=rUrl;sizeR()}
function sizeR(){const v=+$("r-size").value,b=$("r-box");$("r-sizev").textContent=v+"px";b.classList.toggle("fit",$("r-fit").checked);$("r-img").style.width=v+"px";$("r-img").style.height=v+"px";b.className="dbox "+($("r-bg").value)+($("r-fit").checked?" fit":"")}
function showR(){$("r-src").focus()}
$("r-src").value=localStorage.getItem(R_KEY)||"";
$("r-src").addEventListener("input",()=>{clearTimeout(rTimer);rTimer=setTimeout(drawR,$("r-src").value.length>200000?250:30)});
$("r-src").addEventListener("keydown",e=>{if(e.key==="Tab"){e.preventDefault();const t=e.target,a=t.selectionStart;t.setRangeText("  ",a,t.selectionEnd,"end");drawR()}});
$("r-img").onerror=()=>{if($("r-img").getAttribute("src"))$("r-err").textContent||=("그리지 못했습니다. 코드를 확인하세요.")};
for(const id of["r-size","r-bg","r-fit"])$(id).oninput=sizeR;
$("r-clear").onclick=()=>{$("r-src").value="";drawR();$("r-src").focus()};
$("r-pretty").onclick=()=>{$("r-src").value=$("r-src").value.replace(/>\s*</g,">\n<");drawR()};
$("r-copy").onclick=()=>navigator.clipboard.writeText($("r-src").value).then(()=>{$("r-info").textContent="복사했습니다"});
$("r-png").onclick=()=>{const im=$("r-img");if(!im.naturalWidth&&!im.getAttribute("src"))return;const v=+$("r-size").value,c=document.createElement("canvas");c.width=c.height=v;const x=c.getContext("2d");
 if($("r-bg").value!=="check"){x.fillStyle=$("r-bg").value==="dark"?"#222":"#fff";x.fillRect(0,0,v,v)}x.drawImage(im,0,0,v,v);const a=document.createElement("a");a.href=c.toDataURL("image/png");a.download="svg.png";a.click()};
drawR();
