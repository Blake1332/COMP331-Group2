# COMP331 Data Quality - Group 2

## Setup

### Automatic

Python must be installed before running the setup script.

Run `setup.ps1` from the project directiory. The script will:

1. Create a Python virtual enviroment.
2. Install the required packaged.
3. Prepare the enviroment to run the package.

### Manual

If you prefer to install dependencies manually, install the following packages:

* pandas
* pyarrow
* yfinance

## Adding Methods

This section describes the function signatures, parameters, and return values expected when adding new methods to the project.

### Errors

```Python
def error_outlier( row, fields, factor=None ):
```

| Parameter | Type | Description |
| --- | --- | --- |
| `row` | `dict` | A single stock's data for the day. Keys are column names and values are column values. Uses the structure defined by `COLUMNS` in `vars.py`. |
| `fields` | `list` | List of fields to inject errors into. |
| `factor` | `float` or `None` | Overrides the error factor for certain methods. Used by burst errors. |

### Detectors

```Python
def detect_zero( row, currentDate, history, today ):
```

| Parameter | Type | Description |
| --- | --- | --- |
| `row` | `dict` | A single stock's data for the day. Keys are column names and values are column values. Uses the structure defined by `COLUMNS` in `vars.py`. |
| `currentDate` | `datetime.date` | Date currently being processed. |
| `history` | `dict[str, list[dict]]` | Historical data for all symbols. Keys are ticker symbols and values are lists of previously collected records. |
| `today` | `dict[str, dict]` | Records for all symbols downloaded on the current day. Keys are ticker symbols and values are their corresponding records. |

Return value:

* `list[str]`: Name of each field that was flagged by the detector

### Imputor

```Python
def impute_locf( row, currentDate, history, today, affected ) -> dict:
```

row
    Description: A single stock's data for the day.
    Type: dict
    Structure: Key is the column name, value is the column value.
    Fields: COLUMNS from vars.py

currentDate
    Description: Date currently being processed.
    Type: datetime.date

history
    Description: Past data for for all symbols.
    Type: dict[str, list[dict]]
    Structure: Key is the ticker symbol, and the value is all the row dicts collected.
    Fields: COLUMNS from vars.py

today
    Description: A record for each symbol downloaded on the day.
    Type: dict[str, dict]
    Structure: Key is the stock ticker, value is the row (for "today") for that stock.
    Fields: COLUMNS from vars.py

Return value:

* `dict[str, float | None]`: Dictionary containing imputed values. Key is the field name, value is the imputed value.
