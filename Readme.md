# 1. Probleembeschrijving en doel

Door de energietransitie van fossiele brandstoffen naar elektriciteit en de netcongestie groeit het belang van het monitoren/sturen van het elektriciteitsverbruik bij huishoudens.

Het einddoel: Een data-gedreven adviestool (p1_energy) die een woningprofiel ontleedt en concreet advies berekent. Voorbeelden zijn: vergelijking met referentiewoningen én What-If simulaties voor bv. een thuisbatterij, extra zonnepanelen of airco

## Data-architectuur & Cyber Security

In plaats van drie databronnen door elkaar te mengen (wat veel synchronisatieproblemen geeft), kies je voor één duidelijke datastrategie:

- 1 Hoofdbron (Single Source of Truth): Je HomeWizard P1-kwartierdata voor de hoofdanalyses.

- Controlebronnen voor kruisvalidatie: Mijn Fluvius (dagtotalen) en eventueel omvormerdata gebruik je om te bewijzen dat je metingen kloppen en om ontbrekende kwartieren op te sporen.

- Privacy-by-Design: Verbruiksdata verklapt leefpatronen en Fluvius-exports bevatten unieke EAN-codes en meternummers.
Ruwe data moet dus zorgvuldig worden ingelezen en gescheiden worden van de code.

# 2. Fasering

## 1. data inlezen

- Inlezen van ruwe CSV-exports, parsen van Belgische datum-/tijdformaten (inclusief zomer-/wintertijdovergang) en opschonen van typische exports-fouten (negatieve fasewaarden worden opgeslagen onder de vorm ' 62).

- Kruisvalidatie schrijven met Mijn Fluvius en unit tests (pytest) opzetten voor je opschoonfuncties.

## 2. Kernanalyse

- hulpwaarden berekenen  (vb. Omrekenen van cumulatieve tellerstanden (kWh) naar kwartierverbruik en gemiddeld kwartiervermogen (kW)).
- Piekbelasting
- maandpiek
- teruglevering
- sluimerverbruik 's nachts
- kost per kWh bepalen 

## 3. Advies & simulaties

- tarieven en parameters scheiden van de code
- referentie benchmark. Verbruik vergelijken met een andere woning en conclusies trekken
- What-if simulaties. Voorbeel thuisbatterij simuleren, extra zonnepanelen, EMS op basis van zonne overschot

## 4. Visualisatie, rapportering en eindverslag

- Grafieken genereren
- code review en Github aanschonen
