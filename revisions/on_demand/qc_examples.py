"""Stage only the two reviewed QA examples using local owner files."""
import hashlib
from pathlib import Path
import shutil
import sys
import wave

HERE=Path(__file__).resolve().parent
scene,motion,pulse,root=map(Path,sys.argv[1:])
for path,digest in [(scene,'01aa9157991759d5104e3ec4e95b5dff0162dbbbeb1ea6163a64df6c709def1d'),
                    (motion,'6c85d6a8af375bd835276ba1be6ed2d5621054430bd429d2aeaf7569b9dbe1bb'),
                    (pulse,'0c80d2cacf62f31ab77239882abc6ae9566c60374cf8baae2c92b13bbb15430d')]:
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(path.name)
root.mkdir(mode=0o700)
for template in ('T02','T03'):
    dest=root/template
    dest.mkdir(mode=0o700)
    shutil.copyfile(scene,dest/'Pixiv-Salsa-QC.zip')
    shutil.copyfile(motion,dest/'pixiv-motion.json')
    if template=='T02':
        shutil.copyfile(pulse,dest/'music.wav')
    else:
        with wave.open(str(pulse)) as source, wave.open(str(dest/'music.wav'),'wb') as target:
            target.setparams(source.getparams())
            import array
            x=array.array('h',source.readframes(192000-1600-1024))
            for i in range(512):
                x[-512+i]=round(x[-512+i]*(511-i)/511)
            target.writeframes(bytes(3200)+x.tobytes()+bytes(2048))
    for local,remote in [('job','job'),('review','review')]:
        shutil.copyfile(HERE/f'qc-{template}-{local}.json',dest/f'{remote}.json')
