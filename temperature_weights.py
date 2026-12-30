"""Dated population-weight proxy, NOT a MetDesk regional index definition."""
SOURCE='World Bank SP.POP.TOTL,2024; API last updated2026-11-11; verified2026-12-14'
URL='https://api.worldbank.org/v2/country/DEU;FRA;NLD;BEL;LUX;DNK;IRL/indicator/SP.POP.TOTL?date=2024&format=json&per_page=100'
POPULATION={'DE':83516593,'FR':68551653,'NL':17993485,'IE':5395790,'DK':5976992,'BE_LU':11858610+677012}
WEIGHTS={code:value/sum(POPULATION.values()) for code,value in POPULATION.items()}
LABEL='NWE ex-UK'
NOTE=('Population-weighted proxy: IE/FR/DE/NL/DK plus supplier Belgium/Luxembourg CWG; '
      'UK excluded. Not an official MetDesk regional series or the exact wind basket. '
      'Country CWG spatial weighting may differ from national population coverage. '+SOURCE+'.')
