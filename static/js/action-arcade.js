(() => {
    'use strict';
    const dirs = {up:[0,-1], down:[0,1], left:[-1,0], right:[1,0]};
    const equal = (a,b) => a[0] === b[0] && a[1] === b[1];
    const seeded = seed => () => {
        seed |= 0; seed = seed + 0x6D2B79F5 | 0;
        let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
        t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
        return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
    class Snake {
        constructor(seed) {
            this.rng = seeded(seed); this.cells = 20;
            this.body = [[9,10],[8,10],[7,10]];
            this.dir = dirs.right; this.next = this.dir;
            this.food = this.placeFood(); this.score = 0; this.level = 1; this.done = false;
        }
        placeFood() {
            const free = [];
            for (let y=0;y<this.cells;y++) for (let x=0;x<this.cells;x++)
                if (!this.body.some(p=>equal(p,[x,y]))) free.push([x,y]);
            return free.length ? free[Math.floor(this.rng()*free.length)] : null;
        }
        turn(key) {
            const dir = dirs[key];
            if (dir && !(dir[0] === -this.dir[0] && dir[1] === -this.dir[1])) this.next = dir;
        }
        get delay() {return Math.max(65,155-(this.level-1)*12);}
        step() {
            if (this.done) return;
            this.dir = this.next;
            const head = [this.body[0][0]+this.dir[0], this.body[0][1]+this.dir[1]];
            const eat = equal(head,this.food);
            const obstacles = eat ? this.body : this.body.slice(0,-1);
            if (head.some(v=>v<0 || v>=this.cells) || obstacles.some(p=>equal(p,head))) {
                this.done=true; return;
            }
            this.body.unshift(head);
            if (eat) {
                this.score += 10;
                this.level = 1 + Math.floor(this.score/50);
                this.food=this.placeFood();
                if (!this.food) {this.done=true; this.won=true;}
            } else this.body.pop();
        }
    }

    class Bricks {
        constructor() {
            this.score=0; this.level=1; this.lives=3; this.paddle=200; this.done=false;
            this.newWall();
        }
        get width() {return Math.max(62,100 - (this.level-1)*5);}
        get speed() {return Math.min(540,265+25*(this.level-1));}
        move(x) {this.paddle = Math.max(this.width/2,Math.min(400-this.width/2,x));if (!this.launched) this.ball.x=this.paddle;}
        resetBall() {this.ball={x:this.paddle,y:452,vx:0,vy:0,r:6};this.launched=false;}
        newWall() {
            this.bricks=[];
            let rows=Math.min(8,4+Math.floor((this.level-1)/2));
            for(let y=0;y<rows;y++) for(let x=0;x<8;x++)
                this.bricks.push({x:14+x*47,y:52+y*27,w:43,h:22,row:y,hp:1+(this.level>=3 && y===0?1:0)});
            this.resetBall();
        }
        launch() {
            if (this.launched || this.done) return;
            this.launched=true; this.ball.vx=this.speed*.4;this.ball.vy=-Math.sqrt(this.speed**2-this.ball.vx**2);
        }
        step(dt) {
            if (!this.launched || this.done) return;
            // Small substeps prevent tunnelling through the thin walls at high speed.
            const count=Math.max(1,Math.ceil(dt*this.speed/2.5));
            for(let i=0;i<count && this.launched;i++) this.substep(dt/count);
        }
        substep(dt) {
            const b=this.ball,prev={x:b.x,y:b.y};
            b.x+=b.vx*dt;b.y+=b.vy*dt;
            if(b.x<b.r){b.x=b.r;b.vx=Math.abs(b.vx);}
            if(b.x>400-b.r){b.x=400-b.r;b.vx=-Math.abs(b.vx);}
            if(b.y<b.r){b.y=b.r;b.vy=Math.abs(b.vy);}
            if(b.vy>0 && prev.y+b.r<=463 && b.y+b.r>=463 &&
                Math.abs(b.x-this.paddle)<=this.width/2+b.r) {
                const relative = Math.max(-1,Math.min(1,(b.x-this.paddle)/(this.width/2)));
                const angle=relative*1.1;
                b.vx=Math.sin(angle)*this.speed;b.vy=-Math.cos(angle)*this.speed;
                b.y=463-b.r;
            }
            if(b.y-b.r>500) {
                this.lives--;
                if(this.lives===0){this.done=true;this.launched=false;return;}
                this.resetBall();return;
            }
            for(let j=0;j<this.bricks.length;j++){
                const wall=this.bricks[j];
                if(b.x+b.r<wall.x || b.x-b.r>wall.x+wall.w || b.y+b.r<wall.y || b.y-b.r>wall.y+wall.h) continue;
                if(prev.y+b.r<=wall.y || prev.y-b.r>=wall.y+wall.h){b.vy=-b.vy;b.y=prev.y;}
                else if(prev.x+b.r<=wall.x || prev.x-b.r>=wall.x+wall.w){b.vx=-b.vx;b.x=prev.x;}
                else {b.vy=-b.vy;b.y=prev.y;}
                wall.hp--;
                if(wall.hp<=0){this.bricks.splice(j,1);this.score+=10;}
                if(!this.bricks.length){this.level++;this.score+=50;this.move(this.paddle);this.newWall();}
                break;
            }
        }
    }

    if(typeof module !== 'undefined' && module.exports){module.exports={Snake,Bricks,seeded};return;}
    const main=document.getElementById('arcadeAction');
    if(!main) return;
    const find=id=>document.getElementById(id);
    const kind=main.dataset.game, isSnake=kind==='snake';
    const canvas=find('aaCanvas'), ctx=canvas.getContext('2d');
    const overlay=find('aaOverlay'),start=find('aaStart'),pause=find('aaPause'),reset=find('aaReset');
    const title=find('aaTitle'), message=find('aaMessage'),turn=find('aaTurn');
    const score=find('aaScore'),record=find('aaRecord'),level=find('aaLevel'),lives=find('aaLives'),launch=find('aaLaunch');
    let game,mode='solo',phase='ready',round=0,results=[],seed=Date.now(),last=0,acc=0,touch=null;
    const pressed=new Set();
    function loadBest(){
        try { const n=Number(localStorage.getItem('playbed-action-best:'+kind)); return Number.isSafeInteger(n)&&n>=0?n:0;}catch{return 0;}
    }
    let best=loadBest();
    function announce(text){find('aaStatus').textContent=text;}
    function currentName(){return round===0 ? (main.dataset.player || 'Joueur 1') : 'Joueur 2';}
    let priorBody=null,impactPoint=null;
    function newGame(){priorBody=null;impactPoint=null;touch=null;game=isSnake?new Snake(seed):new Bricks();acc=0;last=0;pressed.clear();}
    const setText=(el,v)=>{v=String(v);if(el.textContent!==v)el.textContent=v;};
    function update(){
        setText(score,game.score);setText(level,game.level);
        setText(find('aaScoreLabel'),mode==='duel'?currentName():'Score');
        setText(record,mode==='duel'?(results[0]??0):best);
        setText(find('aaRecordLabel'),mode==='duel'?'Premier score':'Record local');
        if(lives) setText(lives,game.lives);
        pause.disabled=phase!=='playing'&&phase!=='paused';
        {const label=phase==='paused'?'Reprendre':'Pause';if(pause.textContent!==label)pause.textContent=label;}
        if(launch) launch.disabled=phase!=='playing'||game.launched;
    }
    function banner(heading,description,label){
        window.PlayBedMotion?.result(title);
        title.textContent=heading;message.textContent=description;start.textContent=label;
        turn.textContent=mode==='duel'?currentName():'Partie solo';
        overlay.hidden=false;announce(heading+'. '+description);
    }
    function prepare(){
        newGame();phase='ready';round=0;results=[];
        banner('Prêt à jouer ?', mode==='duel'?'Deux manches, un seul écran. Le meilleur score gagne.':isSnake?'Évite les murs et la queue du serpent.':'Trois vies pour franchir les niveaux.', 'Jouer');
        update();draw();
    }
    function begin(){
        if(phase==='done'){
            seed=Date.now();prepare();
        }
        if(phase==='between'){round=1;newGame();}
        phase='playing';last=0;acc=0;overlay.hidden=true;canvas.focus({preventScroll:true});
        update();draw();
    }
    function finish(){
        pressed.clear();touch=null;
        if(mode==='solo'){
            if(game.score>best){best=game.score;try{localStorage.setItem('playbed-action-best:'+kind,String(best));}catch{}}
            phase='done';banner(game.won?'Terrain complété !':'Partie terminée',game.score+' points. Record : '+best+'.','Rejouer');window.PlayBedMotion?.result(title,game.won?'win':'complete');
        }else{
            results[round]=game.score;
            if(round===0){phase='between';banner('Au deuxième joueur',results[0]+' points à battre.','Jouer la manche');}
            else {
                phase='done';
                const win=results[0]===results[1]?'Égalité':results[0]>results[1]?(main.dataset.player||'Joueur 1')+' gagne':'Joueur 2 gagne';
                banner(win,results[0]+' à '+results[1]+' points.','Revanche');window.PlayBedMotion?.duelResult(title,results[0]===results[1]?-1:results[0]>results[1]?0:1,0,'duel',[main.dataset.player||'Joueur 1','Joueur 2'],-1);
            }
        }
        update();draw();if(main.contains(document.activeElement))start.focus({preventScroll:true});
    }
    function togglePause(){
        if(phase==='playing'){phase='paused';pressed.clear();touch=null;banner('En pause','La partie est arrêtée.','Reprendre');if(!document.hidden&&main.contains(document.activeElement))start.focus({preventScroll:true});}
        else if(phase==='paused')begin();
        update();
    }
    function rect(x,y,w,h,r,fill){ctx.fillStyle=fill;ctx.beginPath();if(ctx.roundRect) ctx.roundRect(x,y,w,h,r);else ctx.rect(x,y,w,h);ctx.fill();}
    function draw(){
        ctx.fillStyle='#13202a';ctx.fillRect(0,0,canvas.width,canvas.height);
        if(isSnake){
            for(let y=0;y<20;y++)for(let x=0;x<20;x++){ctx.fillStyle=(x+y)%2?'#1b2b35':'#192831';ctx.fillRect(x*20,y*20,20,20);}
            if(game.food){let x=game.food[0]*20+10,y=game.food[1]*20+10;ctx.fillStyle='#ff8055';ctx.beginPath();ctx.arc(x,y,7,0,Math.PI*2);ctx.fill();ctx.fillStyle='#fbbe82';ctx.beginPath();ctx.arc(x-2,y-2,2,0,Math.PI*2);ctx.fill();}
            const f=window.PlayBedMotion?.enabled()&&priorBody&&!game.done?Math.min(1,acc/Math.min(game.delay,100)):1;
            const visual=game.body.map((p,i)=>{const old=priorBody?.[Math.min(i,priorBody.length-1)]||p;return [old[0]+(p[0]-old[0])*f,old[1]+(p[1]-old[1])*f];});
            visual.slice().reverse().forEach((p,i)=>{const head=i===visual.length-1;rect(p[0]*20+1,p[1]*20+1,18,18,head?5:3,head?'#c3fc72':'#72cc75');});
            const h=visual[0],x=h[0]*20+10,y=h[1]*20+10;
            ctx.fillStyle='#10231d';const d=game.dir;
            for(const sign of [-1,1]){ctx.beginPath();ctx.arc(x+d[0]*4-d[1]*sign*4,y+d[1]*4+d[0]*sign*4,2,0,Math.PI*2);ctx.fill();}
        }else{
            const colors=['#ff8b67','#ffdc72','#c4ec77','#6ecedf','#96a9fa','#d6adfa'];
            game.bricks.forEach(o=>{rect(o.x,o.y,o.w,o.h,4,o.hp===2?'#eaf0ef':colors[o.row%colors.length]);rect(o.x+3,o.y+3,o.w-6,3,2,'#ffffff55');});
            rect(game.paddle-game.width/2,463,game.width,12,6,'#a9f674');
            ctx.fillStyle='#fff5cf';ctx.beginPath();ctx.arc(game.ball.x,game.ball.y,game.ball.r,0,2*Math.PI);ctx.fill();
            if(!game.launched && phase==='playing'){ctx.fillStyle='#bdcad1';ctx.font='13px system-ui';ctx.textAlign='center';ctx.fillText('Prêt à lancer',200,430);}
        }
        window.PlayBedMotion?.canvasImpact(ctx,game,game.score,impactPoint);
    }
    function frame(now){
        if(!last)last=now;
        const ms=Math.min(now-last,50);last=now;
        if(phase==='playing'){
            if(isSnake){acc+=ms;while(acc>=game.delay && !game.done){acc-=game.delay;priorBody=game.body.map(p=>p.slice());const n=game.score;game.step();if(game.score!==n)impactPoint={x:game.body[0][0]*20+10,y:game.body[0][1]*20+10};}}
            else{
                const direction=Number(pressed.has('right'))-Number(pressed.has('left'));
                if(direction)game.move(game.paddle+direction*360*ms/1000);
                const n=game.score;game.step(ms/1000);if(game.score!==n)impactPoint={x:game.ball.x,y:game.ball.y};
            }
            if(game.done)finish();
            update();draw();
        }
        requestAnimationFrame(frame);
    }
    start.addEventListener('click',begin);
    pause.addEventListener('click',togglePause);
    reset.addEventListener('click',()=>{seed=Date.now();prepare();});
    main.querySelectorAll('[data-mode]').forEach(button=>button.addEventListener('click',()=>{
        if(mode===button.dataset.mode)return;
        mode=button.dataset.mode;main.querySelectorAll('[data-mode]').forEach(b=>{b.classList.toggle('aa-active',b===button);b.setAttribute('aria-pressed',String(b===button));});
        seed=Date.now();prepare();
    }));
    main.querySelectorAll('[data-dir]').forEach(button=>button.addEventListener('click',()=>{if(phase==='playing') game.turn(button.dataset.dir);}));
    if(launch)launch.addEventListener('click',()=>{if(phase==='playing'){game.launch();canvas.focus({preventScroll:true});update();}});
    const keydir={ArrowUp:'up',ArrowDown:'down',ArrowLeft:'left',ArrowRight:'right',w:'up',a:'left',s:'down',d:'right'};
    document.addEventListener('keydown',e=>{
        if(e.altKey||e.ctrlKey||e.metaKey||!main.contains(document.activeElement))return;
        if(e.key==='Escape' && (phase==='playing'||phase==='paused')){e.preventDefault();togglePause();return;}
        if(phase!=='playing')return;
        const d=keydir[e.key];
        if(d && (isSnake||d==='left'||d==='right')){e.preventDefault();if(isSnake)game.turn(d);else pressed.add(d);}
        if(!isSnake&&e.code==='Space'&&document.activeElement===canvas){e.preventDefault();game.launch();}
    });
    document.addEventListener('keyup',e=>pressed.delete(keydir[e.key]));
    function paddle(e){const rect=canvas.getBoundingClientRect();game.move((e.clientX-rect.left)*400/rect.width);}
    canvas.addEventListener('pointerdown',e=>{
        if(phase!=='playing')return;
        touch={id:e.pointerId,x:e.clientX,y:e.clientY};
        try{canvas.setPointerCapture(e.pointerId);}catch{touch=null;}
        if(!isSnake){paddle(e);if(!game.launched)game.launch();}
    });
    canvas.addEventListener('pointermove',e=>{
        if(phase!=='playing')return;
        if(!isSnake && (touch?.id===e.pointerId||e.pointerType==='mouse')){paddle(e);return;}
        if(touch?.id!==e.pointerId)return;
        const dx=e.clientX-touch.x,dy=e.clientY-touch.y;
        if(Math.max(Math.abs(dx),Math.abs(dy))<12)return;
        game.turn(Math.abs(dx)>Math.abs(dy)?(dx>0?'right':'left'):(dy>0?'down':'up'));
        touch.x=e.clientX;touch.y=e.clientY;
    });
    const clearTouch=e=>{if(touch?.id===e.pointerId)touch=null;};
    canvas.addEventListener('pointerup',clearTouch);canvas.addEventListener('pointercancel',clearTouch);canvas.addEventListener('lostpointercapture',clearTouch);
    document.addEventListener('visibilitychange',()=>{if(document.hidden&&phase==='playing')togglePause();});
    window.addEventListener('blur',()=>{pressed.clear();if(phase==='playing')togglePause();});
    prepare();requestAnimationFrame(frame);
})();
