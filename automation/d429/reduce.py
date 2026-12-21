import os
from pathlib import Path
import pandas as pd
from automation.d428.results import metrics
from automation.d428.fields import draw

d = Path("output")
name = os.environ["STUDY"]
pd.DataFrame(metrics(name, d)).to_csv(d / "metrics.csv", index=False)
draw(name, d, d)
