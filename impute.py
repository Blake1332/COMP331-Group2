import pandas as pd
from utils import parse_flags

"""
Notes:
- Create a cheater method that just uses the original values?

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

def was_flagged(past, field):
    flags = parse_flags(past.get("flags"))

    for names in flags.values():
        if field in names:
            return True

    return False


def impute_locf( row, currentDate, history, today ) -> dict:
    affected = set()

    for fields in parse_flags( row["flags"]).values():
        affected.update( fields )

    result = {}

    # Iterate back to last non-error value
    for field in affected:
        for past in reversed( history[ row["symbol"] ] ):
            if pd.notna( past[field] ) and not was_flagged( past, field ):
                result[field] = float( past[field] )
                break
        else:
                result[field] = None
                
    return result


def impute_mean(row, currentDate, history, today) -> dict:
    # Find all fields that need to be replaced.
    affected = set()

    for fields in parse_flags(row["flags"]).values():
        affected.update(fields)

    result = {}

    #last 10 previous records for the stock.
    previous = history[row["symbol"]][-10:]

    # mean
    for field in affected:
        values = []

        # if missing dont use
        for past in previous:
            value = past[field]

            if pd.notna(value) and not was_flagged( past, field ):
                values.append( float( value ) )

        # Use the average, if no previous values exist use none
        if len(values) > 0:
            result[field] = sum(values) / len(values)
        else:
            result[field] = None

    return result


def impute_median( row, currentDate, history, today ) -> dict:
    affected = set()

    for fields in parse_flags( row["flags"] ).values():
        affected.update( fields )

    result = {}
    previous = history[ row["symbol"] ][-10:]

    # last 10 previous records.
    for field in affected:
        values = []

        # if missing dont use
        for past in previous:
            value = past[field]

            if pd.notna( value ) and not was_flagged( past, field ):
                values.append( float( value ) )

        if len( values ) > 0:
            result[field] = float( pd.Series( values ).median() )
        else:
            result[field] = None

    return result


def impute_interpolate( row, currentDate, history, today ) -> dict: 
    affected = set()

    for fields in parse_flags( row["flags"] ).values():
        affected.update( fields )

    result = {}

    # estimate
    for field in affected:
        previous = None
        next_value = None

        # last non-error value
        for past in reversed( history[ row["symbol"] ] ):
            if pd.notna( past[field] ) and not was_flagged( past, field ):
                previous = float( past[field] )
                break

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

def impute_linear_regression(row, currentDate, history, today) -> dict:
    """Estimate flagged price fields using a multiple linear regression.

    For each target field, train on prior valid rows for this ticker. The other
    available price fields are predictors. Rows with missing or flagged target
    or predictor values are excluded from training.
    """
    affected = set()
    for fields in parse_flags(row.get("flags")).values():
        affected.update(fields)

    result = {}
    price_fields = ["open", "dayHigh", "dayLow", "currentPrice"]
    past_rows = history.get(row.get("symbol"), [])

    for target in affected:
        predictors = [field for field in price_fields if field != target]
        usable_predictors = []
        for field in predictors:
            value = row.get(field)
            if pd.notna(value) and not was_flagged(row, field):
                usable_predictors.append(field)

        # Regression needs a usable target and at least one predictor today.
        if not usable_predictors:
            result[target] = None
            continue

        training_x, training_y = [], []
        for past in past_rows:
            target_value = past.get(target)
            if pd.isna(target_value) or was_flagged(past, target):
                continue

            values = []
            complete = True
            for field in usable_predictors:
                value = past.get(field)
                if pd.isna(value) or was_flagged(past, field):
                    complete = False
                    break
                values.append(float(value))

            if complete:
                training_x.append(values)
                training_y.append(float(target_value))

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


IMPUTORS = {
    "locf": impute_locf,
    "mean": impute_mean,
    "median": impute_median,
    "interpolate": impute_interpolate,
    "linear_regression": impute_linear_regression, 
}