"""仅在手动运行本文件时联网。用官方文件哈希验证，支持断点重试。"""
from pathlib import Path
import concurrent.futures as futures
import sys, time, hashlib, subprocess, os
SIZE = 1834426016
HASH = '061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a'
NAME = 'Qwen3-1.7B-Q8_0.gguf'
URL = 'https://modelscope.cn/models/Qwen/Qwen3-1.7B-GGUF/resolve/master/' + NAME
FOLDER = Path(__file__).resolve().parent / 'runtime'
TARGET = FOLDER / NAME
PART = FOLDER / (NAME+'.part')
CHUNK = 16*1024*1024

def verify(path):
    if not path.is_file() or path.stat().st_size!=SIZE: return False
    h=hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda:f.read(2**20),b''):h.update(data)
    return h.hexdigest()==HASH

def get(n):
    start=n*CHUNK
    end=min(SIZE,start+CHUNK)-1
    marker=FOLDER/f'.part-{n}'
    if marker.exists() and PART.exists():return n
    for attempt in range(5):
        r=subprocess.run(['curl.exe' if os.name=='nt' else 'curl','-fsSL','--connect-timeout','12','--max-time','90','--max-filesize',str(CHUNK),'-r',f'{start}-{end}',URL],stdout=subprocess.PIPE)
        if r.returncode==0 and len(r.stdout)==end-start+1:
            with PART.open('r+b') as f:
                f.seek(start)
                f.write(r.stdout)
            marker.touch()
            return n
        time.sleep(2+attempt)
    raise RuntimeError(f'下载第 {n} 段失败，可重新运行续传。')

def main():
    FOLDER.mkdir(exist_ok=True)
    if verify(TARGET): print('模型校验成功'); return
    if TARGET.exists():raise RuntimeError('模型不完整，请先移走旧文件。')
    if not PART.exists():
        with PART.open('xb') as f:f.truncate(SIZE)
        for m in FOLDER.glob('.part-[0-9]*'):m.unlink()
    count=(SIZE+CHUNK-1)//CHUNK
    with futures.ThreadPoolExecutor(max_workers=5) as pool:
        for i,job in enumerate(futures.as_completed([pool.submit(get,n) for n in range(count)])):
            job.result()
            if (i+1)%5==0:print(i+1,'/',count,flush=True)
    if not verify(PART):
        for n in range(count):(FOLDER/f'.part-{n}').unlink(missing_ok=True)
        raise RuntimeError('校验失败，请重新运行。')
    PART.rename(TARGET)
    for n in range(count):(FOLDER/f'.part-{n}').unlink(missing_ok=True)
    print('SHA256 OK',HASH)
if __name__=='__main__': main()

