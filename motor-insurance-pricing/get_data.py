"""Download the dataCar dataset and save it as data/dataCar.csv.

Source: the CRAN package insuranceData (Wolny-Dominiak & Trzesiok, 2014),
dataset 'dataCar', originally from de Jong & Heller (2008), Generalized Linear
Models for Insurance Data, Cambridge University Press. 67,856 one-year vehicle
insurance policies taken out in Australia in 2004 or 2005.
"""
from pathlib import Path
import urllib.request

import pyreadr

URL = "https://raw.githubusercontent.com/cran/insuranceData/master/data/dataCar.rda"
DATA = Path(__file__).resolve().parent / "data"


def main():
    DATA.mkdir(exist_ok=True)
    rda = DATA / "dataCar.rda"
    if not rda.exists():
        urllib.request.urlretrieve(URL, rda)
    df = list(pyreadr.read_r(str(rda)).values())[0]
    df = df.drop(columns=["X_OBSTAT_"])          # constant column, carries no information
    df.to_csv(DATA / "dataCar.csv", index=False)
    print(f"Saved {len(df):,} rows to {DATA / 'dataCar.csv'}")


if __name__ == "__main__":
    main()
