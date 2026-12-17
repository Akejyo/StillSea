"""Rebuild schema documents from the same public parameter catalogue."""
from stillsea.configuration import SOURCES,CURVES,presets
from stillsea.parameters import REG
from stillsea.paths import ROOT,write,read
def obj(props,req=(),**kwargs):
    return dict(type='object',properties=props,additionalProperties=False,required=list(req),**kwargs)
def num(lo=0,hi=86400):return dict(type='number',minimum=lo,maximum=hi)
def choice(*items):return dict(anyOf=list(items))
def array(x):return dict(type='array',items=x)
def options(x):return {'enum':list(x)}
def one(*names):return [dict(required=[n]) for n in names]
def build():
    folder=ROOT/'schemas'
    folder.mkdir(exist_ok=True)
    def save(name,data):write(folder/(name+'.schema.json'),{'$schema':'https://json-schema.org/draft/2020-12/schema',**data})
    text=dict(type='string',minLength=1)
    plain=dict(type='string')
    flag=dict(type='boolean')
    file=dict(type='string',pattern=r'\.[jJ][sS][oO][nN]$')
    def ref(name):return {'$ref':name+'.schema.json'}
    p=presets()
    def named(k):return choice(file,options(p[k]))
    textures=obj(dict(moon=text,stars=text))
    groups={}
    values={}
    for name,r in REG.items():
        v=num(r['minimum'],r['maximum'])
        if r['type']=='color':
            v=choice(dict(type='string',pattern='^#[a-fA-F0-9]{6}$'),dict(**array(v),minItems=3,maxItems=3))
        v.update(default=r['default'],description=r['description'])
        group,k=name.split('.')
        groups.setdefault(group,{})[k]=v
        values[name]=v
    scene=obj(dict(preset=options(p['scene']),textures=textures,**{k:obj(v) for k,v in groups.items()}))
    save('scene',choice(named('scene'),scene))
    at=obj(dict(seconds=num(),progress=num(0,1),from_end=num(),track=text),oneOf=one('seconds','progress','from_end'))
    kf=obj(dict(at=at,curve=options(CURVES),values=obj(values,minProperties=1)),['at','values'])
    save('direction',choice(named('direction'),obj(dict(preset=options(p['direction']),seed=dict(type='integer',minimum=0,maximum=2147483647),keyframes=array(kf)))))
    mapping=obj(dict(source=options(SOURCES),target=options(k for k,r in REG.items() if r['music']),enabled=flag,mode=options(['add','multiply']),amount=num(-4,4),threshold=num(0,1),attack=num(0,60),release=num(0,120),lookahead=num(0,60),min=num(-4,5),max=num(-4,5)),['source','target'])
    save('music-response',choice(named('music_response'),obj(dict(preset=options(p['music_response']),enabled=flag,strength=num(0,2),mappings=array(mapping)))))
    shared=dict(style=options(read(ROOT/'presets/styles.json')),gap=num(),fade_in=num(),fade_out=num())
    item=obj(dict(id=text,file=text,title=text,artist=plain,album=plain,cover=text,gain_db=num(-120,24),**shared),['file'])
    pl=dict(m4a_timing=options(['decoded','packet']),tracks=dict(**array(item),minItems=1),directory=text,trim_db=num(-120,24),transition=num(.001),**shared)
    typ=obj(dict(enabled=flag,playlist_page=flag,credit=plain,subtitle=plain,ending=plain,translation=plain))
    output=obj(dict(profile=options(['preview','final']),segment_seconds=dict(type='integer',minimum=1,maximum=3600)))
    edit=obj(dict(track=text,aurora_factor=num(0,1),edge_seconds=num(.001)),['track','aurora_factor'])
    save('project',obj(dict(occurrence_edits=array(edit),version={'const':2},assets=obj(dict(pack=options(['standard','astronomical']),version=options(['1']))),title=text,artist=plain,subtitle=plain,ending=plain,translation=plain,playlist_page=flag,
        playlist=choice(file,obj(pl,oneOf=one('tracks','directory'))),typography=choice(file,flag,typ),output=choice(file,output),textures=textures,
        scene=ref('scene'),direction=ref('direction'),music_response=ref('music-response'),**pl),['version'],oneOf=one('tracks','directory','playlist')))
    write(folder/'parameters.json',REG)
if __name__=='__main__':build()
