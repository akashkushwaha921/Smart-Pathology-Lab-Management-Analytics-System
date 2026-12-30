import pandas as pd


def descriptive_statistics(frame: pd.DataFrame) -> pd.DataFrame:
    numeric=frame.select_dtypes(include="number")
    if numeric.empty:
        return pd.DataFrame(columns=["count","mean","median","mode","std","min","max"])
    desc=numeric.describe().T
    desc["median"]=numeric.median(numeric_only=True)
    desc["mode"]=numeric.mode(dropna=True).iloc[0] if not numeric.mode(dropna=True).empty else None
    return desc[["count","mean","median","mode","std","min","max"]]


def frequency_table(series: pd.Series, limit: int=15) -> pd.DataFrame:
    return series.fillna("Unknown").astype(str).value_counts().head(limit).rename_axis("Category").reset_index(name="Count")
