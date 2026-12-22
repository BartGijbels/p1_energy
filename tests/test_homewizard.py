from pathlib import Path
import warnings
import pandas as pd

from src.homewizard import laad_homewizard_map, fase_opschoning


def test_fase_opschoning():
    """Controleert of apostrofs bij negatieve waarden worden verwijderd en omgezet naar float."""
    # Arrange: maak een kleine tabel met vuile tekstwaarden
    df_vuil = pd.DataFrame({
        "L1 max W": ["'-62", "120", "-15.5"],
        "L2 max W": ["0", "'-100", "250"],
        "L3 max W": ["'-5", "'-10", "50"],
    })

    # Act: voer de opschoonfunctie uit
    df_schoon = fase_opschoning(df_vuil)

    # Assert: controleer de waarden én het datatype
    assert df_schoon["L1 max W"].tolist() == [-62.0, 120.0, -15.5]
    assert df_schoon["L2 max W"].dtype == float
    assert df_schoon["L3 max W"].iloc[0] == -5.0


def test_koppelen_en_ontdubbelen_bestanden(tmp_path: Path):
    """Controleert of overlappende P1e-bestanden naadloos koppelen zonder dubbels."""
    # Arrange: maak twee tijdelijke CSV-bestanden die overlappen op 00:15
    csv1 = tmp_path / "P1e-2025-08-01-2025-08-02.csv"
    csv1.write_text(
        "time,Import T1 kWh,Import T2 kWh,Export T1 kWh,Export T2 kWh,L1 max W\n"
        "2025-08-01 00:00,100.0,50.0,10.0,5.0,250\n"
        "2025-08-01 00:15,100.5,50.0,10.0,5.0,'-62\n",
        encoding="utf-8",
    )

    csv2 = tmp_path / "P1e-2025-08-02-2025-08-03.csv"
    csv2.write_text(
        "time,Import T1 kWh,Import T2 kWh,Export T1 kWh,Export T2 kWh,L1 max W\n"
        "2025-08-01 00:15,100.6,50.0,10.0,5.0,'-65\n"
        "2025-08-01 00:30,101.0,50.0,10.0,5.0,300\n",
        encoding="utf-8",
    )

    # Act: laad de volledige tijdelijke map in
    df = laad_homewizard_map(tmp_path)

    # Assert: verwacht 3 unieke rijen, met de nieuwste waarde op 00:15
    assert len(df) == 3
    tijd_overlap = pd.Timestamp("2025-08-01 00:15", tz="Europe/Brussels")
    assert df.loc[tijd_overlap, "Import T1 kWh"] == 100.6
    assert df.loc[tijd_overlap, "L1 max W"] == -65.0


def test_verwijder_lege_rijen(tmp_path: Path):
    """Controleert of rijen met enkel lege waarden (,,,,,) worden weggefilterd."""
    # Arrange
    csv = tmp_path / "P1e-2024-08-22.csv"
    csv.write_text(
        "time,Import T1 kWh,Import T2 kWh,Export T1 kWh,Export T2 kWh,L1 max W\n"
        "2024-08-22 17:30,150.0,80.0,20.0,10.0,120\n"
        "2024-08-22 17:45,,,,,\n",
        encoding="utf-8",
    )

    # Act
    df = laad_homewizard_map(tmp_path)

    # Assert
    assert len(df) == 1
    assert df.index[0] == pd.Timestamp("2024-08-22 17:30", tz="Europe/Brussels")


def test_overgang_winter_naar_zomertijd(tmp_path: Path):
    """Controleert 30 maart 2025 (01:45 -> 03:00): mag geen valse tijdgat-waarschuwing geven."""
    # Arrange
    csv = tmp_path / "P1e-2025-03-30.csv"
    csv.write_text(
        "time,Import T1 kWh\n"
        "2025-03-30 01:45,200.0\n"
        "2025-03-30 03:00,200.2\n",
        encoding="utf-8",
    )

    # Act: vang alle waarschuwingen op tijdens het inladen
    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        df = laad_homewizard_map(tmp_path)

    # Assert: geen UserWarning over tijdgaten
    user_warnings = [w for w in record if issubclass(w.category, UserWarning)]
    assert len(user_warnings) == 0
    assert len(df) == 2


def test_overgang_zomer_naar_wintertijd(tmp_path: Path):
    """Controleert 26 oktober 2025 (02:00-02:45 komt 2x voor): beide uren moeten blijven."""
    # Arrange
    csv = tmp_path / "P1e-2025-10-26.csv"
    csv.write_text(
        "time,Import T1 kWh\n"
        "2025-10-26 01:45,300.0\n"
        "2025-10-26 02:00,300.1\n"
        "2025-10-26 02:15,300.2\n"
        "2025-10-26 02:30,300.3\n"
        "2025-10-26 02:45,300.4\n"
        "2025-10-26 02:00,300.5\n"
        "2025-10-26 02:15,300.6\n"
        "2025-10-26 02:30,300.7\n"
        "2025-10-26 02:45,300.8\n"
        "2025-10-26 03:00,300.9\n",
        encoding="utf-8",
    )

    # Act
    df = laad_homewizard_map(tmp_path)

    # Assert: alle 10 kwartieren zijn behouden
    assert len(df) == 10