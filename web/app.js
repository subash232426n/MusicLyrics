
const $=id=>document.getElementById(id);
const LEAD=.35;
let syncSeen='',stops=null,rev=-1,lastDraw=0,clockText='',lastN=-9,song=null,lrc=null,lines=[],playing=false,pos=0,at=0,shown=-2,count=0,offset=0,dur=0,wasPlaying=null,energy=0,flat=[],chosen=false,hasCover=false;
const go=v=>document.body.dataset.view=v;
document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>{chosen=true;go(b.dataset.go)});
document.querySelectorAll('[data-cmd]').forEach(b=>b.onclick=()=>fetch('/cmd/'+b.dataset.cmd,{method:'POST',headers:{'X-App':'1'}}));
const post=(url,body)=>fetch(url,{method:'POST',headers:{'X-App':'1'},body:body&&JSON.stringify(body)});
let isFull=false,seeking=false;
function showFull(v){isFull=v;document.body.classList.toggle('full',v);$('full').textContent=v?'Exit full screen':'Full screen';
 const g=$('win').children[2];g.title=$('full').textContent;g.setAttribute('aria-label',g.title)}
async function toggleFull(){const r=await post('/cmd/fullscreen');
 if(await r.text()==='browser'){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()}else showFull(!isFull)}
$('full').onclick=toggleFull;$('win').children[2].onclick=toggleFull;
document.addEventListener('fullscreenchange',()=>showFull(!!document.fullscreenElement));
// the controls fade after 3 seconds, but never while the pointer is on them
let idle;function wake(){document.body.classList.remove('idle');clearTimeout(idle);idle=setTimeout(()=>{
 if(seeking||$('bar').matches(':hover')||$('win').matches(':hover'))wake();else document.body.classList.add('idle')},3000)}
for(const e of['pointermove','pointerdown','keydown'])addEventListener(e,wake);wake();
addEventListener('keydown',e=>{if(e.key==='Escape'&&isFull)toggleFull()});

let lowPower=false;
try{lowPower=localStorage.getItem('lowPower')==='1'}catch(e){}
function showPower(){document.body.classList.toggle('low',lowPower);$('low').textContent='Low power: '+(lowPower?'On':'Off');$('low').setAttribute('aria-pressed',lowPower)}
$('low').onclick=()=>{lowPower=!lowPower;try{localStorage.setItem('lowPower',lowPower?'1':'0')}catch(e){}showPower()};
showPower();
document.addEventListener('visibilitychange',()=>document.body.classList.toggle('unseen',document.hidden));

function parse(t){
 const out=[];
 for(const raw of t.split('\n')){const m=raw.match(/^\[(\d+):(\d+(?:\.\d+)?)\](.*)/);if(m){const tagged=[...m[3].matchAll(/<(\d+):(\d+(?:\.\d+)?)>\s*([^<\s]+)/g)];
   out.push({t:m[1]*60+ +m[2],words:tagged.length?tagged.map(w=>w[3]):m[3].trim().split(/\s+/).filter(Boolean),exact:tagged.map(w=>w[1]*60+ +w[2])})}}
 out.forEach((l,i)=>{const span=Math.min((out[i+1]?.t??l.t+4)-l.t,l.words.length*.38),total=l.words.join('  ').length+1;let used=0;
  l.at=l.exact.length?l.exact.map(x=>x+LEAD-.1):l.words.map(w=>{const a=l.t+span*used/total;used+=w.length+2;return a})});
 return out;
}
// theme colour: average of the most colourful pixels in the cover
function theme(img){
 const c=document.createElement('canvas');c.width=c.height=40;const x=c.getContext('2d');x.drawImage(img,0,0,40,40);
 const d=x.getImageData(0,0,40,40).data;let r=0,g=0,b=0,n=0;
 for(let i=0;i<d.length;i+=4){const hi=Math.max(d[i],d[i+1],d[i+2]),lo=Math.min(d[i],d[i+1],d[i+2]),w=((hi-lo)/255)**2*(hi/255)+.001;r+=d[i]*w;g+=d[i+1]*w;b+=d[i+2]*w;n+=w}
 const k=235/Math.max(r/n,g/n,b/n,1);
 themeColour=[r,g,b].map(v=>Math.round(v/n*k)).join(',');document.documentElement.style.setProperty('--c',themeColour);
}
function setCover(url){
 $('art').hidden=!url;$('artph').hidden=!!url;if(url)$('art').src=url;else{$('art').removeAttribute('src');(themeColour='200,200,200',document.documentElement.style.setProperty('--c',themeColour))}
 $('back').style.backgroundImage=url?`url("${url}")`:'none';
 for(const id of['base','g1','g2','side1','side2'])$(id).style.backgroundImage=url?`url("${url}")`:'none';
}
$('art').onload=()=>theme($('art'));
const ICONS={heart:'❤️',love:'❤️',city:'🏙️',night:'🌙',moon:'🌙',star:'⭐',stars:'✨',fire:'🔥',rain:'🌧️',sun:'☀️',phone:'📱',home:'🏠',eyes:'👀',dance:'💃',money:'💸',car:'🚗'};
// every word with its time, grouped into pages (motion) and constellations (stars)
function prepare(){
 flat=[];let page=0,group=0,inGroup=0,seed=7;const r=()=>(seed=seed*16807%2147483647)/2147483647;
 lines.forEach(l=>{l.words.forEach((w,k)=>{
  if(k%6===0)page++;
  if(inGroup===12){group++;inGroup=0}
  flat.push({w,t:l.at[k],page,row:Math.floor(k/3)%2,group,i:inGroup++,r1:r(),r2:r()});
 })});
}
let drawn='';
function motion(n){
 const cur=flat[n],key=cur?cur.page:0;
 if(String(key)!==drawn){drawn=String(key);const rows=[0,1].map(()=>Object.assign(document.createElement('div'),{className:'row2'}));
  flat.filter(f=>f.page===key).forEach(f=>{const e=document.createElement('span');e.className='w';e.dataset.n=flat.indexOf(f);
   const icon=ICONS[f.w.toLowerCase().replace(/[^a-z]/g,'')];e.textContent=icon?icon+' '+f.w:f.w;rows[f.row].append(e)});
  $('words').replaceChildren(...rows);
  rows.forEach(row=>{if(row.scrollWidth>innerWidth*.86)row.style.fontSize=parseFloat(getComputedStyle(row).fontSize)*innerWidth*.86/row.scrollWidth+'px'})}
 for(const e of $('words').querySelectorAll('.w')){e.classList.toggle('on',+e.dataset.n<=n);e.classList.toggle('now',+e.dataset.n===n)}
}
const au=$('player_audio');let songs=[],cur=-1,myTitle='';
function stopMine(){cur=-1;myTitle='';au.pause();au.removeAttribute('src');au.load();showList(false)}
$('mode').addEventListener('click',stopMine);
document.querySelector('#list').style.display='none';
function showList(v){$('list').style.display=v?'flex':'none';$('list').hidden=!v}
$('mine').onclick=async()=>{if(!$('list').hidden)return showList(false);songs=await(await fetch('/songs')).json();draw();showList(true)};
function draw(){const q=$('find').value.toLowerCase();
 const rows=songs.map((n,i)=>[n,i]).filter(([n])=>n.toLowerCase().includes(q)).map(([n,i])=>{const b=document.createElement('button');b.textContent=n.replace(/\.[^.]+$/,'');b.style.cssText='display:block;width:100%;text-align:left;margin-bottom:4px';b.onclick=()=>{play(i);showList(false)};return b});
 if(!rows.length){const p=document.createElement('p');p.textContent=songs.length?'No match':'Put songs named "Artist - Title.mp3" in your Music\\Loved folder';rows.push(p)}
 $('rows').replaceChildren(...rows)}
$('find').oninput=draw;
function play(i){cur=(i+songs.length)%songs.length;beatStart();au.src='/file/'+encodeURIComponent(songs[cur]);myTitle=songs[cur].replace(/\.[^.]+$/,'').replace(/^.*? - /,'');if('mediaSession' in navigator)navigator.mediaSession.metadata=new MediaMetadata({title:myTitle,artist:'Music Lyrics'});au.play().then(report).catch(()=>{$('status').textContent='This file could not be played'});chosen=false}
let analyser,bins,audioCtx;
function beatStart(){if(!audioCtx){audioCtx=new AudioContext();analyser=audioCtx.createAnalyser();analyser.fftSize=256;bins=new Uint8Array(128);audioCtx.createMediaElementSource(au).connect(analyser);analyser.connect(audioCtx.destination)}audioCtx.resume()}
function bass(){if(!analyser||au.paused)return 0;analyser.getByteFrequencyData(bins);return Math.max(0,(bins[1]+bins[2]+bins[3]+bins[4])/1020-.45)*1.8}
function report(){if(cur<0)return;const name=songs[cur].replace(/\.[^.]+$/,''),k=name.indexOf(' - ');
 fetch('/local',{method:'POST',headers:{'X-App':'1'},body:JSON.stringify({title:k<0?name:name.slice(k+3),artist:k<0?'':name.slice(0,k),album:'',duration:au.duration||0,position:au.currentTime,playing:!au.paused})})}
setInterval(()=>{if(!au.paused)report()},500);
au.onpause=au.onplay=au.onseeked=report;au.onended=()=>play(cur+1);
// while one of your own songs is loaded, the buttons control it
document.querySelectorAll('#bar [data-cmd]').forEach(b=>{const other=b.onclick;b.onclick=async()=>{
 if(cur<0&&$('mode').textContent==='Offline'&&['toggle','next','previous'].includes(b.dataset.cmd)){songs=await(await fetch('/songs')).json();if(songs.length)play(0);else{draw();showList(true)}return}if(cur<0||!au.src||b.dataset.cmd==='mode'||(au.paused&&$('mode').textContent==='Online'&&!songs[cur].includes($('title').textContent)))return other();
 if(b.dataset.cmd==='next')play(cur+1);else if(b.dataset.cmd==='previous')play(cur-1);else if(au.paused){au.play();report()}else au.pause()}});
setInterval(()=>{if(cur>=0&&au.paused)report()},1000);
$('look').onclick=()=>{const v=document.body.dataset.style==='motion'?'stars':'motion';document.body.dataset.style=v;$('look').textContent='Style: '+(v==='stars'?'Stars':'Motion');drawn='';chosen=true;go('lyrics')};

async function poll(){
 try{
  const d=await(await fetch('/now?rev='+rev)).json();
  if(d.id!==song){song=d.id;rev=-1;offset=0;lrc=null;lines=[];shown=-2;flat=[];drawn='';hasCover=false;chosen=false;setCover('');go('player')}
  $('title').textContent=d.title||'Waiting for a song';$('artist').textContent=d.artist;$('status').textContent=d.status;
  $('foot').textContent=d.title?d.title+' · '+d.artist:'';
  const was=pos+(playing?(performance.now()-at)/1000:0),diff=d.position-was;
  pos=playing&&d.playing&&Math.abs(diff)<.6?was+diff*.2:d.position;at=performance.now();playing=d.playing;document.body.classList.toggle('native',!!d.native);$('mode').textContent=d.offline?'Offline':'Online';document.body.classList.toggle('offline',!!d.offline);if(d.native&&d.full!==isFull)showFull(d.full);
  if(d.sync!==syncSeen){syncSeen=d.sync;note(d.sync,d.syncing?0:8000)}
  if(stops!==null&&d.stop!==stops&&!au.paused)au.pause();stops=d.stop;dur=d.duration;if(playing!==wasPlaying){wasPlaying=playing;$('pp').innerHTML=playing?'<svg viewBox="0 0 24 24"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg>':'<svg viewBox="0 0 24 24"><path d="M7 5l12 7-12 7z"/></svg>'}
  if(d.lrc!==null&&d.lrc!==undefined){rev=d.rev;lrc=d.lrc;lines=parse(lrc);prepare();shown=-2;drawn=''}
  if(d.cover&&!hasCover){hasCover=true;setCover('/cover?'+encodeURIComponent(d.id))}
 }catch(e){$('status').textContent='The app has stopped. Run it again.';playing=false;go('player')}
 setTimeout(poll,document.hidden?2000:playing?400:1000);
}
const mm=v=>Math.floor(v/60)+':'+String(Math.floor(v%60)).padStart(2,'0');
// move to any part of the song
$('seek').oninput=()=>{seeking=true;$('seek').style.setProperty('--p',$('seek').value/10+'%')};
$('seek').onchange=()=>{const to=$('seek').value/1000*dur;seeking=false;if(!dur)return;
 if(cur>=0&&au.src&&$('title').textContent===myTitle){au.currentTime=to;report()}else post('/seek',{position:to});
 pos=to;at=performance.now();shown=-2;lastN=-9;drawn=''};
function tick(ms){
 requestAnimationFrame(tick);
 if(document.hidden)return;
 if(ms-lastDraw<(lowPower?32:playing?0:50))return;lastDraw=ms||0; // 20 fps is enough while paused
 const mine=cur>=0&&!au.paused&&$('title').textContent===myTitle;
 const clockT=mine?au.currentTime:pos+(playing?(performance.now()-at)/1000:0),t=clockT+offset+LEAD;
 const now=new Date(),stamp=now.getHours()+':'+now.getMinutes();
 if(stamp!==clockText){clockText=stamp;
 $('date').textContent=now.toLocaleDateString('en-GB',{weekday:'short',month:'short',day:'numeric'}).replace(',','');
 $('time').textContent=now.toLocaleTimeString('en-GB',{hour:'numeric',minute:'2-digit'});}
 let n=-1;while(n+1<flat.length&&flat[n+1].t<=t)n++;
 if(n>=0&&!chosen&&shown<0)go('lyrics');
 if(n!==shown){shown=n;if(n>=0){document.body.classList.remove('beat');void document.body.offsetWidth;document.body.classList.add('beat');energy=1}}
 $('t1').textContent=seeking?mm($('seek').value/1000*dur):mm(Math.min(clockT,dur||clockT));$('t2').textContent=mm(dur);
 if(!seeking){const p=dur?Math.min(1,clockT/dur):0;$('seek').value=p*1000;$('seek').style.setProperty('--p',p*100+'%')}
 energy=Math.max(energy,bass());fx(performance.now()/1000);
 if(document.body.dataset.view==='lyrics'){
  const next=flat[n+1],c=flat[n],leaving=c&&next&&(document.body.dataset.style==='motion'?next.page!==c.page:next.group!==c.group)&&next.t-t<.18;
  $('words').style.opacity=$('sky').style.opacity=leaving?0:1;if(document.body.dataset.style!=='motion')stars(n,t);else if(n!==lastN||drawn===''){motion(n);lastN=n}}
}
// only one thing plays: the computer tells us when another player starts
let note_timer;
function note(text,ms){$('note').textContent=text;clearTimeout(note_timer);if(ms)note_timer=setTimeout(()=>$('note').textContent='',ms)}
$('refresh').onclick=async()=>{const before=new Set(songs),mineName=cur>=0?songs[cur]:null;
 songs=await(await fetch('/songs')).json();if(mineName)cur=songs.indexOf(mineName);
 const added=before.size?songs.filter(n=>!before.has(n)).length:0;draw();showList(true);
 note(songs.length+' songs'+(before.size?', '+added+' new':''),4000)};
$('sync').onclick=()=>fetch('/cmd/sync',{method:'POST',headers:{'X-App':'1'}});
// new files in the Loved folder appear by themselves
async function findSongs(){
 try{const found=await(await fetch('/songs')).json();
  if(found.join('\n')!==songs.join('\n')){
   const playingName=cur>=0?songs[cur]:null,added=songs.length?found.filter(n=>!songs.includes(n)).length:0;
   songs=found;if(playingName)cur=songs.indexOf(playingName);
   if(!$('list').hidden)draw();
   if(added&&document.body.classList.contains('offline'))note(added+' new song'+(added>1?'s':'')+' found',5000)}
 }catch(e){}
}
findSongs();setInterval(findSongs,10000);
poll();requestAnimationFrame(tick);
