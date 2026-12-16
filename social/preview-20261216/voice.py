import json, sys, math, re
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from kokoro import KPipeline
torch.set_num_threads(2)
root=Path(__file__).parent
item=next(x for x in json.loads((root/'scripts.json').read_text()) if x['id']==sys.argv[1])
p=KPipeline(lang_code=item['lang'],repo_id='hexgrad/Kokoro-82M')
out=root/'voice';out.mkdir(exist_ok=True)
def build(speed):
    tracks=[];parts=[];captions=[];start=0
    for i,line in enumerate(item['lines']):
        parts_audio=[np.asarray(r.audio,dtype=np.float32) for r in p(line,voice=item['voice'],speed=speed) if r.audio is not None]
        a=np.concatenate(parts_audio)
        nonzero=np.flatnonzero(np.abs(a)>.004)
        if len(nonzero):a=a[max(0,nonzero[0]-1200):min(len(a),nonzero[-1]+1800)]
        a=np.concatenate([a,np.zeros(2400,dtype=np.float32)])
        d=len(a)/24000
        words=line.split();n=math.ceil(len(words)/5)
        chunks=[' '.join(words[round(k*len(words)/n):round((k+1)*len(words)/n)]) for k in range(n)]
        sizes=[len(re.sub(r'\W','',s)) for s in chunks];total=sum(sizes);z=0
        for s,w in zip(chunks,sizes):
            captions.append([start+d*z/total,start+d*(z+w)/total,s.upper()]);z+=w
        parts.append([start,start+d,i]);tracks.append(a);start+=d
    return np.concatenate(tracks),parts,captions,start
a,parts,caps,dur=build(.98)
if dur<50.3:a,parts,caps,dur=build(max(.70,.98*dur/51.3))
assert dur>=50,(item['id'],dur)
sf.write(out/(item['id']+'.wav'),a,24000,subtype='PCM_16')
(out/(item['id']+'.json')).write_text(json.dumps(dict(item,duration=dur,parts=parts,caps=caps),ensure_ascii=False))
print('KOKORO VALIDATED',item['id'],item['voice'],dur,flush=True)
