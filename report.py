import pandas as pd
import numpy as np

from detect import DETECTORS
from impute import IMPUTORS
from vars import FIELDS
from utils import parse_flags, flagged_fields

def divide( a, b ):
    return round( a / b, 4 ) if b else np.nan

def changed_cells( df: pd.DataFrame ) -> dict:
    # For each field: True where the value differs from the original
    cells = {}

    for field in FIELDS:
        original = pd.to_numeric( df[f"og_{field}"], errors="coerce" )
        current = pd.to_numeric( df[field], errors="coerce" )

        cells[field] = ( current != original ) & ~( current.isna() & original.isna() )

    return cells

def summarize_detector( name: str, flagged: dict, changed: dict ) -> dict:
    tp = 0
    tn = 0
    fp = 0
    fn = 0

    # Get sum of each field
    for field in FIELDS:
        flag = flagged[ field ]
        change = changed[ field ]

        tp += int( ( change & flag ).sum() )
        tn += int( ( ~change & ~flag ).sum() )
        fp += int( ( ~change & flag ).sum() )
        fn += int( ( change & ~flag ).sum() )

    return {
        "detector": name,
        "errors": int( tp + fn ),
        "detected": int( tp + fp ),
        "caught": tp,
        "missed": fn,
        "false pos": fp,
        "true neg": tn,
        "accuracy": divide( tp + tn, tp + tn + fp + fn ),
        "precision": divide( tp, tp + fp ),
        "recall": divide( tp, tp + fn ),
        "f-score": divide( 2 * tp, 2 * tp + fp + fn ),
    }

def summarize_imputor( name: str, df: pd.DataFrame, flagged: pd.Series ) -> dict:
    fields_flagged = df["flags"].apply( flagged_fields ) # Create series of each rows flagged fields

    actual = []
    predicted = []
    attempted = 0

    for field in FIELDS:
        original = pd.to_numeric( df[f"og_{field}"], errors="coerce" )
        current = pd.to_numeric( df[field], errors="coerce" )

        was_flagged = fields_flagged.apply( lambda s: field in s ) # Did detector flag the field?
        was_bad = ( current != original ) & ~( current.isna() & original.isna() ) # Was the field changed?

        mask = flagged & was_flagged & was_bad

        attempted += int( mask.sum() )

        original = original[mask]
        imputed = pd.to_numeric( df.loc[mask, f"{name}_{field}"], errors="coerce" )

        valid = original.notna() & imputed.notna()

        actual.extend( original[valid].tolist() )
        predicted.extend( imputed[valid].tolist() )

    actual = pd.Series( actual )
    predicted = pd.Series( predicted )

    errors = ( predicted - actual ).abs()
    pct = errors / actual.abs().replace( 0, np.nan ) * 100

    return {
        "imputor": name,
        "attempted": attempted,
        "missing": attempted - len( actual ),
        "coverage": divide( len( actual ), attempted ),
        "MAE": errors.mean(),
        "RMSE": np.sqrt( ( errors ** 2 ).mean() ),
        # "mean error %": round( pct.mean(), 2 ),
        # "median error %": round( pct.median(), 2 ),
        # "max error %": round( pct.max(), 2 ),
    }

def main():

    df = pd.read_parquet( "data/imported.parquet" )

    error = df["errors"].notna() & ( df["errors"] != "None" )
    names = df["flags"].apply( parse_flags )

    any_flagged = df["flags"].fillna("").str.strip().ne("")

    # Detectors
    changed = changed_cells( df )
    fields_flagged = df["flags"].apply( flagged_fields )

    any_cells = { field: fields_flagged.apply( lambda s: field in s) for field in FIELDS }

    detectors = [ summarize_detector( "ANY", any_cells, changed ) ]

    for name in DETECTORS:
        cells = { field: names.apply( lambda f: field in f.get( name, [] ) ) for field in FIELDS }
        detectors.append( summarize_detector( name, cells, changed ) )

    # Imputors
    caught = error & any_flagged
    imputors = [ summarize_imputor( name, df, caught ) for name in IMPUTORS ]

    print( "Detectors" )
    print( pd.DataFrame( detectors ).to_string( index=False ) )

    print( "\nImputors" )
    print( pd.DataFrame( imputors ).to_string( index=False ) )

if __name__ == "__main__":
    main()