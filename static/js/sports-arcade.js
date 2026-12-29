(() => {
    'use strict';
    const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
    const hypot=Math.hypot;
    const velocity=(angle,speed)=>({vx:Math.cos(angle*Math.PI/180)*speed,vy:Math.sin(angle*Math.PI/180)*speed});
    class Basket {
        constructor(){this.score=0;this.shots=0;this.done=false;this.flying=false;this.hoop={x:300,y:180};this.angle=-68;this.power=73;this.resetBall();}
        resetBall(){
            const positions=[[80,420],[135,425],[55,390],[112,447],[180,420]];
            const [x,y]=positions[this.shots%positions.length];this.ball={x,y,vx:0,vy:0,r:10};this.flying=false;this.hit=false;this.elapsed=0;this.result='';
        }
        aim(angle,power){this.angle=clamp(angle,-170,-10);this.power=clamp(power,10,100);}
        launch(){
            if(this.flying||this.done)return false;
            Object.assign(this.ball,velocity(this.angle,this.power*9));
            this.flying=true;this.elapsed=0;return true;
        }
        step(dt){
            if(!this.flying)return;
            const b=this.ball;let frames=Math.max(1,Math.ceil(dt*hypot(b.vx,b.vy)/3));
            for(let i=0;i<frames&&this.flying;i++)this.substep(dt/frames);
        }
        substep(dt){
            const b=this.ball,prevY=b.y;b.vy+=700*dt;b.x+=b.vx*dt;b.y+=b.vy*dt;this.elapsed+=dt;
            if(!this.hit&&b.vy>0&&prevY<=this.hoop.y&&b.y>this.hoop.y&&Math.abs(b.x-this.hoop.x)<23){this.score++;this.hit=true;this.result='Panier !';}
            for(const x of [this.hoop.x-32,this.hoop.x+32]){
                const dx=b.x-x,dy=b.y-this.hoop.y,d=hypot(dx,dy),radius=b.r+3;
                if(d<radius&&d>0){
                    const nx=dx/d,ny=dy/d,dot=b.vx*nx+b.vy*ny;
                    b.x=x+nx*radius;b.y=this.hoop.y+ny*radius;
                    if(dot<0){b.vx-=1.55*dot*nx;b.vy-=1.55*dot*ny;}
                }
            }
            if(b.x<b.r){b.x=b.r;b.vx=Math.abs(b.vx)*.6;}
            if(b.x>400-b.r){b.x=400-b.r;b.vx=-Math.abs(b.vx)*.6;}
            if(b.y>500+b.r||this.elapsed>4){
                this.shots++;this.flying=false;
                if(this.shots>=10){this.done=true;return;}
                const result=this.hit?'Panier !':'Tir manqué';
                this.resetBall();this.result=result;
            }
        }
        trajectory(){
            const v=velocity(this.angle,this.power*9),points=[];
            for(let t=.08;t<1.6;t+=.08){const x=this.ball.x+v.vx*t,y=this.ball.y+v.vy*t+350*t*t;if(x<0||x>400||y>500)break;points.push([x,y]);}
            return points;
        }
    }

    class Hockey{
        constructor(mode='solo',difficulty='normal'){
            this.mode=mode;this.difficulty=difficulty;this.scores=[0,0];this.winner=null;
            this.pads=[{x:200,y:90,r:25,vx:0,vy:0},{x:200,y:410,r:25,vx:0,vy:0}];
            this.targets=this.pads.map(p=>({x:p.x,y:p.y}));this.neutralSide=0;this.serve(1);
        }
        serve(side,neutral=false){
            this.puck={x:200,y:250,vx:0,vy:side===1?150:-150,r:12};this.delay=.6;
            this.stallAnchor={x:200,y:250};this.stallTime=0;this.resetNotice=neutral;
        }
        target(side,x,y){
            this.targets[side]={x:clamp(x,28,372),y:side===0?clamp(y,30,222):clamp(y,278,470)};
        }
        step(dt,input=[{x:0,y:0},{x:0,y:0}]){
            if(this.winner!==null)return;
            const frames=Math.max(1,Math.ceil(dt/.005));
            for(let i=0;i<frames&&this.winner===null;i++)this.substep(dt/frames,input);
        }
        substep(dt,input){
            const puck=this.puck;
            if(this.mode==='solo'){
                const attacking=puck.y<242;
                this.target(0,attacking?puck.x:200,attacking?clamp(puck.y-22,48,210):70);
            }
            for(let i=0;i<2;i++){
                if(i!==0||this.mode==='local'){
                    const move=input[i];
                    if(move.x||move.y)this.target(i,this.pads[i].x+move.x*470*dt,this.pads[i].y+move.y*470*dt);
                }
                const p=this.pads[i],t=this.targets[i],dx=t.x-p.x,dy=t.y-p.y,d=hypot(dx,dy);
                const max=i===0&&this.mode==='solo'?({easy:190,normal:330,hard:480}[this.difficulty]):840;
                const f=d?Math.min(1,max*dt/d):0;
                p.vx=dx*f/dt;p.vy=dy*f/dt;p.x+=dx*f;p.y+=dy*f;
            }
            if(this.delay>0){
                this.delay=Math.max(0,this.delay-dt);
                if(this.delay===0)this.resetNotice=false;
                this.stallAnchor={x:puck.x,y:puck.y};this.stallTime=0;return;
            }
            puck.x+=puck.vx*dt;puck.y+=puck.vy*dt;
            const friction=Math.pow(.992,dt*60);puck.vx*=friction;puck.vy*=friction;
            if(puck.x<puck.r){puck.x=puck.r;puck.vx=Math.abs(puck.vx);}
            if(puck.x>400-puck.r){puck.x=400-puck.r;puck.vx=-Math.abs(puck.vx);}
            const gap=puck.x>138+puck.r&&puck.x<262-puck.r;
            if(!gap&&puck.y<puck.r){puck.y=puck.r;puck.vy=Math.abs(puck.vy);}
            if(!gap&&puck.y>500-puck.r){puck.y=500-puck.r;puck.vy=-Math.abs(puck.vy);}
            if(puck.y<-puck.r||puck.y>500+puck.r){
                const scorer=puck.y<0?1:0;this.scores[scorer]++;
                if(this.scores[scorer]>=6){this.winner=scorer;return;}
                this.serve(1-scorer);return;
            }
            for(const p of this.pads){
                const dx=puck.x-p.x,dy=puck.y-p.y,d=hypot(dx,dy),r=p.r+puck.r;
                if(d>=r)continue;
                const nx=d?dx/d:0,ny=d?dy/d:(p.y<250?1:-1);
                const relative=(puck.vx-p.vx)*nx+(puck.vy-p.vy)*ny;
                puck.x=p.x+nx*r;puck.y=p.y+ny*r;
                if(relative<0){puck.vx-=1.85*relative*nx;puck.vy-=1.85*relative*ny;}
                else if(hypot(puck.vx,puck.vy)<30){puck.vx=nx*75;puck.vy=ny*75;}
                const speed=hypot(puck.vx,puck.vy);
                if(speed>840){puck.vx*=840/speed;puck.vy*=840/speed;}
            }
            // A pad collision may push the puck outside a wall. Keep it on the ice,
            // except inside the goal opening, where the normal goal rule applies.
            if(puck.x<puck.r){puck.x=puck.r;puck.vx=Math.abs(puck.vx);}
            if(puck.x>400-puck.r){puck.x=400-puck.r;puck.vx=-Math.abs(puck.vx);}
            const inGoal=puck.x>138+puck.r&&puck.x<262-puck.r;
            if(!inGoal&&puck.y<puck.r){puck.y=puck.r;puck.vy=Math.abs(puck.vy);}
            if(!inGoal&&puck.y>500-puck.r){puck.y=500-puck.r;puck.vy=-Math.abs(puck.vy);}
            // Watch actual displacement, not speed or pad contact. Slow shots continue.
            if(hypot(puck.x-this.stallAnchor.x,puck.y-this.stallAnchor.y)>=3){
                this.stallAnchor={x:puck.x,y:puck.y};this.stallTime=0;
            }else if((this.stallTime+=dt)>=2){
                const side=puck.y<250?0:puck.y>250?1:this.neutralSide;
                this.neutralSide=1-side;this.serve(side,true);
            }
        }
    }

    class Runner{
        constructor(random=Math.random){
            this.random=random;this.y=264;this.vy=0;this.ground=264;this.x=82;
            this.distance=0;this.passed=0;this.speed=215;this.done=false;this.obstacles=[];this.spawnRemaining=480;
        }
        jump(){if(this.done||this.y<this.ground-.1)return false;this.vy=-520;return true;}
        get score(){return Math.floor(this.distance/10);}
        step(dt){
            if(this.done)return;
            const frames=Math.max(1,Math.ceil(dt/.012));
            for(let i=0;i<frames&&!this.done;i++)this.substep(dt/frames);
        }
        substep(dt){
            this.distance+=this.speed*dt;this.speed=Math.min(490,215+this.distance/35);
            this.vy+=1380*dt;this.y+=this.vy*dt;
            if(this.y>=this.ground){this.y=this.ground;this.vy=0;}
            this.spawnRemaining-=this.speed*dt;
            if(this.spawnRemaining<=0){
                const h=26+Math.floor(this.random()*42),w=22+Math.floor(this.random()*21);
                this.obstacles.push({x:620,y:this.ground-h,w,h,passed:false});
                this.spawnRemaining=this.speed*(1.15+this.random()*.65)+w;
            }
            for(const o of this.obstacles){
                o.x-=this.speed*dt;
                if(this.x+12>o.x+2&&this.x-12<o.x+o.w-2&&this.y>o.y+3&&this.y-30<o.y+o.h){
                    this.done=true;return;
                }
                if(!o.passed&&o.x+o.w<this.x-12){o.passed=true;this.passed++;}
            }
            this.obstacles=this.obstacles.filter(o=>o.x+o.w>0);
        }
    }

    const holes=[
        {start:[85,410],hole:[315,82],walls:[{x:12,y:12,w:376,h:12},{x:145,y:180,w:110,h:25}]},
        {start:[320,420],hole:[80,75],walls:[{x:25,y:250,w:250,h:20},{x:180,y:115,w:195,h:20}]},
        {start:[80,440],hole:[315,70],walls:[{x:130,y:125,w:22,h:280},{x:255,y:125,w:22,h:280}]},
        {start:[315,435],hole:[90,72],walls:[{x:130,y:330,w:248,h:22},{x:22,y:220,w:248,h:22},{x:130,y:110,w:248,h:22}]},
        {start:[200,440],hole:[200,55],walls:[{x:22,y:350,w:145,h:24},{x:233,y:350,w:145,h:24},{x:105,y:245,w:190,h:25},{x:22,y:130,w:145,h:24},{x:233,y:130,w:145,h:24}]},
    ];
    class Golf{
        constructor(){this.index=0;this.total=0;this.holeShots=0;this.done=false;this.angle=-90;this.power=60;this.setup();}
        setup(){
            const layout=holes[this.index];
            this.ball={x:layout.start[0],y:layout.start[1],vx:0,vy:0,r:8};
            this.cup={x:layout.hole[0],y:layout.hole[1],r:12};this.walls=layout.walls;
            this.settled=true;this.holeShots=0;this.holed=false;this.wait=0;
        }
        aim(angle,power){this.angle=clamp(angle,-180,180);this.power=clamp(power,10,100);}
        launch(){
            if(!this.settled||this.holed||this.done)return false;
            Object.assign(this.ball,velocity(this.angle,this.power*8));this.settled=false;this.total++;this.holeShots++;return true;
        }
        step(dt){
            if(this.done)return;
            if(this.holed){
                this.wait-=dt;
                if(this.wait<=0){this.index++;if(this.index>=holes.length){this.done=true;return;}this.setup();}
                return;
            }
            if(this.settled)return;
            const frames=Math.max(1,Math.ceil(dt*hypot(this.ball.vx,this.ball.vy)/2.5));
            for(let i=0;i<frames&&!this.settled;i++)this.substep(dt/frames);
        }
        substep(dt){
            const b=this.ball,oldX=b.x,oldY=b.y;b.x+=b.vx*dt;b.y+=b.vy*dt;
            if(b.x<20+b.r){b.x=20+b.r;b.vx=Math.abs(b.vx)*.8;}
            if(b.x>380-b.r){b.x=380-b.r;b.vx=-Math.abs(b.vx)*.8;}
            if(b.y<20+b.r){b.y=20+b.r;b.vy=Math.abs(b.vy)*.8;}
            if(b.y>480-b.r){b.y=480-b.r;b.vy=-Math.abs(b.vy)*.8;}
            for(const w of this.walls){
                if(b.x+b.r<w.x||b.x-b.r>w.x+w.w||b.y+b.r<w.y||b.y-b.r>w.y+w.h)continue;
                if(oldX+b.r<=w.x){b.x=w.x-b.r;b.vx=-Math.abs(b.vx)*.8;}
                else if(oldX-b.r>=w.x+w.w){b.x=w.x+w.w+b.r;b.vx=Math.abs(b.vx)*.8;}
                else if(oldY+b.r<=w.y){b.y=w.y-b.r;b.vy=-Math.abs(b.vy)*.8;}
                else if(oldY-b.r>=w.y+w.h){b.y=w.y+w.h+b.r;b.vy=Math.abs(b.vy)*.8;}
                else {b.x=oldX;b.y=oldY;b.vx*=-.75;b.vy*=-.75;}
            }
            const speed=hypot(b.vx,b.vy),slow=Math.max(0,speed-190*dt);
            if(speed){b.vx*=slow/speed;b.vy*=slow/speed;}
            if(hypot(b.x-this.cup.x,b.y-this.cup.y)<this.cup.r&&slow<175){
                this.holed=true;this.settled=true;this.wait=.9;b.x=this.cup.x;b.y=this.cup.y;b.vx=b.vy=0;return;
            }
            if(slow<8){this.settled=true;b.vx=b.vy=0;}
        }
    }

    if(typeof module!=='undefined'&&module.exports){module.exports={Basket,Hockey,Runner,Golf,holes};return;}
    const main=document.getElementById('sportsArcade');if(!main)return;
    const $=id=>document.getElementById(id),kind=main.dataset.game,canvas=$('saCanvas'),ctx=canvas.getContext('2d');
    const overlay=$('saOverlay'),start=$('saStart'),pause=$('saPause'),reset=$('saReset');
    const aimed=kind==='basket'||kind==='mini-golf',hockey=kind==='air-hockey',runner=kind==='runner';
    const angle=$('saAngle'),power=$('saPower'),shoot=$('saShoot');
    let game,phase='ready',mode='solo',difficulty='normal',last=0,aimPointer=null;
    const keys=new Set(),contacts=new Map();
    const storageKey='playbed-sports-best:'+kind;
    let best=0;try{const n=Number(localStorage.getItem(storageKey));if(Number.isSafeInteger(n)&&n>=0)best=n;}catch{}
    const names=()=>[mode==='solo'?'Ordinateur':'Joueur 2',main.dataset.player||'Joueur 1'];
    function announce(text){$('saStatus').textContent=text;}
    function banner(title,message,label){window.PlayBedMotion?.result($('saTitle'));$('saTitle').textContent=title;$('saMessage').textContent=message;start.textContent=label;overlay.hidden=false;announce(title+'. '+message);}
    function readyToShoot(){return phase==='playing'&&(kind==='basket'?!game.flying:game.settled&&!game.holed)&&!game.done;}
    function update(){
        let labels,values;
        if(kind==='basket'){
            if(game.score>best)saveBest(game.score);
            labels=['Paniers','Tirs','Record local'];values=[game.score,game.shots+'/10',best];
        }else if(hockey){
            labels=[names()[0],'Objectif',names()[1]];values=[game.scores[0],6,game.scores[1]];
            if(phase==='playing'){
                const message=game.resetNotice?'Palet remis en jeu.':'';
                if(message&&$('saStatus').textContent!==message)announce(message);
                else if(!message&&$('saStatus').textContent==='Palet remis en jeu.')announce('');
            }
        }
        else if(runner){
            if(game.score>best)saveBest(game.score);
            labels=['Distance','Obstacles','Record local'];values=[game.score+' m',game.passed,best+' m'];
        }else{labels=['Trou','Coups','Meilleur total'];values=[Math.min(game.index+1,5)+'/5',game.total,best||'Aucun'];}
        labels.forEach((v,i)=>{const label=$('saLabel'+(i+1)),stat=$('saStat'+(i+1));if(label.textContent!==v)label.textContent=v;if(stat.textContent!==String(values[i]))stat.textContent=values[i];});
        pause.disabled=phase!=='playing'&&phase!=='paused';{const label=phase==='paused'?'Reprendre':'Pause';if(pause.textContent!==label)pause.textContent=label;}
        if(aimed){shoot.disabled=!readyToShoot();angle.disabled=!readyToShoot();power.disabled=!readyToShoot();}
    }
    function saveBest(value){best=value;try{localStorage.setItem(storageKey,String(value));}catch{}}
    function syncAim(){if(aimed){angle.value=game.angle;power.value=game.power;}}
    function prepare(){
        keys.clear();contacts.clear();aimPointer=null;last=0;
        game=kind==='basket'?new Basket():hockey?new Hockey(mode,difficulty):runner?new Runner():new Golf();
        phase='ready';syncAim();
        banner('Prêt à jouer ?',kind==='basket'?'Dix tirs. Ajuste ton geste et vise le panier.':hockey?'Protège ton but et marque six points.':runner?'Saute pour franchir les obstacles.':'Vise le trou et dose chaque coup.','Jouer');
        update();draw();
    }
    function begin(){if(phase==='done')prepare();phase='playing';last=0;overlay.hidden=true;canvas.focus({preventScroll:true});update();draw();}
    function togglePause(){if(phase==='playing'){phase='paused';keys.clear();contacts.clear();aimPointer=null;banner('En pause','La partie est arrêtée.','Reprendre');}else if(phase==='paused')begin();update();}
    function finish(){
        phase='done';
        if(kind==='basket')banner('Série terminée',game.score+' paniers sur dix.','Rejouer');
        else if(hockey)banner(names()[game.winner]+' gagne !',game.scores[1]+' à '+game.scores[0]+' buts.','Revanche');
        else if(runner)banner('Course terminée',game.score+' m, '+game.passed+' obstacles franchis.','Rejouer');
        else{if(!best||game.total<best)saveBest(game.total);banner('Parcours terminé',game.total+' coups sur cinq trous.','Rejouer');}
        if(hockey)window.PlayBedMotion?.duelResult($('saTitle'),game.winner,1,mode,names(),-1);else window.PlayBedMotion?.result($('saTitle'),'complete');
        update();draw();
    }
    function circle(x,y,r,fill,stroke=null){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.stroke();}}
    function rect(x,y,w,h,r,fill){ctx.fillStyle=fill;ctx.beginPath();if(ctx.roundRect)ctx.roundRect(x,y,w,h,r);else ctx.rect(x,y,w,h);ctx.fill();}
    function line(x1,y1,x2,y2,color,width=1){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();}
    function text(t,x,y,size,color='#e7e9e4'){ctx.fillStyle=color;ctx.font='700 '+size+'px system-ui';ctx.textAlign='center';ctx.fillText(t,x,y);}
    function drawBasket(){
        ctx.fillStyle='#192731';ctx.fillRect(0,0,400,500);
        for(let i=0;i<6;i++)line(0,330+i*28,400,330+i*28,'#3b4b55');
        rect(0,450,400,50,0,'#80533d');for(let x=0;x<400;x+=50)line(x,450,x,500,'#a97153');
        rect(328,125,10,75,3,'#c7dce0');rect(338,130,5,120,1,'#7898a2');
        for(let i=0;i<6;i++){line(268+i*12,181,282+i*7,220,'#e1e7df');line(332-i*12,181,318-i*7,220,'#d9e3df');}
        line(268,180,332,180,'#ff8366',5);
        if(!game.flying&&phase==='playing')for(const [x,y] of game.trajectory())circle(x,y,2,'#bdf764a0');
        const b=game.ball;circle(b.x,b.y,b.r,'#ff9b61','#8d4932');line(b.x-8,b.y,b.x+8,b.y,'#8d4932');line(b.x,b.y-8,b.x,b.y+8,'#8d4932');
        if(game.result&&!game.flying)text(game.result,200,70,20,'#bdf764');
    }
    function drawHockey(){
        rect(0,0,400,500,0,'#153e49');rect(7,7,386,486,9,'#184955');
        ctx.strokeStyle='#7bc3c6';ctx.lineWidth=2;ctx.strokeRect(12,12,376,476);line(12,250,388,250,'#7bc3c6',2);
        circle(200,250,59,null,'#7bc3c6');circle(200,250,5,'#7bc3c6');
        rect(138,0,124,12,2,'#0d1920');rect(138,488,124,12,2,'#0d1920');
        for(let i=0;i<2;i++){const p=game.pads[i],col=i===0?'#ff9870':'#bdf764';circle(p.x,p.y+3,p.r+1,'#10252b');circle(p.x,p.y,p.r,col);circle(p.x,p.y,p.r-9,i===0?'#bd674b':'#75ad43');circle(p.x-5,p.y-5,5,'#ffffff70');}
        circle(game.puck.x,game.puck.y+3,game.puck.r+1,'#0d1e26');circle(game.puck.x,game.puck.y,game.puck.r,'#f8ebd1');circle(game.puck.x,game.puck.y,game.puck.r-5,'#b8b1a2');
        if(game.resetNotice&&phase==='playing'){rect(92,184,216,36,8,'#0d1920');text('Palet remis en jeu',200,208,18,'#ffda35');}
    }
    function drawRunner(){
        rect(0,0,600,320,0,'#233c54');
        circle(470,75,29,'#ffd978');
        for(let i=0;i<8;i++){const x=((i*130-game.distance*.18)%780+780)%780-90;ctx.fillStyle=i%2?'#314e62':'#3e5a70';ctx.beginPath();ctx.moveTo(x-70,264);ctx.lineTo(x,115+i%3*20);ctx.lineTo(x+95,264);ctx.closePath();ctx.fill();}
        rect(0,264,600,56,0,'#4e695d');line(0,264,600,264,'#a6c798',3);
        for(let i=0;i<16;i++){const x=((i*48-game.distance)%768+768)%768-48;rect(x,287,24,3,1,'#71867b');}
        for(const o of game.obstacles){rect(o.x,o.y,o.w,o.h,4,'#e78b62');rect(o.x+4,o.y+5,o.w-8,4,2,'#f7b894');}
        const x=game.x,y=game.y,leg=game.y===game.ground?Math.sin(game.distance/15)*8:4;
        rect(x-12,y-34,24,25,5,'#bdf764');rect(x-9,y-42,18,14,4,'#d9f9a2');rect(x+3,y-38,5,4,1,'#20313a');
        line(x-5,y-10,x-8+leg,y,'#bdf764',5);line(x+5,y-10,x+8-leg,y,'#bdf764',5);line(x+8,y-25,x+16,y-18,'#bdf764',5);
    }
    function drawGolf(){
        rect(0,0,400,500,0,'#1c462f');rect(18,18,364,464,12,'#416c47');
        for(let i=0;i<8;i++)rect(22,22+57*i,356,28,2,'#49774c');
        for(const w of game.walls){rect(w.x,w.y,w.w,w.h,5,'#273d34');rect(w.x+2,w.y+2,w.w-4,Math.min(5,w.h-4),2,'#b7bea1');}
        circle(game.cup.x,game.cup.y,game.cup.r+4,'#27422c');circle(game.cup.x,game.cup.y,game.cup.r,'#0e2019');
        line(game.cup.x+4,game.cup.y,game.cup.x+4,game.cup.y-33,'#f3d9a6',2);
        ctx.fillStyle='#ff9975';ctx.beginPath();ctx.moveTo(game.cup.x+4,game.cup.y-33);ctx.lineTo(game.cup.x+28,game.cup.y-24);ctx.lineTo(game.cup.x+4,game.cup.y-15);ctx.fill();
        if(game.settled&&!game.holed&&phase==='playing'){const v=velocity(game.angle,game.power*1.4);ctx.setLineDash([6,5]);line(game.ball.x,game.ball.y,game.ball.x+v.vx,game.ball.y+v.vy,'#f6f7dc',2);ctx.setLineDash([]);}
        if(!game.holed){circle(game.ball.x+2,game.ball.y+3,game.ball.r,'#182a1c');circle(game.ball.x,game.ball.y,game.ball.r,'#f4f3d8');}
        else text('Trou réussi !',200,250,22,'#fff5cf');
    }
    function draw(){
        if(kind==='basket'){drawBasket();window.PlayBedMotion?.canvasImpact(ctx,game,game.score,game.hoop);}
        else if(hockey){drawHockey();window.PlayBedMotion?.canvasImpact(ctx,game,game.scores.join('/'),{x:200,y:250});}
        else if(runner){drawRunner();window.PlayBedMotion?.canvasImpact(ctx,game,game.passed,{x:game.x,y:game.y-22});}
        else {drawGolf();window.PlayBedMotion?.canvasImpact(ctx,game,game.index+(game.holed?1:0),game.cup);}
    }
    function frame(now){
        if(!last)last=now;const dt=Math.min(now-last,50)/1000;last=now;
        if(phase==='playing'){
            if(hockey){
                const on=(...a)=>Number(a.some(k=>keys.has(k)));
                game.step(dt,[{x:on('d')-on('a','q'),y:on('s')-on('w','z')},{x:on('ArrowRight')-on('ArrowLeft'),y:on('ArrowDown')-on('ArrowUp')}]);
            }else game.step(dt);
            if(hockey?game.winner!==null:game.done)finish();else{update();draw();}
        }requestAnimationFrame(frame);
    }
    function select(selector,button){main.querySelectorAll(selector).forEach(b=>{b.classList.toggle('selected',b===button);b.setAttribute('aria-pressed',String(b===button));});}
    start.addEventListener('click',begin);pause.addEventListener('click',togglePause);reset.addEventListener('click',prepare);
    main.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>{if(mode===b.dataset.mode)return;mode=b.dataset.mode;select('[data-mode]',b);$('saDifficulty').hidden=mode==='local';prepare();}));
    main.querySelectorAll('[data-difficulty]').forEach(b=>b.addEventListener('click',()=>{if(difficulty===b.dataset.difficulty)return;difficulty=b.dataset.difficulty;select('[data-difficulty]',b);prepare();}));
    function launch(){if(readyToShoot()){game.launch();canvas.focus({preventScroll:true});update();}}
    if(aimed){angle.addEventListener('input',()=>{game.aim(Number(angle.value),Number(power.value));draw();});power.addEventListener('input',()=>{game.aim(Number(angle.value),Number(power.value));draw();});shoot.addEventListener('click',launch);}
    if(runner)$('saJump').addEventListener('click',()=>{if(phase==='playing'){game.jump();canvas.focus({preventScroll:true});}});
    document.addEventListener('keydown',e=>{
        if(e.altKey||e.ctrlKey||e.metaKey||!main.contains(document.activeElement))return;
        if(e.key==='Escape'&&(phase==='playing'||phase==='paused')){e.preventDefault();togglePause();return;}
        if(phase!=='playing'||['INPUT','BUTTON'].includes(document.activeElement?.tagName))return;
        const k=e.key.length===1?e.key.toLowerCase():e.key;
        if(hockey&&['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','w','a','s','d','z','q'].includes(k)){e.preventDefault();keys.add(k);}
        else if(runner&&(k===' '||k==='ArrowUp')){e.preventDefault();if(!e.repeat)game.jump();}
        else if(aimed&&readyToShoot()){
            if(k===' '||k==='Enter'){e.preventDefault();launch();}
            else if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(k)){
                e.preventDefault();game.aim(game.angle+(k==='ArrowLeft'?-3:k==='ArrowRight'?3:0),game.power+(k==='ArrowUp'?3:k==='ArrowDown'?-3:0));syncAim();draw();
            }
        }
    });
    document.addEventListener('keyup',e=>keys.delete(e.key.length===1?e.key.toLowerCase():e.key));
    function point(e){const b=canvas.getBoundingClientRect();return {x:(e.clientX-b.left)*canvas.width/b.width,y:(e.clientY-b.top)*canvas.height/b.height};}
    function aimAt(p){
        const dx=p.x-aimPointer.x,dy=p.y-aimPointer.y,dist=hypot(dx,dy);
        if(dist<8)return;game.aim(Math.atan2(dy,dx)*180/Math.PI,dist*.4);syncAim();aimPointer.moved=true;
    }
    canvas.addEventListener('pointerdown',e=>{
        if(phase!=='playing')return;
        const p=point(e);
        if(runner){game.jump();e.preventDefault();return;}
        if(hockey){
            let side=mode==='solo'?1:p.y<250?0:1;
            if([...contacts.values()].includes(side))return;
            contacts.set(e.pointerId,side);game.target(side,p.x,p.y);
        }else{
            if(!readyToShoot()||aimPointer||hypot(p.x-game.ball.x,p.y-game.ball.y)>45)return;
            aimPointer={id:e.pointerId,x:p.x,y:p.y,moved:false};
        }
        canvas.setPointerCapture(e.pointerId);e.preventDefault();
    });
    canvas.addEventListener('pointermove',e=>{
        if(phase!=='playing')return;
        const p=point(e);
        if(hockey&&contacts.has(e.pointerId))game.target(contacts.get(e.pointerId),p.x,p.y);
        else if(hockey&&mode==='solo'&&e.pointerType==='mouse')game.target(1,p.x,p.y);
        else if(aimed&&aimPointer?.id===e.pointerId)aimAt(p);
    });
    canvas.addEventListener('pointerup',e=>{contacts.delete(e.pointerId);if(aimPointer?.id===e.pointerId){aimAt(point(e));if(aimPointer.moved)launch();aimPointer=null;}});
    canvas.addEventListener('pointercancel',e=>{contacts.delete(e.pointerId);if(aimPointer?.id===e.pointerId)aimPointer=null;});
    document.addEventListener('visibilitychange',()=>{if(document.hidden&&phase==='playing')togglePause();});
    window.addEventListener('blur',()=>{keys.clear();contacts.clear();if(phase==='playing')togglePause();});
    prepare();requestAnimationFrame(frame);
})();
