import pandas as pd
from pathlib import Path



def inladen_HW_data(bestandspad: Path) -> pd.DataFrame:
    df = pd.read_csv(bestandspad)

    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values("time").set_index("time")

    return df
