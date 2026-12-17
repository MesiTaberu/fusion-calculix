from src.study import cfg, frame, pd

base = dict(cfg("study")["base"], t=4.5, b=80, L=100, n=8, panel=24, oak=40)
results = []
for case in ["LC02", "LC04"]:
    for k, v in [("panel", 24), ("panel", 21), ("panel", 18), ("oak", 35), ("oak", 30)]:
        p = dict(base, **{k: v})
        a, _ = frame(p, case)
        a.update(
            case=case,
            tip_clearance=p["panel"] - p["t"] - cfg("study")["screw"]["embed"],
        )
        results.append(a)
d = pd.DataFrame(results)
d.to_csv("docs/panels.csv", index=False)
print(d[["case", "panel", "oak", "uz", "deg", "pull", "tip_clearance"]])
