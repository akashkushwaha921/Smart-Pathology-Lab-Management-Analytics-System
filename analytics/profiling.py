import pandas as pd


def summary(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
      "Column": frame.columns.astype(str),
      "Type": [str(t) for t in frame.dtypes],
      "Non-null": [int(frame[c].notna().sum()) for c in frame.columns],
      "Missing": [int(frame[c].isna().sum()) for c in frame.columns],
      "Distinct": [int(frame[c].nunique(dropna=True)) for c in frame.columns],
    })
