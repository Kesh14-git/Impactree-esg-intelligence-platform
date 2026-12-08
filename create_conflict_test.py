
import pandas as pd

data = {
    "Metric": ["Total water consumption"],
    "Value": [130000],
    "Unit": ["kilolitres"],
    "Reporting Year": [2024],
    "Facility": ["Chennai Plant"]
}

df = pd.DataFrame(data)

df.to_excel("conflict_test.xlsx", index=False)

print("Conflict test document created successfully!")
