import pandas as pd
import numpy as np
import sys
from pathlib import Path

# Change to parent to import modules
sys.path.append( str( Path.cwd().parent ) )

from report import divide

def error_types( errors ) -> dict:
    # Convert "zero:field:open,outlier:record:dayHigh,dayLow" to {open: zero, dayHigh: outlier, dayLow: outlier}
    result = {}
    current = None

    if not isinstance( errors, str ) or errors == "None":
        return result

    for token in errors.split( "," ):
        if ":" in token:
            parts = token.split( ":" )
            # burst:error:field  or  error:scope:field
            current = parts[1] if parts[0] == "burst" else parts[0]
            result[parts[2]] = current
        else:
            result[token] = current

    return result

def score( group, imputor ):
    valid = group[imputor].notna() & group["og"].notna()
    err = ( group[imputor] - group["og"] )[valid].abs()

    return pd.Series( {
        "attempted": len( group ),
        "missing": int( len( group ) - valid.sum() ),
        "coverage": divide( int( valid.sum() ), len( group ) ),
        "MAE": err.mean(),
        "RMSE": np.sqrt( ( err ** 2 ).mean() ),
    } )