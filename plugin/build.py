"""Generate StreamStretch and its Yapfast manifest, with only Python 3."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv)>1 else HERE / 'StreamStretch'
OUT.mkdir(exist_ok=True, parents=True)
OPTIONS = [
    ('auto', 'Automático'),
    ('original', 'Original'),
    ('four', '4:3 · 1280 × 960'),
    ('five', '5:4 · 1280 × 1024'),
    ('narrow', '1100 × 1080'),
]
manifest = {
    'api':1, 'id':'com.cuello.streamstretch', 'version':'1.0.0', 'name':'StreamStretch',
    'description':'Estira directos recibidos en Yapfast compatible. En Yapfast oficial, el botón de la cabecera permite guardar el visor local.',
    'wasm':'StreamStretch.wasm',
    'activation':{'on':['menu']},
    'permissions':{'capabilities':['files.save'], 'network':[]},
    'header_buttons':[{'label':'StreamStretch','action':'ss_open_panel'}],
    'settings':[{
        'key':'format','type':'select','label':'Formato de la retransmisión',
        'description':'En Yapfast compatible prueba Automático. Si las franjas van dentro del vídeo, elige el formato del juego. Original restaura el ajuste normal.',
        'default':'auto','options':[{'value':v,'label':l} for v,l in OPTIONS]}],
    'tweaks':{'call.stream.stretch': True}
}
(OUT / 'yapfast-plugin.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def button(key,text):
    return {'kind':'button','id':'ss_'+key,'text':text}
def line(kind,text):
    return {'cells':[{'kind':kind,'text':text}]}
panel = {'rows':[
    line('heading','StreamStretch'),
    line('text','En Yapfast compatible, pulsa Automático para llenar el reproductor. Original deshace el ajuste.'),
    {'cells':[button(k,v) for k,v in OPTIONS[:2]]},
    line('muted','Solo si el vídeo trae franjas negras a los lados, elige el formato del juego. Se recortarán los bordes.'),
    *[{'cells':[button(k,v)]} for k,v in OPTIONS[2:]],
    line('muted','En Yapfast oficial, guarda el visor y ábrelo con Chrome o Edge. El ajuste interno necesita la versión compatible.'),
    {'cells':[button('export','Guardar visor local…')]}
]}

# WebAssembly encoder. Only fixed JSON requests go to Extism. The guest scans the
# host's compact InputEvent for its own quoted button id and never forwards input.
def u(n):
    assert n>=0
    return bytes([n]) if n<128 else bytes([(n&127)|128])+u(n>>7)
def s(n):
    return bytes([n]) if n<64 else bytes([(n&127)|128])+s(n>>7)
def packed(b):return u(len(b))+b
def word(t):return packed(t.encode())
def vec(entries):return u(len(entries))+b''.join(entries)
def sec(i,b):return bytes([i])+packed(b)
def const(n):return b'\x41'+s(n)
def get(n):return b'\x20'+u(n)
def put(n):return b'\x21'+u(n)
def call(n):return b'\x10'+u(n)
def inc(n):return get(n)+const(1)+b'\x6a'+put(n)
def body(locals_,code):
    return packed(vec([u(n)+bytes([t]) for n,t in locals_])+code+b'\x0b')
I,L=0x7f,0x7e
types=[]
def typ(args,result=None):
    signature=b'\x60'+packed(bytes(args))+packed(bytes([result]) if result else b'')
    if signature not in types:types.append(signature)
    return u(types.index(signature))
imports=[]
def env(name,args,result=None,namespace='env'):
    imports.append(word('extism:host/'+namespace)+word(name)+b'\0'+typ(args,result))
    return len(imports)-1
length=env('input_length',[],L)
load=env('input_load_u8',[L],I)
alloc=env('alloc',[L],L)
store=env('store_u8',[L,I])
host=env('yf_call',[L],L,'user')
free=env('free',[L])
functions=[];codes=[];exports=[];data=bytearray()
def func(name,args,result,locals_,code):
    index=len(imports)+len(functions)
    functions.append(typ(args,result));codes.append(body(locals_,code))
    if name:exports.append(word(name)+b'\0'+u(index))
    return index
def save(raw):
    pos=len(data);data.extend(raw)
    return const(pos)+const(len(raw))
def request(method,**payload):
    return save(json.dumps(dict(method=method,payload=payload),ensure_ascii=False,separators=(',',':')).encode())+call(send)
loop=b'\x03\x40'; end=b'\x0b'; ret=b'\x0f'; cond=b'\x04\x40'; again=b'\x0c\x00'
add=b'\x6a'; extend=b'\xad'; read8=b'\x2d\x00\x00'
# contains(offset, length, input_size), locals start and cursor. Full "quoted"
# ids only. No raw address from the user or a remote URL is used.
contains=func(None,[I,I,I],I,[(2,I)],
    loop+get(3)+get(1)+add+get(2)+b'\x4b'+cond+const(0)+ret+end+
    const(0)+put(4)+b'\x02\x40'+loop+
    get(4)+get(1)+b'\x4f'+cond+const(1)+ret+end+
    get(3)+get(4)+add+extend+call(load)+get(0)+get(4)+add+read8+
    b'\x47\x0d\x01'+inc(4)+again+end+end+inc(3)+again+end+const(0))
# send(offset,length), locals cursor and Extism handle. One bounded copy.
send=func(None,[I,I],None,[(1,I),(1,L)],
    get(1)+extend+call(alloc)+put(3)+get(3)+b'\x50'+cond+ret+end+
    loop+get(3)+get(2)+extend+b'\x7c'+get(0)+get(2)+add+read8+call(store)+
    inc(2)+get(2)+get(1)+b'\x49\x0d\x00'+end+
    get(3)+call(host)+call(free))
for name in ['activate','deactivate','event','hook','command']:
    func('yf_'+name,[],I,[],const(0))
def on(key,actions):
    return (save(('"ss_'+key+'"').encode())+get(0)+call(contains)+cond+
        actions+const(0)+ret+end)
inputs=call(length)+b'\xa7'+put(0)+get(0)+const(4096)+b'\x4b'+cond+const(0)+ret+end
inputs+=on('open_panel',request('ui.open_dialog',tree=panel))
for key,label in OPTIONS:
    inputs+=on(key,request('settings.set',key='format',value=key)+request('ui.clear_slot',slot='dialog'))
inputs+=on('export',request('files.save',name='StreamStretch.html',text=(HERE / 'Visor.html').read_text(encoding='utf-8')))
func('yf_input',[],I,[(1,I)],inputs+const(0))
assert len(data)<65536
module=(b'\0asm\1\0\0\0'+sec(1,vec(types))+sec(2,vec(imports))+sec(3,vec(functions))
    +sec(5,b'\x01\x01\x01\x01')+sec(7,vec(exports))+sec(10,vec(codes))
    +sec(11,vec([b'\0'+const(0)+end+packed(data)])))
(OUT/'StreamStretch.wasm').write_bytes(module)
