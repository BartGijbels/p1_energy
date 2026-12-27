import numpy as np
import pandas as pd
from homewizard import controleer_volledigheid_data, laad_homewizard_map, sla_interim_op

from pathlib import Path


def bereken_hulpwaarden(df: pd.DataFrame, gaten: pd.Series | None = None) -> pd.DataFrame:
    """
    Zet cumulatieve tellerstanden (kWh) om naar kwartierverbruik (afname_kwh, injectie_kwh) en gemiddeld kwartiervermogen 
    """
    df_res = df.copy()
    df_res["afname_kwh"] = (df_res["Import T1 kWh"].diff() + df_res["Import T2 kWh"].diff()).clip(lower=0.0)
    df_res["injectie_kwh"] = (df_res["Export T1 kWh"].diff() + df_res["Export T2 kWh"].diff()).clip(lower=0.0)
    gaten = controleer_volledigheid_data(df_res, verwacht_interval_min="15min")
    if not gaten.empty:
        df_res.loc[gaten.index, ["afname_kwh", "injectie_kwh"]] = np.nan
    df_res = df_res.dropna(subset=["afname_kwh", "injectie_kwh"]).copy()
    df_res["afname_kw"] = df_res["afname_kwh"] * 4.0
    df_res["injectie_kw"] = df_res["injectie_kwh"] * 4.0

    return df_res

def maandpiek_captar(df_kwartier: pd.DataFrame,minimum_piek_kw: float = 2.5,tijdzone: str = "Europe/Brussels") -> pd.DataFrame:
    """
    Berekent per kalendermaand de hoogste kwartierpiek (kW), past de Fluvius-minimumdrempel
    toe en berekent het voortschrijdend 12-maandsgemiddelde. Volledig zelfstandig inzetbaar.
    """
    df_lokaal = (
        df_kwartier.tz_convert(tijdzone)
        if df_kwartier.index.tz is not None
        else df_kwartier
    )

    maand_gemeten = df_lokaal["afname_kw"].resample("ME").max()
    maand_tijdstip = df_lokaal["afname_kw"].resample("ME").idxmax()

    pieken = pd.DataFrame(
        {
            "gemeten_piek_kw": maand_gemeten,
            "factureerbare_piek_kw": np.maximum(maand_gemeten, minimum_piek_kw),
            "tijdstip_piek": maand_tijdstip,
        }
    )
    pieken["gemiddelde_12m_kw"] = (
        pieken["factureerbare_piek_kw"].rolling(12, min_periods=1).mean()
    )
    return pieken




if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    ruwe_data_map = project_root / "data" / "raw"
    interim_csv_pad = project_root / "data" / "interim" / "homewizard_kwartierdata.csv"

    # 1. Inlezen & volledigheid signaleren
    df_ruw = laad_homewizard_map(ruwe_data_map)
    gaten = controleer_volledigheid_data(df_ruw)

    # 2. Kwartierwaarden berekenen
    df_analyse = bereken_hulpwaarden(df_ruw, gaten=gaten)

    # 3. Wegschrijven naar CSV
    opgeslagen_pad = sla_interim_op(df_analyse, interim_csv_pad)
    print(f"CSV opgeslagen op: {opgeslagen_pad} ({len(df_analyse)} rijen)")
    print("Som afname_kwh:  ", df_analyse["afname_kwh"].sum())
    print("Som injectie_kwh:", df_analyse["injectie_kwh"].sum())
    print("Aantal lege (NaN) waarden:\n", df_analyse[["afname_kwh", "injectie_kwh"]].isna().sum())