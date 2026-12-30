import io
import pandas as pd
import streamlit as st
from core.authentication import require_login
from core.ui import page_header
from analytics.cleaning import profile_dataframe,clean_dataframe,compare_profiles

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Data quality workbench","Profile an uploaded dataset, review proposed transformations, then export a cleaned copy.",user["role"])
upload=st.file_uploader("Upload CSV or Excel workbook",type=["csv","xlsx"],help="The source file is kept in this browser session and is not inserted into lab records here.")
if upload:
    try:
        if upload.name.lower().endswith(".csv"): frame=pd.read_csv(upload)
        else: frame=pd.read_excel(upload,engine="openpyxl")
        st.session_state["clean_source"]=frame
        st.session_state["clean_name"]=upload.name
        st.session_state.pop("clean_result",None)
    except Exception as exc: st.error(f"Could not read this file: {exc}")

frame=st.session_state.get("clean_source")
if frame is None:
    st.info("Upload a CSV or Excel file to begin. You can also profile a database export from the Excel Import / Export page.")
else:
    st.markdown(f"#### Source preview · `{st.session_state.get('clean_name','upload')}`")
    st.caption(f"{len(frame):,} rows · {len(frame.columns)} columns")
    st.dataframe(frame.head(100),width="stretch",hide_index=True)
    profile=profile_dataframe(frame)
    a,b,c,d=st.columns(4);a.metric("Rows",f"{profile['rows']:,}");b.metric("Columns",profile['columns']);c.metric("Missing cells",profile['missing_cells']);d.metric("Duplicate rows",profile['duplicates'])
    st.markdown("#### Detected data quality issues")
    st.dataframe(profile["issues"],width="stretch",hide_index=True)
    with st.expander("Review inferred data types",expanded=False):
        type_df=pd.DataFrame({"Column":frame.columns.astype(str),"Current type":[str(t) for t in frame.dtypes],"Non-null values":[int(frame[c].notna().sum()) for c in frame.columns],"Distinct values":[int(frame[c].nunique(dropna=True)) for c in frame.columns]})
        st.dataframe(type_df,width="stretch",hide_index=True)
    st.markdown("#### Choose proposed transformations")
    left,right=st.columns(2)
    with left:
        drop_dupes=st.checkbox("Remove exact duplicate rows",value=True)
        trim_text=st.checkbox("Trim whitespace / normalize common null text",value=True)
    with right:
        normalize_dates=st.checkbox("Standardize columns named date/time/dob to ISO format",value=True)
        drop_missing=st.checkbox("Drop rows with any missing values",value=False,help="This can discard valuable lab records. Review the preview and missing columns first; no values are imputed automatically.")
    if drop_missing and frame.isna().any().any(): st.warning("This action removes every row with at least one missing cell. Check the preview carefully before applying.")
    proposed=clean_dataframe(frame,drop_duplicates=drop_dupes,trim_text=trim_text,standardize_dates=normalize_dates)
    if drop_missing: proposed=proposed.dropna().reset_index(drop=True)
    st.markdown("#### Before / proposed result")
    st.dataframe(compare_profiles(frame,proposed),width="stretch",hide_index=True)
    with st.expander("Preview proposed cleaned data",expanded=True): st.dataframe(proposed.head(100),width="stretch",hide_index=True)
    if st.button("Apply these transformations to the session copy",type="primary"):
        st.session_state["clean_result"]=proposed.copy()
        st.success("The cleaned copy is ready. The uploaded source and lab database have not been overwritten.")
    result=st.session_state.get("clean_result")
    if result is not None:
        st.markdown("#### Export reviewed clean copy")
        st.download_button("⬇ Download cleaned CSV",result.to_csv(index=False).encode("utf-8-sig"),"pathoinsight_cleaned.csv","text/csv")
        out=io.BytesIO()
        with pd.ExcelWriter(out,engine="openpyxl") as writer: result.to_excel(writer,index=False,sheet_name="Cleaned data")
        st.download_button("⬇ Download cleaned Excel",out.getvalue(),"pathoinsight_cleaned.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.warning("Review every proposed change with the data owner. This tool never changes the operational database or guesses medical values.")
