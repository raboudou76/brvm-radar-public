"""Format numbers for the French Streamlit interface."""
from decimal import Decimal
from math import isfinite
from numbers import Real

import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype, is_scalar
import streamlit as st

SEPARATORS = str.maketrans({",": "\u202f", ".": ","})


def format_number(value, spec=",.2f"):
    return format(value, spec).translate(SEPARATORS)


def display_number(value):
    if is_scalar(value) and pd.isna(value):
        return "—"
    if isinstance(value, (Real, Decimal)) and not isinstance(value, bool):
        if not isfinite(value):
            return "—"
        if value == int(value):
            return format_number(int(value), ",")
        return format_number(Decimal(str(value)), ",f").rstrip("0").rstrip(",")
    return value


def dataframe(data, **kwargs):
    if isinstance(data, pd.DataFrame) and not data.empty and data.columns.is_unique:
        formats = {}
        for column in data.columns:
            name = str(column).casefold().strip()
            if name in {"année", "exercice", "fiscal_year", "date"} or name.startswith(("page", "id_", "code")):
                continue
            series = data[column]
            numeric = is_numeric_dtype(series) and not is_bool_dtype(series)
            if numeric or series.dropna().map(lambda value: isinstance(value, Decimal)).any():
                formats[column] = display_number
        if formats:
            data = data.style.format(formats)
    return st.dataframe(data, **kwargs)
