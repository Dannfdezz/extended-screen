const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const dir = process.argv[2] || path.join(__dirname, "StreamStretch");
const manifest = JSON.parse(fs.readFileSync(path.join(dir, "yapfast-plugin.json")));
const wasm = fs.readFileSync(path.join(dir,manifest.wasm));
assert.deepEqual(manifest.permissions,{capabilities:["files.save"],network:[]});
assert.equal(manifest.tweaks["call.stream.stretch"],true);
assert.equal(manifest.settings[0].default,'auto');
assert(WebAssembly.validate(wasm));
let current, heap, calls = [];
const env = {
  input_length: () => BigInt(current.length),
  input_load_u8(offset){assert(offset>=0 && offset<current.length);return current[Number(offset)]},
  alloc(len){heap=Buffer.alloc(Number(len));return 128n},
  store_u8(offset,value){heap[Number(offset-128n)] = value},
  free(handle){assert.equal(handle,512n)}
};
const api = new WebAssembly.Instance(new WebAssembly.Module(wasm), {
 "extism:host/env": env,
 "extism:host/user": { yf_call(handle) {
     assert.equal(handle,128n);
     calls.push(JSON.parse(heap.toString('utf8')));
     return 512n;
 }}
}).exports;
function input(event){
 current=Buffer.from(JSON.stringify(event));
 calls=[];
 assert.equal(api.yf_input(),0);
 return calls;
}
for (const name of ["yf_activate","yf_event","yf_hook","yf_command","yf_deactivate"])assert.equal(api[name](),0);
assert.deepEqual(calls,[]);
let [dialog]=input({kind:'menu',action:manifest.header_buttons[0].action,target:'discord:channel'});
assert.equal(dialog.method,'ui.open_dialog');
let ids = dialog.payload.tree.rows.flatMap(row=>row.cells.filter(c=>c.kind==='button').map(c=>c.id));
assert.equal(ids.length,6);
for (let {value} of manifest.settings[0].options) {
 const id="ss_"+value;
 assert(ids.includes(id));
 assert.deepEqual(input({kind:"widget",slot:"dialog",id,value:"",subject:"discord:channel"}),[
  {method:"settings.set",payload:{key:"format",value}},
  {method:"ui.clear_slot",payload:{slot:"dialog"}}
 ]);
}
assert.deepEqual(input({kind:'dismissed',slot:'dialog'}),[]);
assert.deepEqual(input({kind:'widget',id:'unknown'}),[]);
assert.deepEqual(input({kind:'widget',id:'ss_auto',value:'x'.repeat(4096)}),[]);
assert.deepEqual(input({kind:'widget',slot:'dialog',id:'ss_export',value:'',subject:'123'}),[
 {method:'files.save',payload:{name:'StreamStretch.html',text:fs.readFileSync(path.join(__dirname,'Visor.html'),'utf8')}}
]);
console.log("Passed: Wasm ABI, menu, 5 settings, dismissal, unknown/large input, local viewer export");
