import pandas as pd
from vars import FIELDS

def parse_flags( value ) -> dict:
    if pd.isna( value ):
        return {}

    result = {}

    for item in value.split( ";" ):
        name, fields = item.split( ":", 1 )
        result[name] = fields.split( "," )

    return result

def flagged_fields( s ) -> set:
    if not isinstance( s, str ) or not s.strip():
        return set()
    return {
        f for part in s.split( ";" )
        for f in part.split( ":", 1 )[-1].split( "," ) if f
    }

def bad_fields( row ) -> set:
    bad = set()

    for field in FIELDS:
        current = row.get( field )
        original = row.get( f"og_{field}" )

        if pd.isna( current ) and pd.isna( original ):
            continue
        
        if pd.isna( current ) or pd.isna( original ) or current != original:
            bad.add( field )

    return bad