"""D425 wood direction screening. No transfer of species-independent S-N life."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import yaml

from .wood import axes

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / 'config/durwood.yaml').read_text(encoding='utf8'))


def lrt(stress, basis):
    """CCX GLOBAL=YES DAT order xx yy zz xy xz yz, physical shear."""
    tensor = stress[..., [[0,3,4], [3,1,5], [4,5,2]]]
    local = basis @ tensor @ basis.T
    return local[..., [0,1,2,0,0,1], [0,1,2,1,2,2]]


def orientation(folder):
    lines = (folder/'orientations.inp').read_text().splitlines()
    return {line.split('NAME=G')[1]: axes(v[:3], v[3:6])
            for i,line in enumerate(lines) if 'NAME=G' in line
            for v in [np.fromstring(lines[i+1], sep=',')]}


def peaks(low, high):
    a, b = np.minimum(low, high), np.maximum(low, high)
    return np.concatenate((np.maximum(0,b[...,:3]), np.maximum(0,-a[...,:3]),
                           np.maximum(abs(a[...,3:]),abs(b[...,3:]))), axis=-1)


def run(source, out):
    base = source/'base'
    with np.load(base/'split.npz') as m:
        mesh = {k:m[k] for k in ['x','e','p','names']}
    with np.load(base/'solution.npz') as z:
        initial = z['ip']
    Q = orientation(base)
    rows = []
    cases = [s+str(n) for s in ['center','front','offset','uniform','combined','corner']
             for n in [300,500,1000]]+['LC11']
    missing = []
    for case in cases:
        folder = source/case
        if not (folder/'solution.npz').exists():
            missing.append(case)
            continue
        if Q.keys()!=orientation(folder).keys() or any(
                not np.allclose(Q[k],orientation(folder)[k]) for k in Q):
            raise ValueError('orientation mismatch')
        with np.load(folder/'split.npz') as m:
            if any(not np.array_equal(m[k],v) for k,v in mesh.items()):
                raise ValueError('mesh mismatch')
        with np.load(folder/'solution.npz') as z:
            loaded = z['ip']
        if initial.shape!=loaded.shape or not np.isfinite([initial,loaded]).all():
            raise ValueError('incompatible stress records')
        for part, label in enumerate(mesh['names']):
            if label not in ('Bottom','SideR','SideL','Oak'):
                continue
            material = 'Oak' if label=='Oak' else 'Rubber'
            idx = np.flatnonzero(mesh['p']==part)
            a,b = (lrt(s[idx],Q[label]) for s in [initial,loaded])
            peak = peaks(a,b)
            for j,mode in enumerate(CFG['modes']):
                k = [0,1,2,0,1,2,3,4,5][j]
                field = peak[...,j]
                i,ip = np.unravel_index(field.argmax(),field.shape)
                lo,hi = a[i,ip,k], b[i,ip,k]
                ref = CFG[material]['strengths'][j]
                elem = idx[i]
                x,y,z = mesh['x'][mesh['e'][elem,:4]].mean(axis=0)
                rows.append(dict(case=case,part=label,mode=mode,element=elem+1,ip=ip+1,
                    centroid_x=x,centroid_y=y,centroid_z=z,
                    peak_MPa=field[i,ip],p99_unweighted_MPa=np.percentile(field,99),
                    base_MPa=lo,loaded_MPa=hi,mean_MPa=(lo+hi)/2,
                    amplitude_MPa=abs(hi-lo)/2,
                    R_signed=min(lo,hi)/max(lo,hi) if max(lo,hi)!=0 else np.nan,
                    max_component_amplitude_MPa=np.max(abs(b[...,k]-a[...,k]))/2,
                    static_reference_MPa=ref,ratio=field[i,ip]/ref if ref else np.nan,
                    fatigue='NOT EVALUATED'))
    if not rows:
        raise ValueError('no load pairs')
    out.mkdir(exist_ok=True,parents=True)
    d = pd.DataFrame(rows).sort_values('ratio',ascending=False)
    d.to_csv(out/'directions.csv',index=False)
    worst = d.dropna(subset=['ratio']).drop_duplicates(['case','part'])
    study = []
    for f in CFG['cyclic']['assumed_peak_fractions']:
        for scale in CFG['cyclic']['assumed_strength_scales']:
            study.append(worst.assign(strength_scale=scale,fatigue_fraction=f,
                                      sensitivity_index=worst.ratio/(scale*f)))
    pd.concat(study).to_csv(out/'sensitivity.csv',index=False)
    text = ['# D425 木材の方向別評価', '',
            '[全方向CSV](directions.csv) ・ [感度CSV](sensitivity.csv) ・ [入力と出典](../../../config/durwood.yaml)',
            '', '**10年の疲労寿命・割裂耐力・長期めり込みは判定不能。** 数表は参照強度のある方向に限ったピーク順位。局所ピークの収束や破壊を意味しない。',
            '', '未計算のペア　'+('、'.join(missing) or 'なし'), '',
            '|条件|板|方向|ピーク MPa|同一点振幅 MPa|静的参照比|仮定指標の幅|',
            '|---|---|---|---:|---:|---:|---:|']
    for r in worst.drop_duplicates('case').itertuples():
        text.append(f'|{r.case}|{r.part}|{r.mode}|{r.peak_MPa:.3f}|{r.amplitude_MPa:.3f}|{r.ratio:.3f}|{r.ratio/.78:.3f}〜{r.ratio/.21:.3f}|')
    text.extend(['', '## 評価範囲', '',
        '同じメッシュと木目を照合し、各積分点の全体応力を入力デッキのL・R・Tへ回転。baseと各負荷の2点を比較した。tは引張、cは圧縮、二文字はせん断。振幅は全成分の符号を保って同一点で算出。R_signedは符号付き最小値／最大値で圧縮同士なら1を超える。要素位置は重心。P99は点数基準。除荷履歴や締結緩和を直接表さない。',
        '', '[USDA 白オーク資料](https://research.fs.usda.gov/download/treesearch/7149.pdf#page=6)の小無欠点材平均と[Hevea 2クローンの試験 Table 5](https://repositorio.unesp.br/server/api/core/bitstreams/f33ca13f-2bec-49e6-af44-931e315c12ed/content)の特性値の方向別下側を採用。白オーク横圧縮は比例限度。横方向引張・圧縮、繊維平行せん断のRとT差は資料不足で同値。白オーク縦引張、両材RTせん断は強度未設定で応力のみ。接着層、節、ねじ谷や孔周囲の初期亀裂には適用できない。',
        '', '[USDA Table 5–17](https://research.fs.usda.gov/treesearch/download/37427.pdf)の含水率12〜15%での疲労点は、樹種、応力比、周波数が異なるため寿命外挿に使わない。仮定指標は静的参照比を強度倍率0.7・1・1.3と疲労残存率0.30・0.45・0.60の積で除したもの。1を超えれば仮定に敏感。実測ばらつきや確率ではなく、回数依存性と平均応力補正は未同定。実板で含水率と木目を記録して各方向の繰返し試験を行い、独立個体で確認する。'])
    (out/'README.md').write_text('\n'.join(text)+'\n',encoding='utf8')


if __name__=='__main__':
    run(ROOT/'.femcache/durability'/(sys.argv[1] if len(sys.argv)>1 else 'A'),
        ROOT/'docs/results/durwood')
