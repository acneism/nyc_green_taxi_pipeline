import re

from pyspark.sql import DataFrame

SEPARATORS = r"[\s\-]+"
ACRONYM_BOUNDARY = r"(.)([A-Z][a-z]+)"
CAMEL_BOUNDARY = r"([a-z0-9])([A-Z])"


def to_snake(name: str) -> str:
    s = re.sub(SEPARATORS, "_", name.strip())
    s = re.sub(ACRONYM_BOUNDARY, r"\1_\2", s)
    s = re.sub(CAMEL_BOUNDARY, r"\1_\2", s)
    return re.sub(r"_+", "_", s).lower()


def snake_case_columns(df: DataFrame) -> DataFrame:
    new_names = [to_snake(c) for c in df.columns]
    if len(set(new_names)) != len(new_names):
        raise ValueError(f"column name collisions after renaming: {new_names}")
    return df.toDF(*new_names)
