const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(require.resolve('../static/js/ludo-resume.js'),'utf8');
function fixture(path, hasLink){
    let removed = 0, reloads = 0, link = hasLink, handler = null;
    const context = {
        location: {pathname:path, reload(){assert.equal(link,false);reloads++;}},
        window: {addEventListener(name, fn){assert.equal(name,'pageshow');handler=fn;}},
        document: {querySelector(selector){assert.equal(selector,'[data-ludo-resume]');return link?{remove(){removed++;link=false;}}:null;}}
    };
    vm.runInNewContext(source,context);
    return {fire(persisted){if(handler)handler({persisted});},get counts(){return [removed,reloads];}};
}
for(const path of ['/','/ludo']){
    const active=fixture(path,true);
    active.fire(false);assert.deepEqual(active.counts,[0,0]);
    active.fire(true);assert.deepEqual(active.counts,[1,1]);
    active.fire(true);assert.deepEqual(active.counts,[1,1]);
    const empty=fixture(path,false);empty.fire(true);assert.deepEqual(empty.counts,[0,0]);
}
for(const path of ['/ludo/12345','/jeux','/profil']){
    const other=fixture(path,true);other.fire(true);assert.deepEqual(other.counts,[0,0]);
}
console.log('Resume BFCache: real handler removes stale link before one reload, only on eligible pages.');
