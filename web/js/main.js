/* 시작: 키보드 · 요약 · 첫 화면 */
document.addEventListener("keydown",e=>{if(["INPUT","SELECT","TEXTAREA"].includes(e.target.tagName)||$("dlg").open||st.tab==="draw")return;const [k,f]={sagoge:[st.g,loadG],sarena:[st.s,loadS],select:[st.p,reloadP],overlap:[st.o,loadO]}[st.tab];
 if(e.key==="ArrowRight"&&k.page<(k.last||1)){k.page++;f()}if(e.key==="ArrowLeft"&&k.page>1){k.page--;f()}});
api("/api/summary",{}).then(s=>{const a=Object.values(s.sagoge).reduce((t,x)=>t+(x.total||0),0);$("sum").textContent=`SAgoge 원본 ${K(a)}개 (표본 ${Object.keys(s.sagoge).length}묶음) · SArena 아이콘 ${K(s.sarena["icon/text2svg"].n)} · 일러스트 ${K(s.sarena["illustration/text2svg"].n)}`});
loadG();
