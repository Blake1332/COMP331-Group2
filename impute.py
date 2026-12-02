import pandas as pd
from utils import parse_flags, bad_fields

"""
Data Info:
    Row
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

    Return
        Description: Dict 
        Type: dict[str, float | None]
        Structure: Key is the field name, value is the imputed value.

"""

def was_bad( past, field ):
    return field in bad_fields( past )

def is_usable( row, field, positive=False ):
    value = row.get( field )

    if pd.isna( value ) or was_bad( row, field ):
        return False

    if positive and value <= 0:
        return False

    return True

def last_usable( history, symbol, field, positive=False ):
    for past in reversed( history.get( symbol, [] ) ):
        if is_usable( past, field, positive ):
            return float( past[field] )

    return None

def usable_values( rows, field ):
    return [
        float( past[field] )
        for past in rows
        if is_usable( past, field )
    ]


def impute_locf( row, currentDate, history, today, affected ) -> dict:
    result = {}

    # Iterate back to last non-error value
    for field in affected:
        result[field] = last_usable( history, row["symbol"], field )

    return result


def impute_mean(row, currentDate, history, today, affected) -> dict:
    result = {}

    #last 10 previous records for the stock.
    previous = history[row["symbol"]][-10:]

    # mean
    for field in affected:
        values = usable_values( previous, field )

        # Use the average, if no previous values exist use none
        if len(values) > 0:
            result[field] = sum(values) / len(values)
        else:
            result[field] = None

    return result


def impute_median( row, currentDate, history, today, affected ) -> dict:
    result = {}
    previous = history[ row["symbol"] ][-10:]

    # last 10 previous records.
    for field in affected:
        values = usable_values( previous, field )

        if len( values ) > 0:
            result[field] = float( pd.Series( values ).median() )
        else:
            result[field] = None

    return result


def impute_interpolate( row, currentDate, history, today, affected ) -> dict: 
    result = {}

    # estimate
    for field in affected:
        previous = last_usable( history, row["symbol"], field )
        next_value = None

        #today's value if one is available. 
        if field in today and pd.notna( today[field] ): # TODO: Fix this, today is all stocks, so it needs a ticker symbol
            next_value = float( today[field] )

        # try our best to average values if we can
        if previous is not None and next_value is not None:
            result[field] = ( previous + next_value ) / 2
        elif previous is not None:
            result[field] = previous
        elif next_value is not None:
            result[field] = next_value
        else:
            result[field] = None

    return result

def impute_linear_regression(row, currentDate, history, today, affected) -> dict:
    """Estimate flagged price fields using a multiple linear regression.

    For each target field, train on prior valid rows for this ticker. The other
    available price fields are predictors. Rows with missing or flagged target
    or predictor values are excluded from training.
    """
    result = {}
    price_fields = ["open", "dayHigh", "dayLow", "currentPrice"]
    past_rows = history.get(row.get("symbol"), [])

    for target in affected:
        predictors = [field for field in price_fields if field != target]
        usable_predictors = []
        for field in predictors:
            if is_usable( row, field ):
                usable_predictors.append(field)

        # Regression needs a usable target and at least one predictor today.
        if not usable_predictors:
            result[target] = None
            continue

        training_x, training_y = [], []
        for past in past_rows:
            if not is_usable( past, target ):
                continue

            values = []
            complete = True
            for field in usable_predictors:
                if not is_usable( past, field ):
                    complete = False
                    break
                values.append( float( past[field] ) )

            if complete:
                training_x.append(values)
                training_y.append( float( past[target] ) )

        # Require enough historical observations to fit a stable small model.
        if len(training_y) < max(8, len(usable_predictors) + 2):
            result[target] = None
            continue

        try:
            import numpy as np
            x = np.asarray(training_x, dtype=float)
            y = np.asarray(training_y, dtype=float)
            # Add an intercept column; least squares also handles correlated
            # predictors without requiring an extra dependency such as sklearn.
            design = np.column_stack((np.ones(len(x)), x))
            coefficients, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
            current_x = np.asarray([float(row[field]) for field in usable_predictors])
            prediction = float(coefficients[0] + np.dot(coefficients[1:], current_x))
            result[target] = prediction if np.isfinite(prediction) else None
        except (ValueError, TypeError, FloatingPointError):
            result[target] = None

    return result


def impute_cheater( row, currentDate, history, today, affected ) -> dict:
    # Replace each flagged/affected field with the original value saved before injection. He is a cheater and knows the past and future ig
    result = {}

    for field in affected:
        original = row.get( f"og_{field}" )

        if pd.notna( original ):
            result[field] = float( original )
        else:
            result[field] = None

    return result


def impute_sector( row, currentDate, history, today, affected ) -> dict:
    # Apply the median percent change of the other stocks in this sector.
    result = {}
    sector = row.get( "sector" )

    for field in affected:
        base = last_usable( history, row.get( "symbol" ), field, positive=True )
        changes = []

        for other in today.values():
            if other is row or pd.isna( sector ) or other.get( "sector" ) != sector:
                continue

            if not is_usable( other, field, positive=True ):
                continue

            other_base = last_usable( history, other.get( "symbol" ), field, positive=True )

            if other_base is None:
                continue

            changes.append( float( other[field] ) / other_base - 1 )

        if base is None or len( changes ) == 0:
            result[field] = None
        else:
            result[field] = base * ( 1 + float( pd.Series( changes ).median() ) )

    return result


IMPUTORS = {
    "locf": impute_locf,
    "mean": impute_mean,
    "median": impute_median,
    "interpolate": impute_interpolate,
    "linear_regression": impute_linear_regression,
    "sector_avg": impute_sector,
    "cheater": impute_cheater,
}