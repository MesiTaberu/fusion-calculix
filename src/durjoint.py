"""D425 independent cycles, proportional endpoint screening and local sensitivity."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import yaml
from scripts.insert425_vv import coupled
from src.d4_seat import model, cfg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/results/durjoint'
GEOM = yaml.safe_load((ROOT/'variants/d425/config/geometry.yaml').read_text())
CONF = yaml.safe_load((ROOT/'config/durjoint.yaml').read_text())
SPECTRUM = yaml.safe_load((ROOT/'config/durability.yaml').read_text())
CONF['daily']=SPECTRUM['daily']
METAL = CONF['metal']


def demand(delta_t, delta_v, lever):
    d = METAL['d_mm'] - .9382 * METAL['pitch_mm']
    return abs(delta_t)/(np.pi*d*d/4) + 32*lever*delta_v/(np.pi*d**3)


def damage(stress_range, count):
    return count/METAL['N_ref']*(stress_range/METAL['delta_sigma_MPa'])**METAL['m']


def compare(base, end, tag):
    key = ['label','row']
    a,b = [df.set_index(key).sort_index() for df in (base,end)]
    if not a.index.is_unique or not a.index.equals(b.index):
        raise ValueError("Mismatched fastener ID")
    if not np.allclose(a[['x','y','z']], b[['x','y','z']], atol=1e-5, rtol=0):
        raise ValueError("Fastener geometry changed within cycle")
    dv = np.linalg.norm((b-a)[['tx','ty','tz']],axis=1)
    dt = b.axial-a.axial
    result = b[['x','y','z','axial','shear']].copy()
    result['case'] = tag
    result['T0_N'] = a.axial
    result['V0_N'] = a.shear
    result['Ta_N'] = abs(dt)/2
    result['Tm_N'] = (a.axial+b.axial)/2
    result['Va_N'] = dv/2
    grain = np.array([GEOM['grain'][label.split('_')[-1]] for label in b.index.get_level_values('label')])
    grain = grain/np.linalg.norm(grain,axis=1)[:,None]
    cos = abs((grain*b[['tx','ty','tz']].values).sum(1))/b.shear.clip(lower=1e-12)
    result['angle_rad']=np.arccos(np.clip(cos,0,1))
    return pd.concat([result.assign(lever_mm=h,range_MPa=demand(dt,dv,h)) for h in METAL['lever_mm']]).reset_index()


def local(df):
    ins = CONF['insert']
    seat = model(3, cfg['radius'])
    records = []
    for case,group in df[df.lever_mm==0].groupby('case'):
        for mode in ['axial','shear']:
            for material in ['Rubber','Oak']:
                sub=group[group.label.str.endswith('_Oak')==(material=='Oak')]
                if sub.empty:
                    continue
                r = sub.loc[sub[mode].idxmax()]
                t,v=r.axial,r.shear
                rec=dict(case=case,mode=mode,label=r.label,row=r.row,T=t,V=v,material=material)
                if t>v and t>0:
                    response,_ = seat(t,v,cfg['penalty'])
                    rec.update(pressure_MPa=response['pressure'],moment_Nmm=response['shaft_moment'],
                               force_err_N=response['force_err'])
                if material=='Oak' or min(t,v)<=0:
                    records.append(rec)
                    continue
                for ratio in ins['stiffness_fraction']:
                    for mu in ins['friction']:
                        data=coupled(t,v,r.angle_rad,32,E=ratio,mu=mu)
                        records.append(dict(rec,k_fraction=ratio,mu=mu,**data))
    return pd.DataFrame(records)


def run(source=ROOT/'.femcache/durability/A', out=OUT):
    out.mkdir(parents=True,exist_ok=True)
    plate=yaml.safe_load((ROOT/'variants/d425/config/geometry.yaml').read_text())['plate']
    if (plate['t'],plate['hole'],plate['sink'],plate['pilot'])!=(6,5.5,10,7.8):
        raise ValueError('Rebuild countersink and insert geometry before local evaluation')
    def read(tag):
        return pd.read_csv(source/tag/'fasteners.csv')
    data=[]
    base=read('base')
    for kind in ['center','front','offset','uniform','combined','corner','LC']:
        for f in ([11] if kind=='LC' else CONF['independent']):
            tag=kind+str(f)
            data.append(compare(base,read(tag),tag).assign(force=f))
    df=pd.concat(data,ignore_index=True)
    if not np.isfinite(df[['range_MPa','Ta_N','Va_N','angle_rad']]).all().all():
        raise ValueError('Bad endpoint data')
    df.to_csv(out/'cycles.csv',index=False)
    ind=pd.concat([df[df.force==f].assign(n=n) for f,ns in CONF['independent'].items() for n in ns])
    ind['D']=damage(ind.range_MPa,ind.n)
    ind.sort_values('D',ascending=False).to_csv(out/'independent.csv',index=False)
    daily=df[df.case.isin(CONF['daily'])].copy()
    daily['D']=damage(daily.range_MPa,daily.case.map(CONF['daily'])*SPECTRUM['days']*SPECTRUM['years'])
    daily.to_csv(out/'contributions.csv',index=False)
    total=daily.groupby(['label','row','lever_mm']).D.sum().reset_index().sort_values('D',ascending=False)
    total.to_csv(out/'ranking.csv',index=False)
    details=local(df)
    details.to_csv(out/'local.csv',index=False)
    worst=total.iloc[0]
    high=details[(details.k_fraction==1)&(details.mu==.25)].sort_values('uz').iloc[-1]
    low=details[(details.k_fraction==.5)&(details.mu==.25)].sort_values('uz').iloc[-1]
    fig,axes=plt.subplots(3,1,figsize=(7,10),layout='constrained')
    s=df[df.lever_mm==0].groupby('case')[['Ta_N','Va_N']].max()
    s.plot.barh(ax=axes[0],xlabel='Amplitude [N]',ylabel='')
    total.groupby('lever_mm').D.max().plot.bar(ax=axes[1],ylabel='10 y damage proxy (log)',logy=True,rot=0,xlabel='Assumed lever [mm]')
    details.groupby(['k_fraction','mu']).uz.max().unstack().plot.bar(ax=axes[2],ylabel='Peak axial motion [mm]',rot=0,xlabel='Local stiffness fraction')
    fig.savefig(out/'joints.png',dpi=190)
    plt.close(fig)
    (out/'README.md').write_text(f"""# D425 締結部の耐久スクリーニング

**実物の10年耐久は未判定。** [入力仮定](../../../config/durjoint.yaml)の10年使用スペクトルで、曲げ腕を6 mmとした厳しい側のねじ公称応力による最大損傷指標は {worst.D:.3g}（{worst.label} 穴{int(worst.row)}、0始まり）。腕0 mmの全ねじ最大は {total[total.lever_mm==0].D.max():.3g}。角部は独立試験の参考値に限る。

![締結力振幅・曲げ腕・局所剛性の感度](joints.png)

## 評価方法

[締結部別両端値](cycles.csv) のTaは共通持続状態から各荷重端までの軸力差絶対値の半分、Vaは符号付きせん断ベクトルの差の長さの半分。最大Ta {df.Ta_N.max():.2f} N、最大Va {df.Va_N.max():.2f} N。端点間の経路内極値や非比例な回転は未反映。T0は自重・常設物・締結時、除荷後の残存軸力は未同定。

[EN 1993-1-9:2005 表8.1 項14]({METAL['url']})の引張ボルトの公称応力範囲50 MPa・200万回を比較尺度とし、M5並目の有効径近似4.249 mm、断面係数πd³/32。範囲は軸応力範囲と仮想腕×せん断ベクトル差による最大曲げ応力範囲の和。ねじのねじ山切欠きは分類曲線に含まれる想定で、Goodman補正の重複適用は避けた。軸受部での荷重分担・曲げ腕・頭首の形状と強度区分が未確定。勾配3の単一線を疲労限度以下まで延長した参考指標 D=Σn/200万×(範囲/50)³。規格適合・保証寿命・破損確率を示さない。

[独立耐久試験](independent.csv)と[実使用内訳](contributions.csv)を別扱いとし各負荷後に持続状態に戻る仮定。ねじ別に合算した[危険順](ranking.csv)を示す。

## 鬼目ナットと皿面

[局所再解析](local.csv)は材料別最大軸力と最大せん断の各位置で同時刻の荷重対を使用。ラバーウッドには[らせん斜面・下穴支圧モデル](../insert425_vv/README.md)を周方向32分割で適用。摩擦0.25で局所剛性を初期の100%から50%に仮想低下させると全ケース中の最大軸変位は {high.uz:.4f} から {low.uz:.4f} mmへ変化。最大平衡残差 {details.residual_N.max():.2g} N。荷重は固定し、回転を拘束。オークには樹種固有の局所モデルがないため転用しない。摩擦なし90°皿面は軸力がせん断より大きい組だけ3分割の既存ソリッドを再計算。最大面圧 {details.pressure_MPa.max():.1f} MPaは分割依存の参考値。空欄は未評価。

[繰返し引抜き実験]({ins_url()})は木材に直に打った構造用ねじの試験。硬材試験体で引抜き破壊の観測例がなく、鬼目ナット用の疲労係数は導出不能。[軸方向の鋼製木ねじ実験](https://doi.org/10.1016/j.conbuildmat.2019.03.200)も構造用ねじで、皿小ねじの頭首寿命に適用できない。実材端距離・下穴・施工条件を再現し、初期および繰返し後の引抜き耐力、同時横力下の割裂、残留めり込み、軸力、回転と剛性を測定する必要がある。
""",encoding='utf8')


def ins_url():
    return CONF['insert']['url']


if __name__=='__main__':
    run()
