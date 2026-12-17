import os, json, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro import KPipeline
from scipy.signal import resample_poly
import torch
torch.set_num_threads(2)
out=Path("audio/stubbs")
out.mkdir(parents=True,exist_ok=True)
scripts={
"en":("a","am_michael",1.08,"""An Alaskan town had the same mayor for twenty years. He was a cat.

Talkeetna is a tiny village of about nine hundred people, tucked between icy mountains. Officially, it doesn't even have a mayor.

So, the story goes, the locals decided to vote for someone they could trust. A little orange cat with a stubby tail, who lived at the general store. His name was Stubbs.

Stubbs won, of course. He didn't campaign. He didn't even know there was an election. And word spread fast. Tourists started showing up from far away, just to meet the mayor.

Then one day, a dog attacked him, and he was badly hurt. The whole town came together to pay for the vet.

Stubbs recovered and went back to work. Which meant napping in the sun, and greeting visitors.

But here's the thing. He never gave a speech. He never signed a law. He never promised anything.

And when he passed away, at twenty years old, the entire town mourned. Nobody had any doubt: he was the best mayor they'd ever had."""),
"pt-br":("p","pm_alex",1.0,"""Uma cidade do Alasca teve o mesmo prefeito por vinte anos. Ele era um gato.

Talkeetna é uma vila de uns novecentos moradores, no meio das montanhas geladas. Oficialmente, ela nem tem prefeito.

Então, diz a história, os moradores resolveram votar em alguém de confiança. Um gatinho laranja, de rabo curtinho, que morava na loja da cidade. O nome dele era Stubbs.

Stubbs ganhou, claro. E logo a notícia se espalhou. Turistas começaram a chegar de longe só para conhecer o prefeito.

Um dia, ele foi atacado por um cachorro e ficou muito ferido. A cidade inteira se mobilizou para pagar o veterinário.

Stubbs se recuperou e voltou ao trabalho: dormir no sol e receber visitas.

Mas olha só. Ele nunca fez um discurso. Nunca assinou uma lei. Nunca prometeu nada.

E, quando ele morreu, aos vinte anos, a cidade inteira chorou. Ninguém tinha dúvida: foi o melhor prefeito que eles já tiveram.""")
}
report={}
sr=24000
for lang,(code,voice,speed,script) in scripts.items():
    pipe=KPipeline(lang_code=code,repo_id="hexgrad/Kokoro-82M")
    chunks=[]
    for paragraph in script.split("\n\n"):
        parts=[]
        for gs,ps,audio in pipe(paragraph,voice=voice,speed=speed,split_pattern=r"\n+"):
            if audio is None: continue
            a=np.asarray(audio,dtype=np.float32).reshape(-1)
            nz=np.flatnonzero(np.abs(a)>0.003)
            if nz.size:
                a=a[max(0,nz[0]-720):min(len(a),nz[-1]+1440)]
            parts.append(a)
        assert parts,"Missing narration"
        chunks.append(np.concatenate(parts))
    gap=np.zeros(int(sr*.22),dtype=np.float32)
    a=np.concatenate([v for i,c in enumerate(chunks) for v in ([gap,c] if i else [c])])
    assert np.isfinite(a).all() and np.max(np.abs(a))>.02
    duration=len(a)/sr
    # Preserve the natural voice and use only bounded pitch-preserving tempo adjustments.
    target=52.0
    tempo=min(1.14,max(.92,duration/target))
    temp=out/f"{lang}-source.wav"
    sf.write(temp,a,sr)
    mp3=out/f"Stubbs-{lang}.mp3"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(temp),"-af",f"atempo={tempo:.5f},loudnorm=I=-16:TP=-1.5:LRA=7","-ar","24000","-ac","1","-codec:a","libmp3lame","-b:a","96k",str(mp3)],check=True)
    temp.unlink()
    sec=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(mp3)]))
    subprocess.run(["ffmpeg","-v","error","-i",str(mp3),"-f","null","-"],check=True)
    report[lang]={"voice":voice,"speed":speed,"original_seconds":round(duration,3),"tempo":round(tempo,4),"seconds":round(sec,3),"bytes":mp3.stat().st_size}
    print("AUDIO_READY",lang,json.dumps(report[lang]),flush=True)
(out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
