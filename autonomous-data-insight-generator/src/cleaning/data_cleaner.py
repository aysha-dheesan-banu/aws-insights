"""
Data Cleaning Engine — PySpark-based cleaning for the Glue job.
Steps: normalize columns → drop duplicates → handle nulls → validate numerics.
"""
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType
import re
import logging

logger = logging.getLogger(__name__)


def normalize_column_names(df: DataFrame) -> DataFrame:
    """Lowercase, strip spaces, replace special chars with underscore."""
    renamed = {c: re.sub(r"[^a-z0-9]+", "_", c.strip().lower()) for c in df.columns}
    for old, new in renamed.items():
        if old != new:
            df = df.withColumnRenamed(old, new)
    return df


def drop_duplicates(df: DataFrame) -> DataFrame:
    before = df.count()
    df = df.dropDuplicates()
    logger.info("Duplicates removed: %d → %d rows", before, df.count())
    return df


def handle_missing_values(df: DataFrame) -> DataFrame:
    numeric_cols = [f.name for f in df.schema.fields if str(f.dataType) in ("DoubleType", "LongType", "IntegerType")]
    string_cols  = [f.name for f in df.schema.fields if str(f.dataType) == "StringType"]

    fill_map = {c: 0.0 for c in numeric_cols}
    fill_map.update({c: "Unknown" for c in string_cols})
    return df.fillna(fill_map)


def validate_numeric_fields(df: DataFrame, cols: list[str]) -> DataFrame:
    """Cast to double and replace non-positive values with null, then fill 0."""
    for col in cols:
        if col in df.columns:
            df = df.withColumn(col, F.col(col).cast(DoubleType()))
            df = df.withColumn(col, F.when(F.col(col) > 0, F.col(col)).otherwise(None))
    return df.fillna({c: 0.0 for c in cols})


def add_processing_metadata(df: DataFrame) -> DataFrame:
    return df.withColumn("processed_at", F.current_timestamp()) \
             .withColumn("processing_date", F.current_date())


def clean(df: DataFrame, numeric_cols: list[str] | None = None) -> DataFrame:
    numeric_cols = numeric_cols or ["revenue", "units_sold", "unit_price"]
    df = normalize_column_names(df)
    df = drop_duplicates(df)
    df = handle_missing_values(df)
    df = validate_numeric_fields(df, numeric_cols)
    df = add_processing_metadata(df)
    logger.info("Cleaning complete. Final row count: %d", df.count())
    return df
