from pathlib import Path
import pandas as pd
import warnings

def laad_homewizard_map(pad_data_map: Path) -> pd.DataFrame:
    """
    Leest alle HomeWizard P1e-*.csv bestanden uit een map, koppelt ze tot één
    aaneengesloten tijdreeks, doet aan tijdsuniformering en schoont de kolom fase op.
    """
    csv_bestanden = sorted(pad_data_map.glob("P1e-*.csv"))
    df_lijst_van_bestanden = [pd.read_csv(csv_bestand) for csv_bestand in csv_bestanden]

    df = pd.concat(df_lijst_van_bestanden, ignore_index=True)
    df = tijdsuniformering(df,tijd_kolom="time") 
    df = df.dropna(how="all") #lege rijen verwijderen. time zit in de index
    df = fase_opschoning(df)
    return df


def sla_interim_op(df: pd.DataFrame, uitvoer_pad: Path) -> Path:
    """Slaat een gestandaardiseerde tijdreeks op in data/interim/."""
    uitvoer_pad.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(uitvoer_pad)
    return uitvoer_pad

def tijdsuniformering(df: pd.DataFrame, tijd_kolom: str = "time") -> pd.DataFrame:
    """
    Deze functie haalt duplicaten uit de data en zorgt ervoor dat de data bij de wisseling van winter==>zomertijd niet verloren gaat
    """
    df = df.copy()
    df[tijd_kolom] = pd.to_datetime(df[tijd_kolom])#naive timestamp
    df[tijd_kolom] = df[tijd_kolom].dt.tz_localize("Europe/Brussels",ambiguous="infer",nonexistent="shift_forward",) #tijdzone toevoegen, ambiguous zorgt ervoor dat enkel unieke timestamps aanwezig blijven bij winter ==> zomer, nonexistent bij winter ==> zomertijd
    df = df.sort_values(tijd_kolom)
    df = df.drop_duplicates(subset=[tijd_kolom], keep="last")

    return df.set_index(tijd_kolom)

def fase_opschoning(df: pd.DataFrame):
    """
    Opschonen van data in de fasekolommen. Bij negatieve waarden wordt de " ' " weggehaald. 
    """
    df = df.copy()
    fase_kolommen = ["L1 max W", "L2 max W", "L3 max W"]
    for col in fase_kolommen:
        if col in df.columns:
            df[col] = (df[col].astype(str).str.replace("'", "", regex=False).astype(float))
    return df

def controleer_volledigheid_data(df: pd.DataFrame, verwacht_interval_min: str = "15min") -> pd.Series:
    """
    Controleert of de data aaneensluitend is, zonder gaten. Standaard is de tijdspanne 15min.
    Rekent in UTC zodat de overgang naar zomertijd in maart geen vals tijdgat geeft.
    """
    tijd_utc = df.index.tz_convert("UTC") if df.index.tz is not None else df.index
    tijdsverschil = tijd_utc.to_series().diff()
    gaten = tijdsverschil[tijdsverschil > pd.Timedelta(verwacht_interval_min)]

    if not gaten.empty:
        warnings.warn(
            f"Let op: {len(gaten)} tijdgat(en) gevonden in de samengevoegde HomeWizard-data!",
            UserWarning,
        )
        for eind_tijd, duur in gaten.items():
            start_tijd = eind_tijd - duur
            print(f"  -> Gat van {duur} tussen {start_tijd} en {eind_tijd} (UTC)")
    else:
        print("OK: Alle kwartieren sluiten naadloos op elkaar aan (geen tijdgaten).")

    return gaten


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    ruwe_data_map = project_root / "data" / "raw"
    uitvoer_pad = project_root / "data" / "interim" / "homewizard_opgeschoond.csv"
    df_hw = laad_homewizard_map(ruwe_data_map)

    print(f"Vorm van de dataset (rijen, kolommen): {df_hw.shape}")
    print(f"Startdatum: {df_hw.index.min()}")
    print(f"Einddatum:  {df_hw.index.max()}")
    print("\nKolommen & datatypes:")
    print(df_hw.dtypes)
    df = laad_homewizard_map(Path("C:/Users/bartg/Python/Python_voor_data/Eindwerk/P1_Energy/data/raw"))
    controleer_volledigheid_data(df,"15min")
    sla_interim_op(df, uitvoer_pad)
    print(f"Bestand weggeschreven naar: {uitvoer_pad}")