from pathlib import Path
import warnings
import pandas as pd

from homewizard import controleer_volledigheid_data, laad_homewizard_map


def test_koppelen_en_ontdubbelen_bestanden(tmp_path: Path):
    """Test of meerdere P1e-bestanden chronologisch gekoppeld, ontdubbeld en opgeschoond worden."""
    csv1 = tmp_path / "P1e-2025-01-01.csv"
    csv2 = tmp_path / "P1e-2025-01-02.csv"

    csv1.write_text(
        "time,Import T1 kWh,L1 max W\n"
        "2025-01-01 00:00,100.0,'-62\n"
        "2025-01-01 00:15,100.5,120\n",
        encoding="utf-8",
    )
    # Bevat overlap op 00:15 (met nieuwe waarde) + een volgend kwartier
    csv2.write_text(
        "time,Import T1 kWh,L1 max W\n"
        "2025-01-01 00:15,100.6,125\n"
        "2025-01-01 00:30,101.0,200\n",
        encoding="utf-8",
    )

    df = laad_homewizard_map(tmp_path)

    assert len(df) == 3
    assert str(df.index.tz) == "UTC"
    # Controleer Excel-apostrof opschoning ('-62 -> -62.0)
    assert df.loc[pd.Timestamp("2024-12-31 23:00", tz="UTC"), "L1 max W"] == -62.0
    # Controleer keep="last" bij dubbele timestamp (00:15 CET = 23:15 UTC)
    assert df.loc[pd.Timestamp("2024-12-31 23:15", tz="UTC"), "Import T1 kWh"] == 100.6


def test_overgang_winter_naar_zomertijd(tmp_path: Path):
    """Test 30 maart 2025 (02:00 -> 03:00 CET): mag geen valse tijdgat-waarschuwing geven."""
    csv = tmp_path / "P1e-2025-03-30.csv"
    csv.write_text(
        "time,Import T1 kWh\n"
        "2025-03-30 01:45,200.0\n"
        "2025-03-30 03:00,200.2\n",
        encoding="utf-8",
    )

    df = laad_homewizard_map(tmp_path)

    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        gaten = controleer_volledigheid_data(df, verwacht_interval_min="15min")

    assert gaten.empty
    assert len([w for w in record if issubclass(w.category, UserWarning)]) == 0
    # 01:45 CET (UTC+1) = 00:45 UTC; 03:00 CEST (UTC+2) = 01:00 UTC -> exact 15 min verschil
    assert list(df.index) == [
        pd.Timestamp("2025-03-30 00:45", tz="UTC"),
        pd.Timestamp("2025-03-30 01:00", tz="UTC"),
    ]


def test_overgang_zomer_naar_wintertijd(tmp_path: Path):
    """Test 26 oktober 2025 (dubbel uur 02:00-02:45 CET/CEST): beide uren blijven behouden in UTC."""
    csv = tmp_path / "P1e-2025-10-26.csv"
    csv.write_text(
        "time,Import T1 kWh\n"
        "2025-10-26 02:00,300.0\n"
        "2025-10-26 02:15,300.1\n"
        "2025-10-26 02:30,300.2\n"
        "2025-10-26 02:45,300.3\n"
        "2025-10-26 02:00,300.4\n"
        "2025-10-26 02:15,300.5\n"
        "2025-10-26 02:30,300.6\n"
        "2025-10-26 02:45,300.7\n",
        encoding="utf-8",
    )

    df = laad_homewizard_map(tmp_path)
    gaten = controleer_volledigheid_data(df, verwacht_interval_min="15min")

    # Alle 8 kwartieren (00:00 t/m 01:45 UTC) blijven uniek bewaard zonder gaten
    assert len(df) == 8
    assert gaten.empty