"use strict";
const $ = id => document.getElementById(id);
let games = [], zh = navigator.language.toLowerCase().startsWith("zh");
let tick = null, index = 0, guess = null, reveal = false;
const t = (en, ch) => zh ? ch : en;
const pct = x => Number((100*x).toFixed(1)) + "%";
const sum = (items,key) => items.reduce((n,item) => n + Number(item[key]), 0);
const current = () => games[Number($("game").value)];
const icons = [
  "M3 4h18v16H3z M3 9h18 M9 9v11",
  "M15 20v-2a6 5 0 0 0-12 0v2 M9 4a3.5 3.5 0 1 1 0 7 3.5 3.5 0 1 1 0-7 M16 5q6 3 0 6 M17 14q5 1 4 6",
  "M4 7h15l-4-4 M19 7l-4 4 M20 17H5l4-4 M5 17l4 4",
  "M12 22a10 10 0 1 1 0-20 10 10 0 1 1 0 20 M12 17a5 5 0 1 1 0-10 5 5 0 1 1 0 10 M12 12l9-9"
];

function options(id, entries) {
  const el = $(id), value = el.value;
  el.replaceChildren(...entries.map(([k,label]) => new Option(label,k)));
  if (value) el.value = value;
}

function dashboard() {
  const selected = games.filter(g => !$("seed").value || g.seed === Number($("seed").value));
  const seats = selected.flatMap(g => g.seats);
  const wins = selected.filter(g => g.winner === "wolves").length;
  const accuracy = rows => sum(rows,"votes") ? sum(rows,"hits")/sum(rows,"votes") : null;
  const stats = [
    [t("Games played","對局數"),selected.length],
    [t("Seats evaluated","評測席位"),seats.length],
    [t("Paired deals","配對牌局"),new Set(selected.map(g => g.seed)).size],
    [t("Vote accuracy","投票準確率"),pct(accuracy(seats))]
  ];
  $("stats").innerHTML = stats.map(([name,value],i) =>
    '<div class="stat"><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[i]+'"/></svg></i><div><span>'+name+'</span><b>'+value+'</b></div></div>').join("");
  const metric = $("metric").value;
  $("bars").innerHTML = ["first","last"].map(strategy => {
    const rows = seats.filter(s => s.strategy === strategy);
    const win = metric==="win", life = metric==="days";
    const value = life ? sum(rows,"survival")/rows.length : win ? sum(rows,"won")/rows.length : accuracy(rows);
    const total = life ? Math.max(...seats.map(s=>s.survival)) : 1;
    const count = win ? sum(rows,"won")+"/"+rows.length : sum(rows,"hits")+"/"+sum(rows,"votes");
    const text = life ? value.toFixed(2)+t(" days"," 天") : value == null ? "N/A" : count+" · "+pct(value);
    return '<div class="row heading"><strong>'+ (strategy==="first"?t("First","First 首位"):t("Last","Last 末位")) +'</strong><span>'+text+'</span></div><div class="track"><div style="width:'+pct(value/total)+'"></div></div>';
  }).join("");
  const share = pct(wins/selected.length);
  $("donut").innerHTML = '<div class="ring" style="background:conic-gradient(var(--green) '+share+',var(--gold) 0)"><b>'+share+'<small>'+t("Wolves","狼人")+'</small></b></div><div class="legend"><div><i></i>'+t("Wolves","狼人")+'<b>'+wins+'</b></div><div><i></i>'+t("Village","好人")+'<b>'+(selected.length-wins)+'</b></div></div>';
}

function pause(){
  clearInterval(tick); tick=null;
  $("play").textContent = index===current().steps.length-1 ? t("Restart","重播") : t("Play","播放");
}
function reset() {
  index=0; guess=null; reveal=false; pause(); draw();
}
function draw(){
  const game = current(), e = game.steps[index];
  const dead = game.steps.slice(0,index+1).flatMap(row=>row.deaths||[]);
  const end = e.kind==="end", shown = end||reveal;
  const kinds = {night:t("Night","夜晚"),dawn:t("Dawn","天亮"),votes:e.runoff?t("Runoff","決選"):t("Vote","投票"),exiled:t("Exile","放逐"),no_exile:t("Tie","平票"),end:t("Result","結局")};
  const names = {wolf:t("Wolf","狼人"),villager:t("Villager","村民"),seer:t("Seer","預言家"),witch:t("Witch","女巫")};
  $("phase").textContent = t("Day "+e.day,"第 "+e.day+" 天")+" / "+kinds[e.kind];
  $("step").textContent = (index+1)+" / "+game.steps.length;
  $("timeline").max=game.steps.length-1; $("timeline").value=index;
  $("prev").disabled=index===0; $("next").disabled=end;
  $("reveal").textContent=shown?t("Start over","重來"):t("Reveal roles","揭曉角色");
  if (end) pause();
  const wolves=[];
  game.seats.forEach((seat,i)=>{
    const n=i+1;
    if(seat.role==="wolf") wolves.push(n);
    let btn=$("seats").children[i];
    if(!btn){
      btn=document.createElement("button");
      btn.onclick=()=>{ pause(); guess=guess===n?null:n; draw(); };
      $("seats").append(btn);
    }
    btn.className=(dead.includes(n)?"gone ":"")+(shown&&seat.role==="wolf"?"wolf":"");
    btn.disabled=shown;
    btn.setAttribute("aria-pressed",String(guess===n));
    btn.innerHTML="<b>"+n+"</b>"+(shown?names[seat.role]:guess===n?t("Suspect","懷疑對象"):t("Seat "+n,n+" 號"))+"<span>"+(dead.includes(n)?t("Out","出局"):t("Alive","存活"))+"</span>";
  });
  const lost = (e.deaths||[]).join(", ");
  let message = "";
  if (e.kind==="night") message=t("Night falls. Hidden actions stay private.","天黑了，夜間行動保密。");
  if (e.kind==="dawn") message=lost?t("Eliminated overnight: seat "+lost,"昨夜出局："+lost+" 號"):t("Everyone survived the night.","昨夜平安。");
  if (e.kind==="exiled") message=t("The village exiled seat "+lost+".","村民投票放逐了 "+lost+" 號。");
  if (e.kind==="no_exile") message=t("No one was exiled.","無人被放逐。");
  if (e.kind==="votes") {
    const votes=Object.entries(e.votes);
    message=votes.length?t("Voter → target","投票者 → 目標")+"<br>"+votes.map(([v,w])=>"<span>"+v+" → "+w+"</span>").join(""):t("No votes cast.","無人投票。");
  }
  if(end) message=game.winner==="wolves"?t("The wolves won.","狼人獲勝。"):t("The village won.","好人獲勝。");
  $("event").innerHTML=message;
  $("answer").textContent=shown?(guess?(wolves.includes(guess)?t("Correct! ","猜對了！"):t("Missed this time. ","這次沒猜中。")):"")+t("Wolves: ","狼人席位：")+wolves.join(" & "):guess?t("Your pick: seat ","你的選擇：")+guess:"";
}
function language(){
  document.documentElement.lang=t("en","zh-Hant");
  document.querySelectorAll("[data-zh]").forEach(el=>{
    el.dataset.en ||= el.textContent;
    el.textContent=t(el.dataset.en,el.dataset.zh);
  });
  $("language").textContent=t("繁中","EN");
  $("language").lang=t("zh-Hant","en");
  $("guide").href="https://github.com/temporarymeuser-netizen/llm-werewolf-arena"+t("#quickstart","/blob/main/docs/quickstart.zh-TW.md");
  if(!games.length) return;
  options("seed",[["",t("All seeds","全部種子")],...[...new Set(games.map(g=>g.seed))].map(seed=>[seed,t("Seed ","種子 ")+seed])]);
  options("metric",[["accuracy",t("Vote accuracy","投票準確率")],["win",t("Seat win rate","席位勝率")],["days",t("Mean survival","平均存活天數")]]);
  options("game",games.map((g,i)=>[i,t("Game ","對局 ")+(i+1)+t(" · Seed "," · 種子 ")+g.seed+t(" · Leg "," · 場次 ")+g.leg]));
  dashboard(); pause(); draw();
}
$("language").onclick=()=>{zh=!zh;language();};
$("copy").onclick=async()=>{
  try {await navigator.clipboard.writeText(document.querySelector("code").textContent);$("copy").textContent=t("Copied","已複製");}
  catch {const sel=getSelection();sel.selectAllChildren(document.querySelector("code"));$("copy").textContent=t("Select & copy","請手動複製");}
  setTimeout(()=>$("copy").textContent=t("Copy","複製"),1800);
};
async function init(){
  language();
  try {
    const response=await fetch("games.json");
    if(!response.ok)throw Error();
    games=await response.json();
    language();
  }catch{
    $("error").hidden=false;
    $("error").textContent=t("Sample unavailable. Reload to retry.","範例載入失敗，請重新整理。");
    return;
  }
  $("seed").onchange=dashboard;
  $("metric").onchange=dashboard;
  $("game").onchange=reset;
  $("prev").onclick=()=>{index--;pause();draw();};
  $("next").onclick=()=>{index++;pause();draw();};
  $("timeline").oninput=e=>{index=Number(e.target.value);pause();draw();};
  $("reveal").onclick=()=>{if(reveal||index===current().steps.length-1)reset();else{pause();reveal=true;draw();}};
  $("play").onclick=()=>{
    if(tick){pause();return;}
    if(index===current().steps.length-1) reset();
    $("play").textContent=t("Pause","暫停");
    tick=setInterval(()=>{index++;draw();},2200);
  };
  document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();});
}
init();
