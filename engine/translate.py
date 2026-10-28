import pandas as pd
import re
from datetime import date

PLAYER_RE = re.compile(r"^PYR\d+$", re.I)

def normalize_week_amount(x):
    if pd.isna(x):
        return 0.0
    if isinstance(x, str):
        x = x.replace(",", "")
    try:
        return float(x)
    except Exception:
        return 0.0


def infer_week_id(df: pd.DataFrame) -> str:
    """
    Infer the Monday date from a column like 'Mon (12/15)'
    Handles year transitions: if month is December and today is January,
    use previous year. If month is January and today is December, use next year.
    """
    for col in df.columns:
        if col.startswith("Mon ("):
            mmdd = col.split("(")[1].split(")")[0]  # 12/15
            month, day = map(int, mmdd.split("/"))

            today = date.today()
            year = today.year

            # Handle year transitions
            if month == 12 and today.month == 1:
                # December date uploaded in January = previous year
                year = year - 1
            elif month == 1 and today.month == 12:
                # January date uploaded in December = next year
                year = year + 1

            return str(date(year, month, day))
    raise ValueError("Could not infer week_id from columns")


def translate_admin_export(path: str) -> pd.DataFrame:
    df = pd.read_excel(path)

    # Keep only real player rows
    df = df[df["Customer"].astype(str).str.match(PLAYER_RE)]

    week_id = infer_week_id(df)

    # Excel sign convention (from bookie software):
    # POSITIVE value = player LOST (agent won / agent revenue)
    # NEGATIVE value = player WON (agent owes player / agent loss)
    # This matches our desired DB convention, so NO negation needed
    out = pd.DataFrame({
        "player_id": df["Customer"].str.lower(),
        "week_amount": df["Week"].apply(normalize_week_amount),
        "pending": df.get("Pending", 0),
        "week_id": week_id
    })

    return out.reset_index(drop=True)
