import pandas as pd
from analytics.cleaning import profile_dataframe,clean_dataframe,compare_profiles


def test_profiles_missing_and_duplicates():
    frame=pd.DataFrame({"name":["A","A"," "],"age":[25,-2,None],"created_at":["2026-01-01","bad","2026-02-01"]})
    profile=profile_dataframe(frame)
    assert profile["rows"]==3
    assert profile["duplicates"]==0
    assert profile["missing_cells"]==1
    assert not profile["issues"].empty


def test_cleaning_trims_deduplicates_and_standardizes_dates():
    frame=pd.DataFrame({"name":[" Alice ","Alice"],"amount":["12","12"],"created_at":["2026/01/02","2026/01/02"]})
    cleaned=clean_dataframe(frame)
    assert len(cleaned)==1
    assert cleaned.loc[0,"name"]=="Alice"
    assert cleaned.loc[0,"amount"]==12
    assert cleaned.loc[0,"created_at"].startswith("2026-01-02")
    comparison=compare_profiles(frame,cleaned)
    assert comparison.loc[0,"After"]==1
