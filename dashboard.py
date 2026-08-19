import os
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from tracker.core import CONFIG_PATH, load_config
from tracker.excel_writer import ExcelWriter

st.set_page_config(page_title="Time Tracker Dashboard", layout="wide")


def resolve_excel_path(config):
    excel_path = config["excel_path"]
    if not os.path.isabs(excel_path):
        excel_path = os.path.join(os.path.dirname(CONFIG_PATH), excel_path)
    return excel_path


def pending_path(excel_path):
    base, _ = os.path.splitext(excel_path)
    return base + "_pending.csv"


def load_full_df(excel_path):
    if not os.path.exists(excel_path):
        return pd.DataFrame(columns=["Date", "Start Time", "End Time", "Duration (min)",
                                      "Application", "Window Title", "Category", "Billable"])
    df = pd.read_excel(excel_path, sheet_name="Activity Log")
    df["Date"] = pd.to_datetime(df["Date"]).dt.date
    df["Billable"] = df["Billable"].astype(str).str.strip().str.lower() == "yes"
    df = df.reset_index(drop=True)
    df.insert(0, "_id", df.index)
    return df


def fmt_hours(minutes: float) -> str:
    total = int(round(minutes))
    h, m = divmod(total, 60)
    return f"{h}h {m}m"


def main():
    st.title("Time Tracker Dashboard")

    config = load_config()
    excel_path = resolve_excel_path(config)

    if st.button("Refresh"):
        st.rerun()

    pend = pending_path(excel_path)
    if os.path.exists(pend):
        st.warning(
            "The activity log was locked (probably open in Excel) and some sessions are "
            "queued in a pending file. Close Excel and they'll be merged in automatically."
        )

    full_df = load_full_df(excel_path)

    if full_df.empty:
        st.info("No activity logged yet. Make sure the tracker (main.py) is running.")
        return

    # ---- filters ----
    min_date, max_date = full_df["Date"].min(), full_df["Date"].max()
    with st.sidebar:
        st.header("Filters")
        default_start = max(min_date, date.today())
        date_range = st.date_input(
            "Date range", value=(default_start, max_date), min_value=min_date, max_value=max_date
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_d, end_d = date_range
        else:
            start_d = end_d = date_range

        all_categories = sorted(full_df["Category"].unique().tolist())
        picked_categories = st.multiselect("Categories", all_categories, default=all_categories)

    mask = (full_df["Date"] >= start_d) & (full_df["Date"] <= end_d) & (full_df["Category"].isin(picked_categories))
    view_df = full_df[mask].copy()

    # ---- KPIs ----
    total_min = view_df["Duration (min)"].sum()
    billable_min = view_df.loc[view_df["Billable"], "Duration (min)"].sum()
    non_billable_min = total_min - billable_min

    c1, c2, c3 = st.columns(3)
    c1.metric("Total tracked", fmt_hours(total_min))
    c2.metric("Billable", fmt_hours(billable_min))
    c3.metric("Non-billable", fmt_hours(non_billable_min))

    # ---- category breakdown (billable only) ----
    st.subheader("Billable time by category")
    if not view_df.empty:
        breakdown = (
            view_df[view_df["Billable"]]
            .groupby("Category")["Duration (min)"]
            .sum()
            .sort_values(ascending=False)
        )
        if not breakdown.empty:
            st.bar_chart(breakdown)
        else:
            st.caption("Nothing marked billable in this range yet.")

    # ---- editable session log ----
    st.subheader("Sessions")
    st.caption("Uncheck Billable for personal time. Check Delete to remove a row entirely, then click Save.")

    view_df["Delete"] = False
    edited = st.data_editor(
        view_df,
        column_order=["Date", "Start Time", "End Time", "Duration (min)", "Application",
                       "Window Title", "Category", "Billable", "Delete"],
        column_config={
            "Date": st.column_config.DateColumn(disabled=True),
            "Start Time": st.column_config.TextColumn(disabled=True),
            "End Time": st.column_config.TextColumn(disabled=True),
            "Duration (min)": st.column_config.NumberColumn(disabled=True, format="%.2f"),
            "Application": st.column_config.TextColumn(disabled=True),
            "Window Title": st.column_config.TextColumn(disabled=True, width="large"),
            "Category": st.column_config.TextColumn(disabled=True),
            "Billable": st.column_config.CheckboxColumn(),
            "Delete": st.column_config.CheckboxColumn(),
        },
        hide_index=True,
        width="stretch",
        key="session_editor",
    )

    if st.button("Save changes", type="primary"):
        updates = edited.set_index("_id")
        keep_ids = updates.index[~updates["Delete"]]
        billable_by_id = updates["Billable"].to_dict()

        mask_keep = (~full_df["_id"].isin(updates.index)) | full_df["_id"].isin(keep_ids)
        merged = full_df[mask_keep].copy()
        merged["Billable"] = merged.apply(
            lambda r: billable_by_id.get(r["_id"], r["Billable"]), axis=1
        )

        rows = [
            [
                r["Date"].strftime("%Y-%m-%d"),
                r["Start Time"],
                r["End Time"],
                r["Duration (min)"],
                r["Application"],
                r["Window Title"],
                r["Category"],
                "Yes" if r["Billable"] else "No",
            ]
            for _, r in merged.iterrows()
        ]

        try:
            ExcelWriter(excel_path).overwrite_all(rows)
            st.success(f"Saved. {len(full_df) - len(merged)} row(s) removed.")
            st.rerun()
        except PermissionError:
            st.error("activity_log.xlsx is open in Excel — close it and click Save again.")


if __name__ == "__main__":
    main()
