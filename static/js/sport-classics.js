(() => {
 'use strict';
 const clamp=(n,a,b)=>Math.max(a,Math.min(b,n)),hypot=Math.hypot;
 const vel=(a,s)=>({vx:Math.cos(a*Math.PI/180)*s,vy:Math.sin(a*Math.PI/180)*s});
 const circles=(a,b,bounce=.86)=>{
    const dx=b.x-a.x,dy=b.y-a.y,d=hypot(dx,dy),min=a.r+b.r;
    if(d>=min||a.dead||b.dead)return false;
    const nx=d?dx/d:1,ny=d?dy/d:0,over=(min-d)/2;
    a.x-=nx*over;a.y-=ny*over;b.x+=nx*over;b.y+=ny*over;
    const v=(a.vx-b.vx)*nx+(a.vy-b.vy)*ny;
    if(v>0){const j=v*(1+bounce)/2;a.vx-=nx*j;a.vy-=ny*j;b.vx+=nx*j;b.vy+=ny*j;return j;}
    return false;
 };
 function bowlingScore(frames){
    let total=0;
    for(let i=0;i<Math.min(10,frames.length);i++){
        const f=frames[i];if(!f.length)break;
        if(i===9){total+=f.reduce((a,b)=>a+b,0);break;}
        const future=frames.slice(i+1).flat();
        if(f[0]===10){if(future.length>=2)total+=10+future[0]+future[1];}
        else if(f.length>=2){if(f[0]+f[1]===10){if(future.length)total+=10+future[0];}else total+=f[0]+f[1];}
    }return total;
 }
 class Bowling{
    constructor(){this.frames=[[]];this.done=false;this.angle=-90;this.power=70;this.clock=0;this.result='';this.rack();}
    rack(){this.pins=[];for(let r=0;r<4;r++)for(let c=0;c<=r;c++)this.pins.push({x:200+(c-r/2)*27,y:143-r*23,r:10,vx:0,vy:0,fall:false,dead:false});this.resetBall();}
    resetBall(){this.ball={x:200,y:452,r:14,vx:0,vy:0};this.rolling=false;this.elapsed=0;this.before=this.pins.filter(p=>!p.dead).length;}
    aim(a,p){this.angle=clamp(a,-100,-80);this.power=clamp(p,10,100);}
    launch(){if(this.done||this.rolling)return false;Object.assign(this.ball,vel(this.releaseAngle,230+this.power*5));this.rolling=true;this.elapsed=0;this.result='';return true;}
    get releaseAngle(){return this.angle+Math.sin(this.clock*4)*1.8;}
    get frame(){return this.frames.length;}
    get score(){return bowlingScore(this.frames);}
    step(dt){
        if(!this.rolling){this.clock+=dt;return;}
        const steps=Math.max(1,Math.ceil(dt/.005));
        for(let i=0;i<steps&&this.rolling;i++)this.substep(dt/steps);
    }
    substep(dt){
        this.elapsed+=dt;const b=this.ball;
        if(!b.dead){b.x+=b.vx*dt;b.y+=b.vy*dt;if(b.x<76||b.x>324||b.y<-20){b.dead=true;}}
        for(const pin of this.pins){
            if(pin.dead)continue;
            const impact=circles(b,pin,.7);
            if(impact>40)pin.fall=true;
            pin.x+=pin.vx*dt;pin.y+=pin.vy*dt;
            const drag=Math.pow(.97,dt*60);pin.vx*=drag;pin.vy*=drag;
            if(pin.x<48||pin.x>352||pin.y<-18){pin.fall=true;pin.dead=true;}
        }
        for(let i=0;i<this.pins.length;i++)for(let j=i+1;j<this.pins.length;j++){
            const a=this.pins[i],p=this.pins[j],hit=circles(a,p,.75);
            if(hit>29&&(a.fall||p.fall)){a.fall=true;p.fall=true;}
        }
        if(this.elapsed>3.1||(this.elapsed>1.3&&b.dead&&this.pins.every(p=>p.dead||hypot(p.vx,p.vy)<8))){
            const knocked=this.before-this.pins.filter(p=>!p.dead&&!p.fall).length;
            for(const p of this.pins){if(p.fall)p.dead=true;else{p.vx=p.vy=0;}}
            this.recordRoll(Math.min(this.before,knocked));
        }
    }
    recordRoll(n){
        const f=this.frames[this.frames.length-1],prev=f.slice();
        f.push(clamp(n,0,this.before));this.rolling=false;
        this.result=n===10?'Strike !':prev.length===1&&prev[0]+n===10?'Spare !':n+' quilles';
        if(this.frame<10){
            if(f[0]===10||f.length===2){this.frames.push([]);this.rack();}
            else this.resetBall();
        }else{
            if(f.length===1){if(f[0]===10)this.rack();else this.resetBall();}
            else if(f.length===2){
                if(f[0]!==10&&f[0]+f[1]<10)this.done=true;
                else if(f[0]!==10||f[1]===10)this.rack();else this.resetBall();
            }else this.done=true;
        }
    }
 }
 const numbers=[20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5];
 function dartScore(x,y){
    const dx=x-200,dy=y-200,r=hypot(dx,dy);
    if(r>180)return {score:0,double:false};
    if(r<=8)return {score:50,double:true};
    if(r<=18)return {score:25,double:false};
    const a=(Math.atan2(dx,-dy)*180/Math.PI+369)%360;
    const n=numbers[Math.floor(a/18)];
    if(r>=163)return {score:n*2,double:true};
    if(r>=90&&r<=106)return {score:n*3,double:false};
    return {score:n,double:false};
 }
 class Darts{
    constructor(){this.remaining=501;this.turnStart=501;this.darts=0;this.inTurn=0;this.turn=1;this.aim={x:200,y:200};this.time=0;this.done=false;this.hits=[];this.result='';}
    target(x,y){this.aim={x:clamp(x,12,388),y:clamp(y,12,388)};}
    get reticle(){return {x:this.aim.x+Math.sin(this.time*5.2)*12,y:this.aim.y+Math.cos(this.time*6.8)*10};}
    step(dt){this.time+=dt;}
    launch(){
        if(this.done)return;
        const p=this.reticle,hit=dartScore(p.x,p.y);this.record(hit,p);
    }
    record(hit,p={x:200,y:200}){
        if(this.done)return;
        this.darts++;this.inTurn++;this.hits.push(p);this.hits=this.hits.slice(-3);
        const left=this.remaining-hit.score;
        if(left<0||left===1||(left===0&&!hit.double)){this.remaining=this.turnStart;this.result='Volée annulée';this.newTurn();}
        else{this.remaining=left;this.result=hit.score+' points';if(left===0)this.done=true;else if(this.inTurn===3)this.newTurn();}
    }
    newTurn(){this.inTurn=0;this.turn++;this.turnStart=this.remaining;this.hits=[];}
 }
 class Penalty{
    constructor(mode='solo',random=Math.random){this.mode=mode;this.random=random;this.scores=[0,0];this.attempts=[0,0];this.shooter=1;this.phase='shot';this.shot=null;this.save=null;this.result='';this.delay=0;this.winner=null;this.last=null;}
    get chooser(){return this.phase==='shot'?this.shooter:1-this.shooter;}
    choose(zone){
        if(!Number.isInteger(zone)||zone<0||zone>4||this.winner!==null||this.phase==='result')return false;
        if(this.phase==='shot'){
            this.shot=zone;
            if(this.mode==='solo'){this.save=Math.floor(this.random()*5);this.resolve();}
            else this.phase='save';
        }else{
            this.save=zone;this.resolve();
        }return true;
    }
    resolve(){
        const goal=this.shot!==this.save;
        this.attempts[this.shooter]++;if(goal)this.scores[this.shooter]++;
        this.result=goal?'But !':'Arrêt !';this.last={shot:this.shot,save:this.save,goal,shooter:this.shooter};this.phase='result';this.delay=1.2;
    }
    step(dt){
        if(this.phase!=='result'||this.winner!==null)return;
        this.delay-=dt;if(this.delay>0)return;
        if(this.attempts[0]>=5&&this.attempts[0]===this.attempts[1]&&this.scores[0]!==this.scores[1]){this.winner=this.scores[0]>this.scores[1]?0:1;return;}
        this.shooter=1-this.shooter;this.last=null;
        if(this.mode==='solo'&&this.shooter===0){this.shot=Math.floor(this.random()*5);this.phase='save';}
        else{this.shot=null;this.phase='shot';}
        this.save=null;this.result='';
    }
 }
 const pockets=[[22,22],[378,22],[22,250],[378,250],[22,478],[378,478]];
 class Pool{
    constructor(mode='solo'){
        this.mode=mode;this.player=1;this.scores=[0,0];this.strokes=0;this.fouls=0;this.done=false;this.settled=true;this.angle=-90;this.power=70;
        this.cue={x:200,y:394,r:10,vx:0,vy:0,cue:true};
        this.balls=[this.cue];
        let count=0;for(let r=0;r<4&&count<8;r++)for(let c=0;c<=r&&count<8;c++){this.balls.push({x:200+(c-r/2)*22,y:150-r*20,r:10,vx:0,vy:0,id:++count});}
        this.sunk=0;this.turnSunk=0;this.scratch=false;
    }
    aim(a,p){this.angle=clamp(a,-180,180);this.power=clamp(p,10,100);}
    launch(){if(!this.settled||this.done)return false;Object.assign(this.cue,vel(this.angle,this.power*6.5));this.settled=false;this.strokes++;this.turnSunk=0;this.scratch=false;this.elapsed=0;return true;}
    step(dt){
        if(this.settled||this.done)return;
        const steps=Math.max(1,Math.ceil(dt/.005));
        for(let i=0;i<steps&&!this.settled;i++)this.substep(dt/steps);
    }
    substep(dt){
        this.elapsed+=dt;
        for(const b of this.balls){
            if(b.dead)continue;
            b.x+=b.vx*dt;b.y+=b.vy*dt;
            if(pockets.some(p=>hypot(b.x-p[0],b.y-p[1])<18)){b.dead=true;b.vx=b.vy=0;if(b.cue){this.scratch=true;this.fouls++;}else{this.sunk++;this.turnSunk++;this.scores[this.player]++;}continue;}
            if(b.x<22+b.r){b.x=22+b.r;b.vx=Math.abs(b.vx)*.82;}
            if(b.x>378-b.r){b.x=378-b.r;b.vx=-Math.abs(b.vx)*.82;}
            if(b.y<22+b.r){b.y=22+b.r;b.vy=Math.abs(b.vy)*.82;}
            if(b.y>478-b.r){b.y=478-b.r;b.vy=-Math.abs(b.vy)*.82;}
            const speed=hypot(b.vx,b.vy),slow=Math.max(0,speed-98*dt);
            if(speed){b.vx*=slow/speed;b.vy*=slow/speed;}
        }
        for(let i=0;i<this.balls.length;i++)for(let j=i+1;j<this.balls.length;j++)circles(this.balls[i],this.balls[j],.93);
        if(this.elapsed>12||this.balls.every(b=>b.dead||hypot(b.vx,b.vy)<3))this.endShot();
    }
    endShot(){
        for(const b of this.balls)b.vx=b.vy=0;
        if(this.scratch){
            const spots=[];for(let y=410;y>=60;y-=30)for(let x=50;x<360;x+=30)spots.push([x,y]);
            const pos=spots.find(([x,y])=>this.balls.every(b=>b.dead||b===this.cue||hypot(b.x-x,b.y-y)>22));
            this.cue.x=pos[0];this.cue.y=pos[1];this.cue.dead=false;
        }
        if(this.mode==='local'&&(this.scratch||!this.turnSunk))this.player=1-this.player;
        this.settled=true;if(this.sunk>=8)this.done=true;
    }
 }
 class Race{
    constructor(random=Math.random){this.random=random;this.x=200;this.targetX=200;this.distance=0;this.speed=260;this.elapsed=0;this.penalty=0;this.hits=0;this.traffic=[];this.next=400;this.done=false;this.slow=0;}
    steer(x){this.targetX=clamp(x,68,332);}
    get lap(){return Math.min(3,1+Math.floor(this.distance/1800));}
    get time(){return this.elapsed+this.penalty;}
    step(dt,direction=0){
        if(this.done)return;this.elapsed+=dt;
        if(direction)this.steer(this.x+direction*480*dt);
        this.x+=clamp(this.targetX-this.x,-480*dt,480*dt);
        this.slow=Math.max(0,this.slow-dt);const speed=this.slow>0?130:260;
        this.distance+=speed*dt;
        this.next-=speed*dt;
        if(this.next<0){const lane=1+Math.floor(this.random()*3);this.traffic.push({x:80+lane*60,y:-40,hit:false});this.next=280+this.random()*170;}
        for(const car of this.traffic){
            car.y+=(speed*.73)*dt;
            if(!car.hit&&Math.abs(car.x-this.x)<30&&Math.abs(car.y-410)<51){car.hit=true;this.hits++;this.penalty+=1.5;this.slow=.9;}
        }this.traffic=this.traffic.filter(c=>c.y<550);
        if(this.distance>=5400)this.done=true;
    }
 }
 const gatePositions=[130,250,275,145,115,235,290,170,100,200,280,150];
 class Slalom{
    constructor(){this.x=200;this.targetX=200;this.distance=0;this.elapsed=0;this.passed=0;this.missed=0;this.done=false;this.gates=gatePositions.map((x,i)=>({x,at:400+i*235,checked:false}));}
    steer(x){this.targetX=clamp(x,28,372);}
    get time(){return this.elapsed+2*this.missed;}
    step(dt,dir=0){
        if(this.done)return;this.elapsed+=dt;
        if(dir)this.steer(this.x+dir*420*dt);this.x+=clamp(this.targetX-this.x,-420*dt,420*dt);
        this.distance+=230*dt;
        for(const g of this.gates){
            if(!g.checked&&this.distance>=g.at){g.checked=true;if(Math.abs(this.x-g.x)<44)this.passed++;else this.missed++;}
        }
        if(this.passed+this.missed===this.gates.length)this.done=true;
    }
 }
 if(typeof module!=='undefined'&&module.exports){module.exports={Bowling,bowlingScore,Darts,dartScore,Penalty,Pool,Race,Slalom};return;}
 const main=document.getElementById('sportClassic');if(!main)return;
 const $=id=>document.getElementById(id),kind=main.dataset.game,canvas=$('scCanvas'),ctx=canvas.getContext('2d');
 const isBow=kind==='bowling',isDart=kind==='flechettes',isPenalty=kind==='penalty',isPool=kind==='billard',isRace=kind==='course-auto',steer=isRace||kind==='slalom',aimed=isBow||isPool;
 const angle=$('scAngle'),power=$('scPower'),shoot=$('scShoot'),overlay=$('scOverlay'),start=$('scStart'),pause=$('scPause'),reset=$('scReset');
 let game,phase='ready',mode='solo',last=0,pointer=null;
 const keys=new Set();
 const storageKey='playbed-sport-classic:'+kind;let best=0;
 try{const b=Number(localStorage.getItem(storageKey));if(Number.isFinite(b)&&b>=0)best=b;}catch{}
 const names=()=>[mode==='solo'?'Ordinateur':'Joueur 2',main.dataset.player||'Joueur 1'];
 function saveBest(value,less=false){if(!best||(less?value<best:value>best)){best=value;try{localStorage.setItem(storageKey,String(value));}catch{}}}
 function format(t){return t.toFixed(1)+' s';}
 function banner(title,message,label){window.PlayBedMotion?.result($('scTitle'));$('scTitle').textContent=title;$('scMessage').textContent=message;start.textContent=label;overlay.hidden=false;$('scStatus').textContent=title+'. '+message;}
 function readyToShoot(){return phase==='playing'&&!game.done&&(isBow?!game.rolling:game.settled);}
 function update(){
    let labels,values;
    if(isBow){labels=['Frame','Score','Record'];values=[game.frame+'/10',game.score,best];}
    else if(isDart){labels=['Restant','Fléchettes','Record'];values=[game.remaining,game.darts,best||'Aucun'];}
    else if(isPenalty){labels=[names()[1],'Séance',names()[0]];values=[game.scores[1],Math.max(...game.attempts)+'/5',game.scores[0]];}
    else if(isPool&&mode==='local'){labels=[names()[1],'À jouer',names()[0]];values=[game.scores[1],names()[game.player],game.scores[0]];}
    else if(isPool){labels=['Billes','Coups','Fautes'];values=[game.sunk+'/8',game.strokes,game.fouls];}
    else if(isRace){labels=['Tour','Chrono','Chocs'];values=[game.lap+'/3',format(game.time),game.hits];}
    else{labels=['Portes','Chrono','Manquées'];values=[game.passed+'/12',format(game.time),game.missed];}
    labels.forEach((v,i)=>{const label=$('scLabel'+(i+1)),stat=$('scStat'+(i+1));if(label.textContent!==v)label.textContent=v;if(stat.textContent!==String(values[i]))stat.textContent=values[i];});
    pause.disabled=phase!=='playing'&&phase!=='paused';{const label=phase==='paused'?'Reprendre':'Pause';if(pause.textContent!==label)pause.textContent=label;}
    if(aimed){shoot.disabled=!readyToShoot();angle.disabled=!readyToShoot();power.disabled=!readyToShoot();}
    if(isPenalty)main.querySelectorAll('[data-zone]').forEach(b=>b.disabled=phase!=='playing'||game.phase==='result');
    if(isDart)$('scThrow').disabled=phase!=='playing'||game.done;
 }
 function syncAim(){if(aimed){angle.value=game.angle;power.value=game.power;}}
 function prepare(){
    phase='ready';keys.clear();pointer=null;last=0;
    game=isBow?new Bowling():isDart?new Darts():isPenalty?new Penalty(mode):isPool?new Pool(mode):isRace?new Race():new Slalom();
    syncAim();
    banner('Prêt à jouer ?',isBow?'Dix frames pour faire tomber les quilles.':isDart?'Vise le zéro en terminant sur un double.':isPenalty?'Choisis les zones de tir et de plongeon.':isPool?'Empoche les huit billes de couleur.':isRace?'Trois tours, évite le trafic.':'Passe entre les fanions.','Jouer');
    update();draw();
 }
 function begin(){if(phase==='done')prepare();phase='playing';last=0;overlay.hidden=true;canvas.focus({preventScroll:true});update();draw();}
 function togglePause(){if(phase==='playing'){phase='paused';keys.clear();pointer=null;banner('En pause','La partie est arrêtée.','Reprendre');}else if(phase==='paused')begin();update();}
 function finish(){
    phase='done';
    if(isBow){saveBest(game.score);banner('Partie terminée',game.score+' points. Record : '+best+'.','Rejouer');}
    else if(isDart){saveBest(game.darts,true);banner('501 terminé !',game.darts+' fléchettes. Record : '+best+'.','Rejouer');}
    else if(isPenalty){banner(names()[game.winner]+' gagne !',game.scores[1]+' à '+game.scores[0]+'.','Revanche');}
    else if(isPool){if(mode==='solo'){saveBest(game.strokes+game.fouls,true);banner('Table nettoyée',game.strokes+' coups, '+game.fouls+' fautes.','Rejouer');}
      else banner(game.scores[0]===game.scores[1]?'Égalité !':names()[game.scores[1]>game.scores[0]?1:0]+' gagne !',game.scores[1]+' à '+game.scores[0]+'.','Revanche');}
    else{saveBest(game.time,true);banner(isRace?'Arrivée !':'Descente terminée',format(game.time)+' avec pénalités. Record : '+format(best)+'.','Rejouer');}
    if(isPenalty)window.PlayBedMotion?.duelResult($('scTitle'),game.winner,1,mode,names(),-1);
    else if(isPool&&mode!=='solo')window.PlayBedMotion?.duelResult($('scTitle'),game.scores[0]===game.scores[1]?-1:game.scores[1]>game.scores[0]?1:0,1,mode,names(),-1);
    else window.PlayBedMotion?.result($('scTitle'),isDart||isPool?'win':'complete');
    update();draw();
 }
 function line(x1,y1,x2,y2,color,width=1){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();}
 function rect(x,y,w,h,r,fill){ctx.fillStyle=fill;ctx.beginPath();if(ctx.roundRect)ctx.roundRect(x,y,w,h,r);else ctx.rect(x,y,w,h);ctx.fill();}
 function circle(x,y,r,fill,stroke=null){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.stroke();}}
 function text(t,x,y,size,color='#f4f4e3'){ctx.fillStyle=color;ctx.font='700 '+size+'px system-ui';ctx.textAlign='center';ctx.fillText(t,x,y);}
 function drawBow(){
    rect(0,0,400,500,0,'#1b2d38');rect(56,0,288,500,0,'#273946');rect(76,0,248,500,0,'#c79a65');
    for(let i=0;i<8;i++)rect(76+i*31,0,14,500,0,'#d7ad78');
    for(let i=0;i<8;i++)line(76+i*31,0,76+i*31,500,'#a88054');
    line(76,405,324,405,'#6b5039',3);for(let i=0;i<5;i++){const x=120+40*i;ctx.fillStyle='#775b42';ctx.beginPath();ctx.moveTo(x,230);ctx.lineTo(x-3,238);ctx.lineTo(x+3,238);ctx.fill();}
    for(const p of game.pins){if(p.dead)continue;circle(p.x,p.y+3,p.r+1,'#805f45');circle(p.x,p.y,p.r,p.fall?'#d2d7d1':'#fff3db');circle(p.x,p.y-2,4,'#de6a59');}
    const b=game.ball;
    if(!b.dead){circle(b.x,b.y+3,b.r+1,'#75614b');circle(b.x,b.y,b.r,'#345676');for(const [x,y] of [[-4,-3],[4,-3],[0,4]])circle(b.x+x,b.y+y,2.4,'#182c43');}
    if(!game.rolling&&phase==='playing'){const v=vel(game.releaseAngle,170);ctx.setLineDash([6,6]);line(b.x,b.y,b.x+v.vx,b.y+v.vy,'#26465e',2);ctx.setLineDash([]);}
    if(game.result&&!game.rolling)text(game.result,200,185,20,'#253950');
    const f=game.frames.slice(0,10);
    for(let i=0;i<10;i++){const x=80+i*24;rect(x,474,22,22,3,'#33414b');text(f[i]?.[0]===10?'X':f[i]?.length?String(f[i].reduce((a,b)=>a+b,0)):'·',x+11,489,11);}
 }
 function sector(cx,cy,inner,outer,a,b,color){
    ctx.fillStyle=color;ctx.beginPath();ctx.arc(cx,cy,outer,a,b);ctx.arc(cx,cy,inner,b,a,true);ctx.closePath();ctx.fill();
 }
 function drawDarts(){
    rect(0,0,400,400,0,'#16242b');circle(200,200,185,'#263944');
    for(let i=0;i<20;i++){
        const a=(-99+i*18)*Math.PI/180,b=a+Math.PI/10,light=i%2===0;
        sector(200,200,18,180,a,b,light?'#e1d7be':'#273832');
        sector(200,200,90,106,a,b,light?'#d66c4e':'#55936b');
        sector(200,200,163,180,a,b,light?'#d66c4e':'#55936b');
        const mid=(a+b)/2;text(numbers[i],200+190*Math.cos(mid),204+190*Math.sin(mid),11,'#e5e9e3');
    }
    circle(200,200,18,'#55936b');circle(200,200,8,'#d66c4e');
    for(const hit of game.hits){circle(hit.x,hit.y,4,'#ffd56d','#17232b');line(hit.x,hit.y,hit.x+4,hit.y-9,'#ffd56d',2);}
    if(phase==='playing'){const p=game.reticle;circle(p.x,p.y,9,null,'#ffec93');line(p.x-13,p.y,p.x+13,p.y,'#ffec93',1);line(p.x,p.y-13,p.x,p.y+13,'#ffec93',1);}
    if(game.result)text(game.result,200,394,13);
 }
 const zones=[[105,92],[295,92],[200,152],[105,190],[295,190]];
 function drawPenalty(){
    rect(0,0,400,400,0,'#315a3b');for(let i=0;i<8;i++)rect(i*50,0,25,400,0,'#3a6743');
    ctx.strokeStyle='#e7e6cb';ctx.lineWidth=3;ctx.strokeRect(54,48,292,170);ctx.strokeRect(18,34,364,300);
    for(let x=65;x<345;x+=20)line(x,48,x,218,'#ffffff28');for(let y=55;y<218;y+=20)line(54,y,346,y,'#ffffff28');
    for(let i=0;i<5;i++){const [x,y]=zones[i];circle(x,y,29,'#253b37a0','#d3e6ba');text(String(i+1),x,y+5,16);}
    const reveal=game.last;
    let keeper=[200,176],ball=[200,330];
    if(reveal){
        const f=window.PlayBedMotion?.enabled()?Math.max(0,Math.min(1,(1.2-game.delay)/.3)):1;
        const to=zones[reveal.shot],save=zones[reveal.save],e=1-(1-f)**2;
        keeper=[200+(save[0]-200)*e,176+(save[1]-176)*e];
        ball=[200+(to[0]-200)*e,330+(to[1]-330)*e-32*Math.sin(Math.PI*e)];
    }
    rect(keeper[0]-17,keeper[1]-14,34,28,8,'#f3bf63');circle(keeper[0],keeper[1]-20,8,'#e9c2a0');
    circle(ball[0],ball[1],9,'#f6f2cf','#344a3d');
    if(reveal)text(game.result,200,275,28,'#fff5cf');
    else text(names()[game.chooser]+(game.phase==='shot'?' : tire':' : plonge'),200,270,16);
 }
 const ballColors=['#eeb956','#659ccc','#df7862','#956bc2','#e1b068','#70ad7b','#cb84aa','#344653'];
 function drawPool(){
    rect(0,0,400,500,0,'#57392b');rect(10,10,380,480,12,'#946d4a');rect(22,22,356,456,8,'#30624e');
    for(const p of pockets)circle(p[0],p[1],18,'#14231c');
    for(const b of game.balls){if(b.dead)continue;circle(b.x+2,b.y+3,b.r+1,'#1b3d31');circle(b.x,b.y,b.r,b.cue?'#f7f4df':ballColors[b.id-1]);if(!b.cue){circle(b.x,b.y,4,'#f6f2d8');text(String(b.id),b.x,b.y+2.5,6,'#293c36');}}
    if(game.settled&&!game.done&&phase==='playing'){const b=game.cue,v=vel(game.angle,game.power*1.6);ctx.setLineDash([5,5]);line(b.x,b.y,b.x+v.vx,b.y+v.vy,'#f0efd8',2);ctx.setLineDash([]);}
 }
 function drawRace(){
    rect(0,0,400,500,0,'#254a35');rect(54,0,292,500,0,'#26343d');
    line(62,0,62,500,'#f6ede0',3);line(338,0,338,500,'#f6ede0',3);
    const scroll=game.distance%72;
    for(let y=-72+scroll;y<500;y+=72){rect(62,y,9,36,0,'#d56b55');rect(329,y,9,36,0,'#d56b55');for(let x of [154,246])rect(x,y,3,38,1,'#d7dbcd');}
    for(const c of game.traffic){car(c.x,c.y,c.hit?'#78838a':'#d99b59');}
    if(game.distance%1800>1660){for(let i=0;i<18;i++)rect(62+i*15,(game.distance%1800-1660)*3,15,12,0,i%2?'#dadbd2':'#26343d');}
    car(game.x,410,'#bdf764');
    if(game.slow>0)text('Collision +1,5 s',200,70,17,'#ffbb8c');
 }
 function car(x,y,col){rect(x-17,y-24,34,48,8,col);rect(x-12,y-11,24,17,4,'#375568');rect(x-10,y+12,20,7,3,'#31535e');for(let side of [-1,1]){rect(x+side*17-4,y-15,8,12,2,'#19252b');rect(x+side*17-4,y+12,8,12,2,'#19252b');}}
 function drawSlalom(){
    rect(0,0,400,500,0,'#c0d8dd');
    for(let i=0;i<12;i++){const y=((i*55+game.distance*.5)%620)-55;rect(0,y,400,20,0,'#d5e5e5');}
    for(const g of game.gates){if(g.checked)continue;const y=410-(g.at-game.distance);
        if(y<0||y>500)continue;
        for(const [x,c] of [[g.x-50,'#c4554d'],[g.x+50,'#436fae']]){line(x,y-20,x,y+10,'#4a656d',3);rect(x,y-20,22,12,1,c);}
        ctx.setLineDash([5,6]);line(g.x-50,y+10,g.x+50,y+10,'#5e919c',2);ctx.setLineDash([]);
    }
    const x=game.x;line(x-8,410,x-13,435,'#24435d',4);line(x+8,410,x+13,435,'#24435d',4);rect(x-10,395,20,30,7,'#e68258');circle(x,389,9,'#31546b');
 }
 let dartImpact=null;
 function draw(){
    const fx=window.PlayBedMotion;
    if(isBow){drawBow();fx?.canvasImpact(ctx,game,game.frames.reduce((n,f)=>n+f.length,0),{x:200,y:100});}
    else if(isDart){drawDarts();fx?.canvasImpact(ctx,game,game.darts,dartImpact);}
    else if(isPenalty){drawPenalty();if(game.last){const p=zones[game.last.shot];fx?.canvasImpact(ctx,game,game.attempts.join('/'),{x:p[0],y:p[1]},game.last.goal?'#ffe2a0':'#b8e3f0');}else fx?.canvasImpact(ctx,game,game.attempts.join('/'),null);}
    else if(isPool){drawPool();const p=game.balls.filter(b=>b.dead&&!b.cue).at(-1);fx?.canvasImpact(ctx,game,game.sunk,p);}
    else if(isRace){drawRace();fx?.canvasImpact(ctx,game,game.hits,{x:game.x,y:410},'#ffb697');}
    else{drawSlalom();fx?.canvasImpact(ctx,game,game.passed+game.missed,{x:game.x,y:407});}
 }
 function frame(now){
    if(!last)last=now;const dt=Math.min(now-last,50)/1000;last=now;
    if(phase==='playing'){
        if(steer)game.step(dt,Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft')));else game.step(dt);
        if(isPenalty?game.winner!==null:game.done)finish();else{update();draw();}
    }requestAnimationFrame(frame);
 }
 function launch(){if(readyToShoot()){game.launch();canvas.focus({preventScroll:true});update();}}
 function dart(){if(phase==='playing'){dartImpact=game.reticle;game.launch();canvas.focus({preventScroll:true});update();draw();}}
 function penalty(zone){
    if(phase!=='playing')return;
    if(game.choose(zone)&&mode==='local'&&game.phase==='save'){
        phase='handoff';banner('Au gardien',names()[game.chooser]+', choisis ton plongeon. Le tir reste secret.','Continuer');
    }
    update();draw();
 }
 start.addEventListener('click',begin);pause.addEventListener('click',togglePause);reset.addEventListener('click',prepare);
 main.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>{if(mode===b.dataset.mode)return;mode=b.dataset.mode;main.querySelectorAll('[data-mode]').forEach(p=>{p.classList.toggle('selected',p===b);p.setAttribute('aria-pressed',String(p===b));});prepare();}));
 if(aimed){for(const input of [angle,power])input.addEventListener('input',()=>{game.aim(Number(angle.value),Number(power.value));draw();});shoot.addEventListener('click',launch);}
 if(isDart)$('scThrow').addEventListener('click',dart);
 if(isPenalty)main.querySelectorAll('[data-zone]').forEach(b=>b.addEventListener('click',()=>penalty(Number(b.dataset.zone))));
 if(steer)main.querySelectorAll('[data-steer]').forEach(b=>{
    const k=Number(b.dataset.steer)<0?'ArrowLeft':'ArrowRight';
    b.addEventListener('pointerdown',e=>{if(phase==='playing'){keys.add(k);b.setPointerCapture(e.pointerId);e.preventDefault();}});
    for(const event of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(event,()=>keys.delete(k));
 });
 document.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||!main.contains(document.activeElement))return;
    if(e.key==='Escape'&&(phase==='playing'||phase==='paused')){e.preventDefault();togglePause();return;}
    if(phase!=='playing'||['INPUT','BUTTON'].includes(document.activeElement?.tagName))return;
    if(steer&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();keys.add(e.key);}
    else if(aimed&&readyToShoot()){
        if(e.key===' '||e.key==='Enter'){e.preventDefault();launch();}
        else if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();game.aim(game.angle+(e.key==='ArrowLeft'?-3:e.key==='ArrowRight'?3:0),game.power+(e.key==='ArrowUp'?3:e.key==='ArrowDown'?-3:0));syncAim();draw();}
    }else if(isDart){
        if(e.key===' '||e.key==='Enter'){e.preventDefault();dart();}
        else if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();game.target(game.aim.x+(e.key==='ArrowLeft'?-5:e.key==='ArrowRight'?5:0),game.aim.y+(e.key==='ArrowUp'?-5:e.key==='ArrowDown'?5:0));}
    }else if(isPenalty&&/^[1-5]$/.test(e.key)){e.preventDefault();penalty(Number(e.key)-1);}
 });
 document.addEventListener('keyup',e=>keys.delete(e.key));
 function point(e){const r=canvas.getBoundingClientRect();return {x:(e.clientX-r.left)*canvas.width/r.width,y:(e.clientY-r.top)*canvas.height/r.height};}
 function aimAt(p){const dx=p.x-pointer.x,dy=p.y-pointer.y,d=hypot(dx,dy);if(d>8){game.aim(Math.atan2(dy,dx)*180/Math.PI,d*.4);pointer.moved=true;syncAim();}}
 canvas.addEventListener('pointerdown',e=>{
    if(phase!=='playing')return;const p=point(e);
    if(isDart){game.target(p.x,p.y);return;}
    if(isPenalty){const i=zones.findIndex(([x,y])=>hypot(x-p.x,y-p.y)<35);if(i>=0)penalty(i);return;}
    if(steer){game.steer(p.x);pointer={id:e.pointerId};}
    else if(aimed&&readyToShoot()){
        const b=isBow?game.ball:game.cue;if(hypot(p.x-b.x,p.y-b.y)>42)return;pointer={id:e.pointerId,x:p.x,y:p.y,moved:false};
    }else return;
    canvas.setPointerCapture(e.pointerId);e.preventDefault();
 });
 canvas.addEventListener('pointermove',e=>{if(phase!=='playing')return;const p=point(e);if(steer&&pointer?.id===e.pointerId)game.steer(p.x);else if(aimed&&pointer?.id===e.pointerId)aimAt(p);});
 canvas.addEventListener('pointerup',e=>{if(pointer?.id!==e.pointerId)return;if(aimed){aimAt(point(e));if(pointer.moved)launch();}pointer=null;});
 canvas.addEventListener('pointercancel',e=>{if(pointer?.id===e.pointerId)pointer=null;});
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&phase==='playing')togglePause();});
 window.addEventListener('blur',()=>{keys.clear();pointer=null;if(phase==='playing')togglePause();});
 prepare();requestAnimationFrame(frame);
})();
