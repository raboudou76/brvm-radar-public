"""Comparaison annuelle PALMCI sur la fiche action du Radar."""
from decimal import Decimal

import pandas as pd

SERIES = {
    'TOTAL_ASSETS': ('Total actif', 'Milliards de FCFA', Decimal('1000000000'), 4),
    'EQUITY': ('Capitaux propres', 'Milliards de FCFA', Decimal('1000000000'), 4),
    'NET_INCOME': ('Résultat net', 'Milliards de FCFA', Decimal('1000000000'), 4),
    'DIVIDEND_NET_PER_SHARE': ('Dividende net par action', 'FCFA par action', Decimal(1), 3),
}


def fetch_palc_series(database_url):
    import psycopg

    with psycopg.connect(database_url, connect_timeout=12,
                         options='-c statement_timeout=15000') as conn:
        with conn.cursor() as cursor:
            cursor.execute('SET TRANSACTION READ ONLY')
            cursor.execute("""
                SELECT fiscal_year, indicator, amount_xof, source_url, source_page
                FROM public.v_radar_palc_client_series
            """)
            return pd.DataFrame(cursor.fetchall(), columns=[
                'year', 'indicator', 'amount', 'source', 'page',
            ])


def published_window(rows):
    accounts = rows['indicator'].isin(('TOTAL_ASSETS', 'EQUITY', 'NET_INCOME'))
    last_year = rows.loc[accounts, 'year'].max()
    if pd.isna(last_year):
        return range(0)
    return range(int(last_year) - 4, int(last_year) + 1)


def comparison(rows):
    years = published_window(rows)
    rows = rows.loc[rows['indicator'].isin(SERIES) & rows['year'].isin(years)]
    if rows.duplicated(['year', 'indicator']).any():
        raise ValueError('Plusieurs observations pour le même exercice et indicateur.')
    amounts = rows.set_index(['year', 'indicator'])['amount']
    result = []
    for indicator, (label, unit, divisor, decimals) in SERIES.items():
        line = {'Indicateur': label, 'Unité': unit}
        for year in years:
            amount = amounts.get((year, indicator))
            line[str(year)] = (
                'Non disponible' if amount is None
                else f'{amount / divisor:.{decimals}f}'.replace('.', ',')
            )
        result.append(line)
    return pd.DataFrame(result)


def render_palc_client(st):
    if st.secrets.get('PALC_CLIENT_SERIES_ENABLED', True) is not True:
        return

    @st.cache_data(ttl=300, show_spinner=False)
    def load(_database_url):
        return fetch_palc_series(_database_url)

    st.subheader('Comparaison annuelle PALMCI')
    try:
        rows = load(st.secrets['DATABASE_URL'])
        table = comparison(rows)
    except Exception:
        st.warning('La comparaison annuelle PALMCI est temporairement indisponible.')
        return
    if len(table.columns) == 2:
        st.info('Aucun exercice disponible pour cette comparaison.')
        return

    st.dataframe(table, hide_index=True, use_container_width=True)
    visible = rows.loc[rows['year'].isin(published_window(rows)) & rows['indicator'].isin(SERIES)]
    for (url, page), source_rows in visible.groupby(['source', 'page']):
        labels = dict.fromkeys(SERIES[code][0] for code in source_rows['indicator'])
        years = ', '.join(map(str, sorted(source_rows['year'].unique())))
        st.caption(f"{years} · {', '.join(labels)} · [Source]({url}) · PDF p. {page}")
