import pandas as pd
import math

df = pd.read_csv('Data.csv')
cols = list(df.columns)

# Header row
header = '<tr>' + ''.join(f'<th>{c}</th>' for c in cols) + '</tr>'
print("HEADER:" + header)

# First 10 data rows
for _, row in df.head(10).iterrows():
    cells = ''
    for v in row:
        if isinstance(v, float) and math.isnan(v):
            cells += '<td></td>'
        else:
            cells += f'<td>{v}</td>'
    print('ROW:<tr>' + cells + '</tr>')
