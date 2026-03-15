"""
Unit tests for the data cleaning and insight engine modules.
Run with: pytest tests/ -v
"""
import pytest
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType

from src.cleaning.data_cleaner import (
    normalize_column_names, drop_duplicates,
    handle_missing_values, validate_numeric_fields
)
from src.insights.narrator import narrate


@pytest.fixture(scope="session")
def spark():
    return (SparkSession.builder
            .appName("test")
            .master("local[1]")
            .getOrCreate())


@pytest.fixture
def sample_df(spark):
    schema = StructType([
        StructField("Sale ID",    StringType(),  True),
        StructField("sale_date",  StringType(),  True),
        StructField("product",    StringType(),  True),
        StructField("region",     StringType(),  True),
        StructField("units_sold", IntegerType(), True),
        StructField("unit_price", DoubleType(),  True),
        StructField("revenue",    DoubleType(),  True),
    ])
    data = [
        ("S001", "2024-01-10", "Laptop", "North", 5,  999.0, 4995.0),
        ("S002", "2024-01-11", "Phone",  None,    3,  499.0, 1497.0),
        ("S001", "2024-01-10", "Laptop", "North", 5,  999.0, 4995.0),  # duplicate
        ("S003", "2024-01-12", "Tablet", "South", -1, 299.0, -299.0),  # invalid
    ]
    return spark.createDataFrame(data, schema)


class TestCleaner:
    def test_normalize_columns(self, sample_df):
        df = normalize_column_names(sample_df)
        assert "sale_id" in df.columns
        assert "Sale ID" not in df.columns

    def test_drop_duplicates(self, sample_df):
        df = drop_duplicates(sample_df)
        assert df.count() == 3

    def test_handle_missing(self, sample_df):
        df = handle_missing_values(sample_df)
        assert df.filter(df.region.isNull()).count() == 0

    def test_validate_numerics(self, sample_df):
        df = validate_numeric_fields(sample_df, ["revenue", "units_sold"])
        # negative revenue should become 0
        assert df.filter(df.revenue < 0).count() == 0


class TestNarrator:
    def test_narrate_returns_sentences(self):
        mock_insights = {
            "summary": {"total_records": 1000, "total_revenue": 500000.0,
                        "unique_products": 8, "unique_regions": 5},
            "sales_growth": {"growth_pct": 25.0, "current_month": 3,
                             "previous_month": 2, "current_revenue": 125000.0,
                             "previous_revenue": 100000.0},
            "top_products": [{"product": "Laptop", "revenue": 120000.0, "units": 200}],
            "region_trends": [{"region": "South", "week": 10,
                               "revenue": 50000.0, "pct_change": 25.0}],
            "anomalies": [{"sale_id": "S999", "date": "2024-03-01",
                           "product": "Laptop", "region": "North", "revenue": 99999.0}],
        }
        sentences = narrate(mock_insights)
        assert len(sentences) >= 4
        assert any("25.0%" in s for s in sentences)
        assert any("Laptop" in s for s in sentences)
        assert any("South" in s for s in sentences)
        assert any("anomal" in s.lower() for s in sentences)
