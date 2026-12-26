(() => {
    'use strict';
    const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
    class Pong {
        constructor(mode='solo',difficulty='normal',random=Math.random) {
            this.mode=mode;this.difficulty=difficulty;this.random=random;
            this.paddles=[200,200];this.scores=[0,0];this.width=84;this.rally=0;
            this.winner=null;this.serve(1);
        }
        serve(side) {
            const vx=(this.random()>.5?1:-1)*(75+this.random()*65);
            this.ball={x:200,y:250,vx,vy:side===1?260:-260,r:7};
            this.delay=.65;this.rally=0;
        }
        move(player,x){this.paddles[player]=clamp(x,this.width/2,400-this.width/2);}
        step(dt,inputs=[0,0]) {
            if(this.winner!==null)return;
            const botSpeed={easy:145,normal:235,hard:340}[this.difficulty];
            for(let i=0;i<2;i++){
                if(i===0&&this.mode==='solo'){
                    const target=this.ball.vy<0?this.ball.x:200;
                    const error=target-this.paddles[0];
                    if(Math.abs(error)>({easy:24,normal:12,hard:5}[this.difficulty]))
                        this.move(0,this.paddles[0]+clamp(error,-botSpeed*dt,botSpeed*dt));
                }else if(inputs[i])this.move(i,this.paddles[i]+inputs[i]*410*dt);
            }
            if(this.delay>0){this.delay-=dt;return;}
            const frames=Math.max(1,Math.ceil(dt*Math.hypot(this.ball.vx,this.ball.vy)/3));
            for(let i=0;i<frames&&this.delay<=0&&this.winner===null;i++)this.substep(dt/frames);
        }
        substep(dt){
            const b=this.ball,prevY=b.y;b.x+=b.vx*dt;b.y+=b.vy*dt;
            if(b.x<b.r){b.x=b.r;b.vx=Math.abs(b.vx);}
            if(b.x>400-b.r){b.x=400-b.r;b.vx=-Math.abs(b.vx);}
            for(let side=0;side<2;side++){
                const y=side===0?37:463;
                const crosses=side===0?(b.vy<0&&prevY-b.r>=y&&b.y-b.r<=y):
                    (b.vy>0&&prevY+b.r<=y&&b.y+b.r>=y);
                if(crosses&&Math.abs(b.x-this.paddles[side])<=this.width/2+b.r){
                    const a=clamp((b.x-this.paddles[side])/(this.width/2),-1,1)*1.13;
                    const speed=Math.min(620,Math.hypot(b.vx,b.vy)+24);
                    b.vx=Math.sin(a)*speed;b.vy=Math.cos(a)*speed*(side===0?1:-1);
                    b.y=y+(side===0?b.r:-b.r);this.rally++;
                }
            }
            if(b.y+b.r<0 || b.y-b.r>500){
                const scorer=b.y<0?1:0;this.scores[scorer]++;
                if(this.scores[scorer]>=7)this.winner=scorer;
                else this.serve(1-scorer);
            }
        }
    }

    const shapes=[
        [[0,0],[1,0],[2,0],[3,0]], // long
        [[0,0],[1,0],[0,1],[1,1]],
        [[0,0],[1,0],[2,0],[1,1]],
        [[0,0],[1,0],[1,1],[2,1]],
        [[1,0],[2,0],[0,1],[1,1]],
        [[0,0],[0,1],[1,1],[2,1]],
        [[2,0],[0,1],[1,1],[2,1]],
    ];
    const colors=['#73d3ea','#ffd56e','#c3a5fd','#f28c70','#a5e47d','#629cf0','#efa7c9'];
    const normalize=arr=>{
        const x=Math.min(...arr.map(p=>p[0])),y=Math.min(...arr.map(p=>p[1]));
        return arr.map(p=>[p[0]-x,p[1]-y]);
    };
    class Blocks {
        constructor(random=Math.random){
            this.random=random;this.board=Array.from({length:20},()=>Array(10).fill(0));
            this.bag=[];this.score=0;this.lines=0;this.level=1;this.done=false;
            this.next=this.take();this.spawn();
        }
        take(){
            if(!this.bag.length){
                this.bag=Array.from({length:shapes.length},(_,i)=>i);
                for(let i=this.bag.length-1;i>0;i--){
                    const j=Math.floor(this.random()*(i+1));[this.bag[i],this.bag[j]]=[this.bag[j],this.bag[i]];
                }
            }return this.bag.pop();
        }
        spawn(){
            const type=this.next;this.next=this.take();
            const cells=shapes[type].map(p=>p.slice()),w=Math.max(...cells.map(p=>p[0]))+1;
            this.piece={type,cells,x:Math.floor((10-w)/2),y:0};
            if(!this.fits(this.piece.x,this.piece.y,cells))this.done=true;
        }
        fits(x,y,cells=this.piece.cells){
            return cells.every(([dx,dy])=>x+dx>=0&&x+dx<10&&y+dy>=0&&y+dy<20&&!this.board[y+dy][x+dx]);
        }
        move(dx){
            if(this.done)return false;
            if(!this.fits(this.piece.x+dx,this.piece.y))return false;
            this.piece.x+=dx;return true;
        }
        rotate(){
            if(this.done)return false;
            if(this.piece.type===1)return true;
            const cells=normalize(this.piece.cells.map(([x,y])=>[-y,x]));
            for(const [x,y] of [[0,0],[-1,0],[1,0],[-2,0],[2,0],[0,-1],[-1,-1],[1,-1],[0,-2]]){
                if(this.fits(this.piece.x+x,this.piece.y+y,cells)){
                    this.piece.x+=x;this.piece.y+=y;this.piece.cells=cells;return true;
                }
            }return false;
        }
        ghostY(){
            let y=this.piece.y;
            while(this.fits(this.piece.x,y+1))y++;
            return y;
        }
        down(soft=false){
            if(this.done)return false;
            if(this.fits(this.piece.x,this.piece.y+1)){
                this.piece.y++;if(soft)this.score++;return true;
            }this.lock();return false;
        }
        drop(){
            if(this.done)return;
            const y=this.ghostY();this.score+=2*(y-this.piece.y);this.piece.y=y;this.lock();
        }
        lock(){
            const p=this.piece;
            for(const [x,y] of p.cells)this.board[p.y+y][p.x+x]=p.type+1;
            const remain=this.board.filter(row=>row.some(v=>!v)),clears=20-remain.length;
            if(clears){
                this.board=[...Array.from({length:clears},()=>Array(10).fill(0)),...remain];
                this.score+=( [0,100,300,500,800][clears]||1200 )*this.level;
                this.lines+=clears;this.level=1+Math.floor(this.lines/10);
            }
            this.spawn();
        }
        get delay(){return Math.max(75,850*Math.pow(.84,this.level-1));}
    }

    if(typeof module!=='undefined'&&module.exports){module.exports={Pong,Blocks,shapes};return;}
    const main=document.getElementById('moreArcade');if(!main)return;
    const find=id=>document.getElementById(id);
    const isPong=main.dataset.game==='pong',canvas=find('maCanvas'),ctx=canvas.getContext('2d');
    const overlay=find('maOverlay'),start=find('maStart'),pause=find('maPause'),reset=find('maReset');
    let game,mode='solo',difficulty='normal',phase='ready',last=0,acc=0,blockVisual=null;
    let best=0;try{const n=Number(localStorage.getItem('playbed-blocs-best'));if(Number.isSafeInteger(n)&&n>=0)best=n;}catch{}
    const keys=new Set(),touches=new Map();
    const names=()=>[mode==='solo'?'Ordinateur':'Joueur 2',main.dataset.player||'Joueur 1'];
    function announce(text){find('maStatus').textContent=text;}
    function banner(title,message,label){
        window.PlayBedMotion?.result(find('maTitle'));
        find('maTitle').textContent=title;find('maMessage').textContent=message;
        start.textContent=label;overlay.hidden=false;announce(title+'. '+message);
    }
    const setText=(el,v)=>{v=String(v);if(el.textContent!==v)el.textContent=v;};
    function update(){
        if(isPong){
            setText(find('maTopName'),names()[0]);setText(find('maBottomName'),names()[1]);
            setText(find('maTopScore'),game.scores[0]);setText(find('maBottomScore'),game.scores[1]);setText(find('maRally'),game.rally);
        }else{
            setText(find('maScore'),game.score);setText(find('maLines'),game.lines);
            setText(find('maLevel'),game.level);
            if(game.score>best){best=game.score;try{localStorage.setItem('playbed-blocs-best',String(best));}catch{}}
            setText(find('maBest'),best);
        }
        pause.disabled=phase!=='playing'&&phase!=='paused';
        {const label=phase==='paused'?'Reprendre':'Pause';if(pause.textContent!==label)pause.textContent=label;}
    }
    function prepare(){
        keys.clear();touches.clear();acc=0;last=0;blockVisual=null;
        game=isPong?new Pong(mode,difficulty):new Blocks();
        phase='ready';
        banner('Prêt à jouer ?',isPong?(mode==='solo'?'Déplace la raquette du bas.':'Chacun contrôle sa moitié du terrain.'):'Tourne et déplace les pièces pour remplir les lignes.','Jouer');
        update();draw();
    }
    function begin(){
        if(phase==='done')prepare();
        phase='playing';last=0;overlay.hidden=true;
        canvas.focus({preventScroll:true});update();draw();
    }
    function togglePause(){
        if(phase==='playing'){phase='paused';keys.clear();touches.clear();banner('En pause','La partie est arrêtée.','Reprendre');if(!document.hidden&&main.contains(document.activeElement))start.focus({preventScroll:true});}
        else if(phase==='paused')begin();
        update();
    }
    function finish(){
        phase='done';keys.clear();touches.clear();
        if(isPong)banner(names()[game.winner]+' gagne !',game.scores[1]+' à '+game.scores[0]+' points.','Revanche');
        else{
            if(game.score>best){best=game.score;try{localStorage.setItem('playbed-blocs-best',String(best));}catch{}}
            banner('Partie terminée',game.score+' points, '+game.lines+' lignes.','Rejouer');
        }
        if(isPong)window.PlayBedMotion?.duelResult(find('maTitle'),game.winner,1,mode,names(),-1);else window.PlayBedMotion?.result(find('maTitle'),'complete');
        update();draw();if(main.contains(document.activeElement))start.focus({preventScroll:true});
    }
    function rect(c,x,y,w,h,r,fill){c.fillStyle=fill;c.beginPath();if(c.roundRect)c.roundRect(x,y,w,h,r);else c.rect(x,y,w,h);c.fill();}
    function drawPong(){
        ctx.fillStyle='#13202a';ctx.fillRect(0,0,400,500);
        ctx.strokeStyle='#40505b';ctx.lineWidth=2;ctx.strokeRect(12,12,376,476);
        ctx.setLineDash([6,10]);ctx.beginPath();ctx.moveTo(12,250);ctx.lineTo(388,250);ctx.stroke();ctx.setLineDash([]);
        ctx.strokeStyle='#354553';ctx.beginPath();ctx.arc(200,250,42,0,Math.PI*2);ctx.stroke();
        rect(ctx,game.paddles[0]-game.width/2,25,game.width,12,6,'#ff9870');
        rect(ctx,game.paddles[1]-game.width/2,463,game.width,12,6,'#bdf764');
        ctx.fillStyle='#fff5cf';ctx.beginPath();ctx.arc(game.ball.x,game.ball.y,game.ball.r,0,Math.PI*2);ctx.fill();
        if(game.delay>0&&phase==='playing'){ctx.fillStyle='#cbd7d8';ctx.font='13px system-ui';ctx.textAlign='center';ctx.fillText('Service',200,224);}
    }
    function tile(c,x,y,size,color,ghost=false){
        if(ghost){c.strokeStyle=color;c.lineWidth=2;c.strokeRect(x+3,y+3,size-6,size-6);return;}
        rect(c,x+1,y+1,size-2,size-2,3,color);rect(c,x+4,y+4,size-8,3,1,'#ffffff50');
    }
    function drawBlocks(){
        ctx.fillStyle='#131f29';ctx.fillRect(0,0,240,480);
        for(let y=0;y<20;y++)for(let x=0;x<10;x++){
            ctx.fillStyle=(x+y)%2?'#1a2834':'#192630';ctx.fillRect(x*24,y*24,24,24);
            if(game.board[y][x])tile(ctx,x*24,y*24,24,colors[game.board[y][x]-1]);
        }
        if(!game.done){
            const p=game.piece,ghost=game.ghostY();
            for(const [x,y] of p.cells)tile(ctx,(p.x+x)*24,(ghost+y)*24,24,colors[p.type],true);
            // Interpolate the displayed grid piece only; collisions, gravity
            // and the ghost outline continue to use exact integer grid cells.
            let vx=p.x,vy=p.y;
            const now=performance.now(),smooth=phase==='playing'&&window.PlayBedMotion?.enabled();
            if(smooth&&blockVisual?.piece===p){
              const t=Math.min(1,(now-blockVisual.at)/blockVisual.duration);
              vx=blockVisual.x+(blockVisual.tx-blockVisual.x)*t;vy=blockVisual.y+(blockVisual.ty-blockVisual.y)*t;
              if(p.x!==blockVisual.tx||p.y!==blockVisual.ty)blockVisual={piece:p,x:vx,y:vy,tx:p.x,ty:p.y,at:now,duration:Math.min(90,game.delay*.7)};
            }else blockVisual={piece:p,x:p.x,y:p.y,tx:p.x,ty:p.y,at:now,duration:1};
            for(const [x,y] of p.cells)tile(ctx,(vx+x)*24,(vy+y)*24,24,colors[p.type]);
        }
        const nc=find('maNext').getContext('2d');nc.fillStyle='#141f29';nc.fillRect(0,0,100,100);
        const cells=shapes[game.next],w=Math.max(...cells.map(p=>p[0]))+1,h=Math.max(...cells.map(p=>p[1]))+1;
        for(const [x,y] of cells)tile(nc,50-w*10+x*20,50-h*10+y*20,20,colors[game.next]);
    }
    function draw(){if(isPong){drawPong();window.PlayBedMotion?.canvasImpact(ctx,game,game.scores.join('/'),{x:200,y:250});}else{drawBlocks();window.PlayBedMotion?.canvasImpact(ctx,game,game.lines,{x:120,y:240});}}
    function action(a){
        if(phase!=='playing'||isPong)return;
        switch(a){case 'left':game.move(-1);break;case 'right':game.move(1);break;case 'rotate':game.rotate();break;case 'down':game.down(true);acc=0;break;case 'drop':game.drop();acc=0;break;}
        if(game.done)finish();else{update();draw();}
    }
    function frame(now){
        if(!last)last=now;
        const ms=Math.min(now-last,50);last=now;
        if(phase==='playing'){
            if(isPong){
                game.step(ms/1000,[Number(keys.has('d'))-Number(keys.has('a')),Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft'))]);
                if(game.winner!==null)finish();
            }else{
                acc+=ms;
                while(acc>=game.delay&&!game.done){acc-=game.delay;game.down();}
                if(game.done)finish();
            }
            if(phase==='playing'){update();draw();}
        }requestAnimationFrame(frame);
    }
    function select(selector,button){
        main.querySelectorAll(selector).forEach(b=>{b.classList.toggle('selected',b===button);b.setAttribute('aria-pressed',String(b===button));});
    }
    start.addEventListener('click',begin);pause.addEventListener('click',togglePause);reset.addEventListener('click',prepare);
    main.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>{if(mode===b.dataset.mode)return;mode=b.dataset.mode;select('[data-mode]',b);find('maDifficulty').hidden=mode==='local';prepare();}));
    main.querySelectorAll('[data-difficulty]').forEach(b=>b.addEventListener('click',()=>{if(difficulty===b.dataset.difficulty)return;difficulty=b.dataset.difficulty;select('[data-difficulty]',b);prepare();}));
    main.querySelectorAll('[data-action]').forEach(b=>b.addEventListener('click',()=>action(b.dataset.action)));
    const blockKeys={ArrowLeft:'left',ArrowRight:'right',ArrowDown:'down',ArrowUp:'rotate',x:'rotate',' ':'drop'};
    document.addEventListener('keydown',e=>{
        if(e.altKey||e.ctrlKey||e.metaKey||!main.contains(document.activeElement))return;
        if(e.key==='Escape'&&(phase==='playing'||phase==='paused')){e.preventDefault();togglePause();return;}
        if(phase!=='playing')return;
        const k=e.key.length===1?e.key.toLowerCase():e.key;
        if(isPong&&['ArrowLeft','ArrowRight','a','d'].includes(k)){e.preventDefault();keys.add(k);}
        else if(!isPong&&blockKeys[k]&&(k!==' '||document.activeElement===canvas)){
            e.preventDefault();if(!e.repeat||['left','right','down'].includes(blockKeys[k]))action(blockKeys[k]);
        }
    });
    document.addEventListener('keyup',e=>keys.delete(e.key.length===1?e.key.toLowerCase():e.key));
    function point(e){
        const b=canvas.getBoundingClientRect();
        return {x:(e.clientX-b.left)*canvas.width/b.width,y:(e.clientY-b.top)*canvas.height/b.height};
    }
    canvas.addEventListener('pointerdown',e=>{
        if(phase!=='playing')return;
        const p=point(e);let side=p.y<250?0:1;
        if(mode==='solo')side=1;
        if(isPong){
            if([...touches.values()].some(t=>t.side===side))return;
            game.move(side,p.x);touches.set(e.pointerId,{side});
        }else touches.set(e.pointerId,{x:p.x,y:p.y,moved:false});
        try{canvas.setPointerCapture(e.pointerId);}catch{touches.delete(e.pointerId);}
        e.preventDefault();
    });
    canvas.addEventListener('pointermove',e=>{
        if(phase!=='playing')return;
        const t=touches.get(e.pointerId),p=point(e);
        if(isPong){if(t)game.move(t.side,p.x);else if(e.pointerType==='mouse'&&mode==='solo')game.move(1,p.x);return;}
        if(!t)return;
        const dx=p.x-t.x,dy=p.y-t.y;
        if(Math.max(Math.abs(dx),Math.abs(dy))<24)return;
        if(Math.abs(dx)>Math.abs(dy)){action(dx>0?'right':'left');t.x=p.x;t.y=p.y;t.moved=true;}
        else if(dy>0){action('down');t.x=p.x;t.y=p.y;t.moved=true;}
    });
    canvas.addEventListener('pointerup',e=>{const t=touches.get(e.pointerId);if(!isPong&&t&&!t.moved)action('rotate');touches.delete(e.pointerId);});
    const clearTouch=e=>touches.delete(e.pointerId);
    canvas.addEventListener('pointercancel',clearTouch);
    canvas.addEventListener('lostpointercapture',clearTouch);
    document.addEventListener('visibilitychange',()=>{if(document.hidden&&phase==='playing')togglePause();});
    window.addEventListener('blur',()=>{keys.clear();touches.clear();if(phase==='playing')togglePause();});
    prepare();requestAnimationFrame(frame);
})();
