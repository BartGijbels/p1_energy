import numpy as np
import pandas as pd
from homewizard import controleer_volledigheid_data, laad_homewizard_map


def bereken_kwartierwaarden(df: pd.DataFrame) -> pd.DataFrame:
    """
    Zet cumulatieve tellerstanden (kWh) om naar kwartierverbruik (kWh)
    en gemiddeld kwartiervermogen (kW), rekening houdend met eventuele tijdgaten.
    """
    df_res = df.copy()
    is_tijdgat = controleer_volledigheid_data(df, verwacht_interval_min= "15min")

    # 2. Kwartierafname en -injectie in kWh (dag + nacht opgeteld)
    df_res["afname_kwh"] = (
        df_res["Import T1 kWh"].diff() + df_res["Import T2 kWh"].diff()
    ).clip(lower=0.0)

    df_res["injectie_kwh"] = (
        df_res["Export T1 kWh"].diff() + df_res["Export T2 kWh"].diff()
    ).clip(lower=0.0)

    # Zet waarden direct na een echt datagat op NaN
    if is_tijdgat.any():
        df_res.loc[is_tijdgat.to_numpy(), ["afname_kwh", "injectie_kwh"]] = np.nan

    # Verwijder de allereerste rij (die is altijd NaN door .diff())
    df_res = df_res.dropna(subset=["afname_kwh", "injectie_kwh"]).copy()

    # 3. Omrekenen naar gemiddeld kwartiervermogen in kW (kWh * 4)
    df_res["afname_kw"] = df_res["afname_kwh"] * 4.0
    df_res["injectie_kw"] = df_res["injectie_kwh"] * 4.0

    # 4. Totale ogenblikkelijke piek over de 3 fasen (indien aanwezig)
    fase_kolommen = [col for col in ["L1 max W", "L2 max W", "L3 max W"] if col in df_res.columns]
    if fase_kolommen:
        df_res["som_fase_max_w"] = df_res[fase_kolommen].sum(axis=1)

    return df_res

if __name__ == "__main__":
    from pathlib import Path

    project_root = Path(__file__).resolve().parents[1]
    ruwe_data_map = project_root / "data" / "raw"

    # 1. Ruwe data inladen via je bestaande module
    df_ruw = laad_homewizard_map(ruwe_data_map)

    # 2. Kwartierwaarden berekenen
    df_kwartier = bereken_kwartierwaarden(df_ruw)

    # 3. Snelle controle van de output
    kolommen_check = ["afname_kwh", "injectie_kwh", "afname_kw", "injectie_kw"]
    print("\n--- Eerste 5 kwartieren ---")
    print(df_kwartier[kolommen_check].head())

    print("\n--- Snelle controlecijfers ---")
    print(f"Aantal kwartieren:     {len(df_kwartier)}")
    print(f"Totale afname (kWh):   {df_kwartier['afname_kwh'].sum():.1f}")
    print(f"Totale injectie (kWh): {df_kwartier['injectie_kwh'].sum():.1f}")
    print(f"Hoogste piek (kW):     {df_kwartier['afname_kw'].max():.2f} kW (op {df_kwartier['afname_kw'].idxmax()})")