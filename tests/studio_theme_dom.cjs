"use strict";
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const source = fs.readFileSync(require.resolve('../static/js/studio-theme.js'), 'utf8');
const key = 'playbed-theme';
function fixture(saved, opts = {}) {
    const calls = [], handlers = new Map();
    const root = {dataset: {theme: 'previous', other: 'unchanged'}, style: {colorScheme: 'normal'}};
    const storage = {
        getItem(name) {
            calls.push(name);
            if (opts.readDenied) throw new Error('Storage denied');
            return saved;
        },
        setItem() { assert.fail('Unexpected write'); },
        removeItem() { assert.fail('Unexpected remove'); },
        clear() { assert.fail('Unexpected clear'); }
    };
    const window = {addEventListener(name, fn) {handlers.set(name, fn);}};
    Object.defineProperty(window, 'localStorage', {get() {
        if (opts.propertyDenied) throw new Error('Storage denied');
        return storage;
    }});
    vm.runInNewContext(source, {window, document: {documentElement: root},
        fetch() { assert.fail('Unexpected network request'); }, matchMedia() { assert.fail('Theme is not OS-dependent'); }});
    function check(expected) {
        assert.equal(root.dataset.theme, expected);
        assert.equal(root.dataset.other, 'unchanged');
        assert.deepEqual(root.style, {colorScheme: 'normal'});
        assert(calls.every(name => name === key));
    }
    function change(next, name=key, area=storage) {
        saved=next;
        handlers.get('storage')({key:name, storageArea:area});
    }
    return {check, calls, handlers, change, set(next){saved=next;}};
}
for (const value of ['light', 'dark', null, '', 'auto', 'LIGHT', ' dark ', '<script>']) {
    const f=fixture(value); f.check(value === 'light' ? 'light' : 'dark');
    assert.deepEqual(f.calls, [key]);
}
for (const opts of [{propertyDenied:true}, {readDenied:true}]) {
    const f=fixture('light',opts); f.check('dark');
    f.change('dark'); f.check('dark');
    f.handlers.get('pageshow')({persisted:true}); f.check('dark');
}
const f=fixture('dark');
f.change('light', 'unrelated'); f.check('dark'); assert.equal(f.calls.length,1);
f.change('light', key, {}); f.check('dark'); assert.equal(f.calls.length,1);
f.change('light'); f.check('light'); assert.equal(f.calls.length,2);
f.change(null, null); f.check('dark'); assert.equal(f.calls.length,3);
f.set('light'); f.handlers.get('pageshow')({persisted:false}); f.check('dark');
f.handlers.get('pageshow')({persisted:true}); f.check('light'); assert.equal(f.calls.length,4);
console.log('Studio theme: read-only preference, exact allowed values, denied storage, same-origin storage and cached return.');
