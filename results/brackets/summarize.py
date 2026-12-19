from pathlib import Path
import pandas as pd,json,zipfile
base=Path(__file__).resolve().parent
frames=[]
for p in base.glob('*/summary.csv'):
    d=pd.read_csv(p)
    cad=json.loads((p.parent/'cad/parts.json').read_text())
    d['steel_kg']=sum(b['volume']*7.85e-6 for n,b in cad.items() if n.startswith(('Upper','Lower')))
    d['cad_kg']=sum(b['volume']*(7.85e-6 if n.startswith(('Upper','Lower')) else 7.55e-7 if n=='Oak' else 5.95e-7) for n,b in cad.items())
    d['wood_mm']=30-d.t
    frames.append(d)
df=pd.concat(frames).sort_values(['t','L','case'])
print(df[['t','L','case','max_norm','steel_ip_vm','steel_sf','pull_N','shear_N','rotation_deg','cad_kg']].round(3).to_string(index=False))
if len(df)!=21:raise SystemExit()
assert (df.force_error<.01).all() and (df.moment_error<1).all() and (df.contact_error<1e-6).all() and (df.min_jacobian>0).all()
df.to_csv(base/'summary.csv',index=False,encoding='utf-8-sig')
html="""<!doctype html><html lang="ja"><meta charset="utf-8"><title>StandFEM | 金具比較</title><style>body{font:16px system-ui;color:#123447;margin:4% auto;max-width:1120px}th,td{padding:10px;border-bottom:1px solid #c9d9dc;text-align:right}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th{background:#123447;color:white}h2{margin-top:2em}b{color:#ac391e}p{line-height:1.7}tr:nth-child(odd){background:#f2f7f7}</style>
<h1>StandFEM　金具の板厚と脚長</h1>
<p>木板30 mm、底面固定、自重込み。幅30 mmの金具8枚、片脚3本。現行のねじ位置は9、17.5、26 mm。変更案は曲げ起点から12 mm、脚長の半分、脚長−12 mm。掘り込みは鋼板厚と同じ。</p>
<p>赤字は最大変位3 mm超または降伏安全率2未満。245 MPa以上は線形外挿。ねじ耐力、割裂と曲げ加工部は未評価。木材は直交異方性、接合は48本のねじばねと圧縮接触。全体34 mm、金具の局所指定8 mm。数値は比較用で製作保証に使えない。</p>"""
for c,title in [('LC06','左右 450 N'),('LC08','左右 50 N'),('LC05','手前右 1000 N')]:
    html+=f'<h2>{c}　{title}</h2><table><tr>'+''.join('<th>'+x+'</th>' for x in ['厚×脚長 mm','合成 mm','鋼 MPa','安全率','引抜 N','せん断 N','回転 °','金具 kg','総質量 kg'])+'</tr>'
    for r in df[df.case==c].itertuples():
        cells=[f'{r.t:g} × {r.L}',f'{r.max_norm:.3f}',f'{r.steel_ip_vm:.1f}',f'{r.steel_sf:.2f}',f'{r.pull_N:.0f}',f'{r.shear_N:.0f}',f'{r.rotation_deg:.3f}',f'{r.steel_kg:.2f}',f'{r.cad_kg:.2f}']
        for i,fail in [(1,r.max_norm>3),(3,r.steel_sf<2)]:
            if fail:cells[i]='<b>'+cells[i]+'</b>'
        html+='<tr>'+''.join('<td>'+x+'</td>' for x in cells)+'</tr>'
    html+='</table>'
(base/'report.html').write_text(html+'</html>',encoding='utf8')
with zipfile.ZipFile(base/'brackets.zip','w',8) as z:
    for p in base.glob('*/*/*'):
        if p.is_file() and p.parent.name in ['cad','config']:
            name=p.relative_to(base)
            if p.suffix=='.f3d':name=name.with_name('OakStand_'+p.parents[1].name+'.f3d')
            z.write(p,name)
    for n in ['report.html','summary.csv','run.py','summarize.py']:z.write(base/n,n)
