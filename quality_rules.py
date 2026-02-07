import pandera as pa
from pandera.typing import Series

# Define what a 'Perfect Order' must look like
order_schema = pa.DataFrameSchema({
    "customer_name": pa.Column(str, checks=pa.Check.str_length(min_value=1)),
    "email": pa.Column(str, checks=pa.Check.str_contains("@"), nullable=False),
    "total_price": pa.Column(float, checks=pa.Check.greater_than_or_equal_to(0)),
    "status": pa.Column(str, checks=pa.Check.isin(['completed', 'pending', 'shipped']))
})