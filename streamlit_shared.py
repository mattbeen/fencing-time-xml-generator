"""Shared Streamlit helpers for individual and team converter pages."""

from __future__ import annotations

import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

import fencing_time_convert as individual_converter
from fencing_time_utils import build_zip_file_name

PREVIEW_PAGE_SIZE = 10
TODAY = date.today()
YEAR_OPTIONS = list(range(2000, TODAY.year + 11))
SAMPLE_TEAM_CSV = Path(__file__).resolve().parent / "resources" / "team_list_sample.csv"
SAMPLE_INDIVIDUAL_CSV = Path(__file__).resolve().parent / "resources" / "individual_list_sample.csv"


@dataclass
class MetadataFormResult:
    year: str
    competition_date: date
    xml_file_date: date | None
    arme: str
    categorie: str
    championnat: str
    continent: str
    domaine: str
    federation: str
    lieu: str


def init_page_state(prefix: str) -> None:
    defaults = {
        f"{prefix}_zip_data": None,
        f"{prefix}_created_events": [],
        f"{prefix}_preview_page": 1,
        f"{prefix}_df": None,
        f"{prefix}_uploaded_file_id": None,
        f"{prefix}_validation_errors": None,
        f"{prefix}_validation_error_message": None,
        f"{prefix}_processing_error": None,
        f"{prefix}_zip_file_name": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def clear_validation_errors(prefix: str) -> None:
    st.session_state[f"{prefix}_validation_errors"] = None
    st.session_state[f"{prefix}_validation_error_message"] = None
    st.session_state[f"{prefix}_processing_error"] = None


def reset_download_state(prefix: str) -> None:
    st.session_state[f"{prefix}_zip_data"] = None
    st.session_state[f"{prefix}_created_events"] = []
    st.session_state[f"{prefix}_zip_file_name"] = None


def reset_upload_state(prefix: str) -> None:
    reset_download_state(prefix)
    clear_validation_errors(prefix)
    st.session_state[f"{prefix}_preview_page"] = 1
    st.session_state[f"{prefix}_df"] = None
    st.session_state[f"{prefix}_uploaded_file_id"] = None


def sync_page_edits(prefix: str, edited_page: pd.DataFrame, data_columns: list[str]) -> None:
    for _, row in edited_page.iterrows():
        data_idx = int(row["row"]) - 1
        for column in data_columns:
            st.session_state[f"{prefix}_df"].at[data_idx, column] = row[column]


def render_metadata_form(
    *,
    include_xml_file_date: bool = True,
    include_advanced_fields: bool = True,
    default_categorie: str = "C",
) -> MetadataFormResult:
    st.subheader("Competition metadata")
    if include_xml_file_date:
        meta_col1, meta_col2, meta_col3 = st.columns(3)
    else:
        meta_col1, meta_col2 = st.columns(2)
        meta_col3 = None

    with meta_col1:
        year = st.selectbox(
            "Competition year (Annee)",
            options=YEAR_OPTIONS,
            index=YEAR_OPTIONS.index(TODAY.year),
            format_func=str,
        )
    with meta_col2:
        competition_date = st.date_input(
            "Competition date",
            value=TODAY,
            format="DD/MM/YYYY",
        )

    xml_file_date = None
    if include_xml_file_date and meta_col3 is not None:
        with meta_col3:
            xml_file_date = st.date_input(
                "XML file date",
                value=TODAY,
                format="DD/MM/YYYY",
            )

    continent = "as"
    domaine = "Z"
    federation = "HKG"
    if include_advanced_fields:
        with st.expander("Advanced XML header fields"):
            adv_col1, adv_col2, adv_col3 = st.columns(3)
            with adv_col1:
                arme = st.text_input("Weapon (Arme)", value="F")
                categorie = st.text_input("Category (Categorie)", value=default_categorie)
                championnat = st.text_input("Championship code (Championnat)", value="HKG")
            with adv_col2:
                continent = st.text_input("Continent", value="as")
                domaine = st.text_input("Domain (Domaine)", value="Z")
                federation = st.text_input("Federation", value="HKG")
            with adv_col3:
                lieu = st.text_input("Location (Lieu)", value="Hong Kong")
    else:
        adv_col1, adv_col2 = st.columns(2)
        with adv_col1:
            arme = st.text_input("Weapon (Arme)", value="F")
            categorie = st.text_input("Category (Categorie)", value=default_categorie)
        with adv_col2:
            championnat = st.text_input("Championship code (Championnat)", value="HKG")
            lieu = st.text_input("Location (Lieu)", value="Hong Kong")

    return MetadataFormResult(
        year=str(year),
        competition_date=competition_date,
        xml_file_date=xml_file_date,
        arme=arme,
        categorie=categorie,
        championnat=championnat,
        continent=continent,
        domaine=domaine,
        federation=federation,
        lieu=lieu,
    )


def render_upload_preview(
    prefix: str,
    *,
    upload_title: str,
    required_columns_caption: str,
    sample_csv_path: Path | None = None,
    normalize_df: Callable[[pd.DataFrame], pd.DataFrame] | None = None,
) -> bool:
    st.subheader(upload_title)
    st.caption(required_columns_caption)
    if sample_csv_path is not None and sample_csv_path.exists():
        st.download_button(
            label="Download sample CSV",
            data=sample_csv_path.read_bytes(),
            file_name=sample_csv_path.name,
            mime="text/csv",
        )

    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        label_visibility="collapsed",
        on_change=lambda: reset_upload_state(prefix),
        key=f"{prefix}_uploader",
    )

    if uploaded_file is None:
        return False

    file_id = f"{uploaded_file.name}:{uploaded_file.size}"
    if st.session_state[f"{prefix}_uploaded_file_id"] != file_id:
        loaded_df = pd.read_csv(uploaded_file)
        if normalize_df is not None:
            loaded_df = normalize_df(loaded_df)
        st.session_state[f"{prefix}_df"] = loaded_df
        st.session_state[f"{prefix}_uploaded_file_id"] = file_id
        st.session_state[f"{prefix}_preview_page"] = 1
        reset_download_state(prefix)
        clear_validation_errors(prefix)

    working_df = st.session_state[f"{prefix}_df"]
    total_rows = len(working_df)
    total_pages = max(1, (total_rows + PREVIEW_PAGE_SIZE - 1) // PREVIEW_PAGE_SIZE)
    st.session_state[f"{prefix}_preview_page"] = min(
        st.session_state[f"{prefix}_preview_page"],
        total_pages,
    )

    st.subheader("Uploaded file preview")
    st.caption("Edit cells directly in the table. Changes are kept when you change pages or generate XML.")
    start = (st.session_state[f"{prefix}_preview_page"] - 1) * PREVIEW_PAGE_SIZE
    end = start + PREVIEW_PAGE_SIZE
    page_view = working_df.iloc[start:end].copy()
    page_view.insert(0, "row", range(start + 1, start + len(page_view) + 1))

    edited_page = st.data_editor(
        page_view,
        hide_index=True,
        disabled=["row"],
        use_container_width=True,
        key=f"{prefix}_preview_editor_page_{st.session_state[f'{prefix}_preview_page']}",
    )
    sync_page_edits(prefix, edited_page, working_df.columns.tolist())

    prev_col, info_col, next_col = st.columns([1, 2, 1])
    with prev_col:
        if st.button(
            "Previous",
            key=f"{prefix}_preview_prev",
            disabled=st.session_state[f"{prefix}_preview_page"] <= 1,
        ):
            st.session_state[f"{prefix}_preview_page"] -= 1
            st.rerun()
    with info_col:
        st.caption(
            f"Page {st.session_state[f'{prefix}_preview_page']} of {total_pages} "
            f"(rows {start + 1}-{min(end, total_rows)} of {total_rows})"
        )
    with next_col:
        if st.button(
            "Next",
            key=f"{prefix}_preview_next",
            disabled=st.session_state[f"{prefix}_preview_page"] >= total_pages,
        ):
            st.session_state[f"{prefix}_preview_page"] += 1
            st.rerun()

    return True


def render_validation_errors(prefix: str, display_columns: list[str]) -> None:
    if st.session_state[f"{prefix}_processing_error"]:
        st.error(st.session_state[f"{prefix}_processing_error"])

    validation_errors = st.session_state[f"{prefix}_validation_errors"]
    if validation_errors is not None and not validation_errors.empty:
        st.subheader("Validation errors")
        st.error(st.session_state[f"{prefix}_validation_error_message"])
        columns = [column for column in display_columns if column in validation_errors.columns]
        st.dataframe(validation_errors[columns], use_container_width=True)
        with st.expander("Show full error rows"):
            st.dataframe(validation_errors, use_container_width=True)


def render_download(prefix: str) -> None:
    if not st.session_state[f"{prefix}_zip_data"]:
        return

    st.divider()
    st.subheader("Download")
    st.download_button(
        label="Download all XML files (.zip)",
        data=st.session_state[f"{prefix}_zip_data"],
        file_name=st.session_state[f"{prefix}_zip_file_name"] or "fencing_time_events.zip",
        mime="application/zip",
        type="primary",
        key=f"{prefix}_download_zip",
    )
    st.caption(
        "ZIP contains: "
        + ", ".join(
            f"{event_id}.xml" for event_id in st.session_state[f"{prefix}_created_events"]
        )
    )


def run_generation(
    prefix: str,
    *,
    has_upload: bool,
    competition_date: date,
    zip_kind: str,
    process_rows: Callable[[pd.DataFrame], tuple[pd.DataFrame, pd.DataFrame]],
    write_event_xml: Callable[[str, pd.DataFrame, Path], None],
    competitor_label: str,
) -> None:
    generate = st.button("Generate XML files", type="primary", disabled=not has_upload, key=f"{prefix}_generate")

    if not generate:
        return

    reset_download_state(prefix)
    clear_validation_errors(prefix)

    if st.session_state[f"{prefix}_df"] is None:
        st.session_state[f"{prefix}_processing_error"] = "Please upload a CSV file before generating."
        return

    df = st.session_state[f"{prefix}_df"].copy()

    with st.status("Processing competitor list...", expanded=True) as status:
        st.write("Validating and transforming rows...")
        try:
            success_df, error_df = process_rows(df)
        except ValueError as exc:
            status.update(label="Processing failed", state="error")
            st.session_state[f"{prefix}_processing_error"] = str(exc)
            return

        if not error_df.empty:
            status.update(label="Validation failed", state="error")
            st.session_state[f"{prefix}_validation_errors"] = error_df
            st.session_state[f"{prefix}_validation_error_message"] = (
                f"{len(error_df)} row(s) failed validation. "
                "Fix the records in the preview table and click Generate again."
            )
            return

        event_ids = success_df["event"].dropna().unique().tolist()
        total_events = len(event_ids)
        progress = st.progress(0.0, text="Preparing event XML files...")
        created_events: list[str] = []

        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)

            for index, event_id in enumerate(event_ids, start=1):
                event_df = success_df.loc[success_df["event"] == event_id]
                write_event_xml(str(event_id), event_df, output_dir)
                created_events.append(str(event_id))
                progress.progress(
                    index / total_events,
                    text=f"Created {event_id}.xml ({index}/{total_events})",
                )
                st.success(f"Created `{event_id}.xml` ({len(event_df)} {competitor_label}(s))")

            st.write("Compressing XML files...")
            zip_data = individual_converter.create_xml_zip(output_dir)

        progress.progress(1.0, text="All events processed")
        status.update(label="Processing complete", state="complete")
        st.session_state[f"{prefix}_zip_data"] = zip_data
        st.session_state[f"{prefix}_created_events"] = created_events
        st.session_state[f"{prefix}_zip_file_name"] = build_zip_file_name(
            competition_date,
            kind=zip_kind,
        )

        st.success(
            f"All {len(created_events)} event XML file(s) created: "
            + ", ".join(f"`{event_id}`" for event_id in created_events)
        )
