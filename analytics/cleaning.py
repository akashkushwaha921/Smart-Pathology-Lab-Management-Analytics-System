from __future__ import annotations
import pandas as pd
import numpy as np


def profile_dataframe(df: pd.DataFrame) -> dict:
    issues=[]
    for col in df.columns:
        missing=int(df[col].isna().sum())
        if missing:
            issues.append({"Issue":"Missing values","Column":str(col),"Count":missing,"Suggested action":"Review; fill or remove only when appropriate"})
    duplicates=int(df.duplicated().sum())
    if duplicates:
        issues.append({"Issue":"Duplicate rows","Column":"All columns","Count":duplicates,"Suggested action":"Review rows before removing duplicates"})
    for col in df.columns:
        name=str(col).lower()
        if "age" in name:
            numeric=pd.to_numeric(df[col],errors="coerce")
            type_errors=int((df[col].notna() & numeric.isna()).sum())
            if type_errors: issues.append({"Issue":"Incorrect data type","Column":str(col),"Count":type_errors,"Suggested action":"Review non-numeric age values"})
            invalid=int(((numeric<0)|(numeric>125)).sum())
            if invalid: issues.append({"Issue":"Invalid age","Column":str(col),"Count":invalid,"Suggested action":"Check values within 0–125"})
        if any(k in name for k in ("amount","price","revenue","paid","discount")):
            numeric=pd.to_numeric(df[col],errors="coerce")
            type_errors=int((df[col].notna() & numeric.isna()).sum())
            if type_errors: issues.append({"Issue":"Incorrect data type","Column":str(col),"Count":type_errors,"Suggested action":"Review non-numeric amount values"})
            invalid=int((numeric<0).sum())
            if invalid: issues.append({"Issue":"Negative amount","Column":str(col),"Count":invalid,"Suggested action":"Review non-negative amount values"})
        if any(k in name for k in ("date","time","dob","created")):
            parsed=pd.to_datetime(df[col],errors="coerce")
            invalid=int((df[col].notna() & parsed.isna()).sum())
            if invalid: issues.append({"Issue":"Unparseable date","Column":str(col),"Count":invalid,"Suggested action":"Standardize dates, for example YYYY-MM-DD"})
    return {"rows":len(df),"columns":len(df.columns),"duplicates":duplicates,"missing_cells":int(df.isna().sum().sum()),"issues":pd.DataFrame(issues,columns=["Issue","Column","Count","Suggested action"])}


def clean_dataframe(df: pd.DataFrame, drop_duplicates: bool=True, trim_text: bool=True, standardize_dates: bool=True) -> pd.DataFrame:
    out=df.copy()
    if trim_text:
        for col in out.select_dtypes(include=["object","string"]).columns:
            out[col]=out[col].map(lambda x: x.strip() if isinstance(x,str) else x)
            out[col]=out[col].replace({"":np.nan,"NA":np.nan,"N/A":np.nan,"null":np.nan,"None":np.nan})
    if standardize_dates:
        for col in out.columns:
            if any(k in str(col).lower() for k in ("date","time","dob","created")):
                parsed=pd.to_datetime(out[col],errors="coerce")
                if parsed.notna().any(): out[col]=parsed.dt.strftime("%Y-%m-%d %H:%M:%S").where(parsed.notna(),out[col])
    for col in out.columns:
        name=str(col).lower()
        if any(k in name for k in ("age","amount","price","revenue","paid","discount","quantity")):
            converted=pd.to_numeric(out[col],errors="coerce")
            if converted.notna().sum() >= max(1,int(out[col].notna().sum()*.5)):
                out[col]=converted
    if drop_duplicates:
        out=out.drop_duplicates().reset_index(drop=True)
    return out


def compare_profiles(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([
      {"Metric":"Rows","Before":len(before),"After":len(after),"Change":len(after)-len(before)},
      {"Metric":"Columns","Before":len(before.columns),"After":len(after.columns),"Change":len(after.columns)-len(before.columns)},
      {"Metric":"Duplicate rows","Before":int(before.duplicated().sum()),"After":int(after.duplicated().sum()),"Change":int(after.duplicated().sum())-int(before.duplicated().sum())},
      {"Metric":"Missing cells","Before":int(before.isna().sum().sum()),"After":int(after.isna().sum().sum()),"Change":int(after.isna().sum().sum())-int(before.isna().sum().sum())},
    ])
