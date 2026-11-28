import pandas as pd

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