# 편집기용 자료 만들기: 영상 + 구간 목록(project.json) -> editor/clips/*.mp4 (480p 미리보기), editor/data.json (자막, 파형)
#   python prep.py project.json
# project.json 형식은 README.md 와 project.example.json 참고. 시각은 모두 원본 영상 기준 초.
import os, sys, json, subprocess, hashlib
import numpy as np
W = os.path.dirname(os.path.abspath(__file__)); PJ = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'project.json')
P = json.load(open(PJ, encoding='utf-8')); os.chdir(W); os.makedirs('editor/clips', exist_ok=True); os.makedirs('cache', exist_ok=True)
vpath = lambda v: v if os.path.isabs(v) else os.path.join(os.path.dirname(PJ), v)
AUD = {}
def audio(v):
    """영상의 소리를 16kHz 모노로 한 번만 뽑아 둔다(파형 그리기용)"""
    if v not in AUD:
        f = os.path.join('cache', hashlib.md5(v.encode('utf-8')).hexdigest()[:12] + '.s16')
        if not os.path.exists(f): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', f], check=True)
        AUD[v] = np.memmap(f, dtype=np.int16, mode='r')
    return AUD[v]
def wave(v, t0, t1):
    x = np.abs(np.asarray(audio(v)[int(t0 * 16000):int(t1 * 16000)], dtype=np.float32) / 32768.0); n = len(x) // 320
    return [int(min(q * 260, 100)) for q in x[:n * 320].reshape(n, 320).max(axis=1)] if n else []      # 0.02초마다 한 칸
def clip(key, v, t0, t1):
    f = f'editor/clips/{key}.mp4'
    if os.path.exists(f): return
    enc = ['-c:v', 'h264_nvenc', '-b:v', '1500k'] if P.get('gpu') else ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '26']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t0:.2f}', '-t', f'{t1 - t0:.2f}', '-i', v, '-vf', 'scale=854:480', '-r', str(P.get('fps', '30000/1001'))] + enc +
                   ['-g', '15', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '96k', '-ac', '1', '-movflags', '+faststart', f], check=True)
OLD = {d['key']: d for d in json.load(open('editor/data.json', encoding='utf-8'))} if os.path.exists('editor/data.json') else {}
items = []
for n, it in enumerate(P['items']):
    key = str(it.get('key', n)); v = vpath(it.get('video', P.get('video'))); pad = it.get('pad', P.get('pad', 6)); a, b = float(it['a']), float(it['b'])
    t0 = max(a - pad, 0); t1 = b + pad; o = OLD.get(key); f = f'editor/clips/{key}.mp4'
    if o and o['t0'] <= a - 1 and o['t0'] + o['dur'] >= b + 1 and os.path.exists(f): t0 = o['t0']; t1 = o['t0'] + o['dur']      # 저장된 수정값(edits.json)이 어긋나지 않게 기준 시각을 유지
    elif o and os.path.exists(f): os.remove(f); print('!! 기준 시각이 바뀜(이 항목의 기존 수정값은 다시 확인):', key, o['t0'], '->', round(t0, 2))
    t0 = round(t0, 2); r = lambda x: round(float(x) - t0, 2); clip(key, v, t0, t1)
    d = {'key': key, 'group': it.get('group', ''), 'name': it.get('name', key), 'area': it.get('area', ''), 'kind': it.get('kind', 'sub'), 't0': t0, 'dur': round(t1 - t0, 2), 'start': r(a), 'end': r(b),
         'cuts': [[r(s), r(e)] for s, e in it.get('cuts', [[a, b]])], 'drop': 1 if it.get('drop') else 0, 'wave': wave(v, t0, t1),
         'subs': [{'id': str(u.get('id', f'{key}-{i}')), 's': r(u['s']), 'e': r(u['e']), 'ko': u.get('ko', ''), 'en': u.get('en', '')} for i, u in enumerate(it.get('subs', []))]}
    if d['kind'] == 'card': d['head'] = it.get('head', {'ko': '', 'en': ''}); d['items'] = it.get('items', [])
    if it.get('caps'): d['caps'] = [{'s': r(c['s']), 'ko': c.get('ko', ''), 'en': c.get('en', '')} for c in it['caps']]
    items.append(d); print(key, d['name'], f"{d['dur']}초", flush=True)
json.dump(items, open('editor/data.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(items), '개 항목 -> editor/data.json. 이제 "편집기 열기.bat" 을 실행하세요.')
