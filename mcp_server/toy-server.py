from pathlib import Path
import pandas as pd
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel
from mcp.server.mcpserver.exceptions import ToolError




mcp=MCPServer("windsor-toy")
csv_path = Path(__file__).resolve().parent.parent / "toy-data.csv"
df = pd.read_csv(csv_path)

class FilterResult(BaseModel):
    rows: list[dict]
    count: int
    message: str


@mcp.tool()
def get_schema()-> dict[str,str]:
    """Returns a dictionary of each column name mapped to its pandas data type.
        Call this before filter_data, so you use the exact column name (names are case-sensitive).
        Types look like 'int64' or 'object'. Dates are stored as text, not as dates."""
    return df.dtypes.astype(str).to_dict()


@mcp.tool(
        title="Count rows",
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            openWorldHint=False,
        )
)
def get_row_count() -> int:
    """Returns the total number of rows currently loaded in the dataset."""
    return len(df)


@mcp.tool()
def filter_data(column: str, value: str, limit: int = 10) -> FilterResult:
    """
    Filters the dataset to rows where the specified column matches the given value.

    column: The name of the column to filter on. Must be one of the dataset's column names.
    value: The exact value to search for within the specified column.
    limit: The maximum number of records to return (defaults to 10).
    """
    if column not in df.columns:
        raise ToolError(f"Invalid column '{column}'. Valid columns are: {list(df.columns)}")
        
    row_filter = df[column].astype(str) == value
    filtered_df = df[row_filter]

    count = len(filtered_df)
    rows=filtered_df.head(limit).fillna("").to_dict(orient="records")

    if count==0:
        message=f"No records found where {column} equals '{value}'."
    else:
        message=f"Found {count} records where {column} equals '{value}'. Returning up to {limit} records."
    return FilterResult(rows=rows, count=count, message=message)


@mcp.resource("windsor://about")
def get_data() :
    """Returns the entire dataset as a list of dictionaries."""
    return "data set is about complaints in windsor"

@mcp.resource("windsor://ward/{ward}")
def ward_summary(ward: str)->str:
    """Returns a summary of complaints for a specific ward."""
    ward="WARD "+ward
    ward_df = df[df['Ward'].astype(str) == ward]
    count=len(ward_df)
    return f"Ward {ward} has {count} complaints."

@mcp.prompt()
def analyze_ward(ward: str) -> str:
    """Analyze service requests for one ward."""
    return (
        f"1. Call the get_schema tool to get the column names. "
        f"2. Call the filter_data tool with column='Ward' and value='WARD {ward}'. "
        f"3. Summarize the results in bullet points."
    )

if __name__ == "__main__":
    mcp.run()

