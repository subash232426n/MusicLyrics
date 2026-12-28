let themeColour='200,200,200';
const theme_=()=>themeColour;
function star(x,X,Y,R,spin){
 x.save();x.translate(X,Y);
 const g=x.createRadialGradient(0,0,0,0,0,R*4);g.addColorStop(0,'rgba(255,255,255,.55)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(-R*4,-R*4,R*8,R*8);
 x.fillStyle=x.strokeStyle='#fff';x.lineWidth=1.6;x.beginPath();x.arc(0,0,R,0,7);x.stroke();x.rotate(Math.sin(spin)*.12);
 const a=R*1.9,b=R*.1;x.beginPath();x.moveTo(0,-a);for(const [cx,cy,px,py] of[[b,-b,a,0],[b,b,0,a],[-b,b,-a,0],[-b,-b,0,-a]])x.quadraticCurveTo(cx,cy,px,py);x.fill();x.restore();
}
function stars(n,t){
 const c=$('sky'),x=c.getContext('2d'),W=c.clientWidth,H=c.clientHeight;if(!W)return;
 const d=Math.min(devicePixelRatio||1,1.5);if(c.width!==Math.round(W*d)){c.width=Math.round(W*d);c.height=Math.round(H*d)}
 x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,W,H);if(n<0)return;
 const col=theme_(),T=performance.now()/1000,k60=1-Math.pow(.82,Math.min(4,(T-(stars.last||T))*60));stars.last=T;const span=Math.min(W*.68,H*1.15);
 const group=flat.filter(f=>f.group===flat[n].group),total=group.length;
 const pts=group.filter((f,i)=>i<=n-flat.indexOf(group[0])).map(f=>({f,
  X:W/2+(total<2?0:(f.i/(total-1)-.5))*span*Math.min(1,total/7)+(f.r1-.5)*span*.09+Math.sin(T*.6+f.i)*4,
  Y:H*.56+(f.i%2?-1:1)*(.035+f.r2*.15)*H+Math.cos(T*.5+f.i*2)*4}));
 const line=(a,b,g,alpha)=>{x.strokeStyle=`rgba(255,255,255,${alpha})`;x.beginPath();x.moveTo(a.X,a.Y);x.lineTo(a.X+(b.X-a.X)*g,a.Y+(b.Y-a.Y)*g);x.stroke()};
 x.shadowColor=`rgb(${col})`;x.shadowBlur=12;x.lineWidth=1.1;
 pts.forEach((p,i)=>{const g=i===pts.length-1?Math.min(1,(t-p.f.t)/.12):1;if(i>0)line(pts[i-1],p,g,.85);if(i>2&&i%2===0)line(pts[i-3],p,g,.45);if(i>3&&i%3===0)line(pts[i-4],p,g,.3)});
 pts.forEach((p,i)=>{const on=i===pts.length-1,k=on?Math.max(0,Math.min(1,(t-p.f.t)/.14)):1,pop=1-Math.pow(1-k,3);
  x.shadowColor='#fff';x.shadowBlur=14;x.fillStyle='#fff';
  if(on)star(x,p.X,p.Y,H*.02*(.6+.4*pop),T*2);else{x.beginPath();x.arc(p.X,p.Y,2.6,0,7);x.fill()}
  const target=H*(on?.092:(p.f.r1>.68?.042:.022));p.f.s=p.f.s===undefined?target*.5:p.f.s+(target-p.f.s)*k60;const size=p.f.s;
  x.font=`800 ${size}px 'Segoe UI',-apple-system,sans-serif`;x.textAlign='center';x.textBaseline='top';
  const half=x.measureText(p.f.w).width/2+24,X=Math.max(half,Math.min(W-half,p.X)),Y=p.Y+(on?H*.042:9);
  x.globalAlpha=on?pop:.92;x.shadowColor=`rgba(${col},1)`;x.shadowBlur=on?34:10;
  if(on){const g=x.createLinearGradient(0,Y,0,Y+size);g.addColorStop(.35,'#fff');g.addColorStop(1,`rgb(${col})`);x.fillStyle=g}
  x.fillText(p.f.w,X,Y);x.globalAlpha=1});
}
// liquid glowing edge and floating dust
const dust=Array.from({length:70},()=>({x:Math.random(),y:Math.random(),r:Math.random()*1.7+.4,v:Math.random()*.012+.003,p:Math.random()*7}));
function fx(T){
 const c=$('fx'),x=c.getContext('2d'),W=innerWidth,H=innerHeight,d=1;
 if(c.width!==Math.round(W*d)||c.height!==Math.round(H*d)){c.width=Math.round(W*d);c.height=Math.round(H*d)}
 x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,W,H);const col=theme_();energy*=.94;
 if(!lowPower)for(const p of dust){const Y=((p.y-T*p.v)%1+1)%1;x.fillStyle=`rgba(255,255,255,${.12+.22*Math.abs(Math.sin(T+p.p))})`;x.beginPath();x.arc(p.x*W+Math.sin(T*.3+p.p)*14,Y*H,p.r,0,7);x.fill()}
 const amp=5+energy*9,m=7;
 const path=o=>{x.beginPath();const side=(ax,ay,bx,by,nx,ny,q,first)=>{for(let i=0;i<=70;i++){const u=i/70,w=Math.sin(u*Math.PI)*amp*(1+Math.sin(u*8+T*1.3+q+o)+.5*Math.sin(u*15-T*1.9+o));const X=ax+(bx-ax)*u+nx*w,Y=ay+(by-ay)*u+ny*w;first&&!i?x.moveTo(X,Y):x.lineTo(X,Y)}};
  side(m,m,W-m,m,0,1,0,true);side(W-m,m,W-m,H-m,-1,0,2);side(W-m,H-m,m,H-m,0,-1,4);side(m,H-m,m,m,1,0,6);x.closePath()};
 x.save();x.lineJoin='round';
 for(const [o,width,a] of[[0,26,.07],[0,16,.12],[0,9,.25],[1.4,2.5,.45],[0,4,.8],[0,1.4,.9]]){path(o);x.lineWidth=width+(width>8?energy*10:0);x.strokeStyle=width<2?'rgba(255,255,255,.8)':`rgba(${col},${a})`;x.stroke()}
 x.restore();
}

