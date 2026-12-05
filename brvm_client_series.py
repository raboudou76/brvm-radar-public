"""Comparaisons annuelles sur la fiche action du Radar."""
from decimal import Decimal

import pandas as pd

SERIES = {
    'TOTAL_ASSETS': ('Total actif', 'Milliards de FCFA', Decimal('1000000000'), 4),
    'EQUITY': ('Capitaux propres', 'Milliards de FCFA', Decimal('1000000000'), 4),
    'NET_INCOME': ('Résultat net', 'Milliards de FCFA', Decimal('1000000000'), 4),
    'DIVIDEND_NET_PER_SHARE': ('Dividende net par action', 'FCFA par action', Decimal(1), 3),
}


COMPANIES = {
    'PALC': ('PALMCI', 'PALC_CLIENT_SERIES_ENABLED', True, 'v_radar_palc_client_series', False),
    'SPHC': ('SAPH', 'SAPH_CLIENT_SERIES_ENABLED', True, 'v_radar_saph_client_series', True),
    'STBC': ('SITAB', 'SITAB_CLIENT_SERIES_ENABLED', False, 'v_radar_sitab_client_series', True),
}

TAX_LABELS = {
    'NET_PUBLIE_PROFIL_NON_PRECISE': 'Net publié · profil fiscal non précisé',
    'CALCULE_PERSONNE_PHYSIQUE_IRVM_12': 'Net calculé · personne physique, IRVM 12 %',
}


def fetch_palc_series(database_url, ticker='PALC'):
    import psycopg
    from psycopg import sql

    _, _, _, view, has_tax_basis = COMPANIES[ticker]
    tax_column = sql.Identifier('tax_basis') if has_tax_basis else sql.SQL('NULL::text')

    with psycopg.connect(database_url, connect_timeout=12,
                         options='-c statement_timeout=15000') as conn:
        with conn.cursor() as cursor:
            cursor.execute('SET TRANSACTION READ ONLY')
            cursor.execute(sql.SQL("""
                SELECT fiscal_year, indicator, amount_xof, source_url, source_page, {}
                FROM public.{}
            """).format(tax_column, sql.Identifier(view)))
            return pd.DataFrame(cursor.fetchall(), columns=[
                'year', 'indicator', 'amount', 'source', 'page', 'tax_basis',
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


def render_client_series(st, ticker='PALC'):
    name, option, default, _, has_tax_basis = COMPANIES[ticker]
    if st.secrets.get(option, default) is not True:
        return

    @st.cache_data(ttl=300, show_spinner=False)
    def load(_database_url, selected_ticker):
        return fetch_palc_series(_database_url, selected_ticker)

    st.subheader(f'Comparaison annuelle {name}')
    try:
        rows = load(st.secrets['DATABASE_URL'], ticker)
        table = comparison(rows)
    except Exception:
        st.warning(f'La comparaison annuelle {name} est temporairement indisponible.')
        return
    if len(table.columns) == 2:
        st.info('Aucun exercice disponible pour cette comparaison.')
        return

    st.dataframe(table, hide_index=True, use_container_width=True)
    visible = rows.loc[rows['year'].isin(published_window(rows)) & rows['indicator'].isin(SERIES)]
    if has_tax_basis:
        dividends = visible.loc[visible['indicator'].eq('DIVIDEND_NET_PER_SHARE')]
        for tax_basis, observations in dividends.groupby('tax_basis'):
            years = ', '.join(map(str, sorted(observations['year'].unique())))
            st.caption(f"{years} · {TAX_LABELS.get(tax_basis, 'Base fiscale non précisée')}")
    for (url, page), source_rows in visible.groupby(['source', 'page'], dropna=False):
        labels = dict.fromkeys(SERIES[code][0] for code in source_rows['indicator'])
        years = ', '.join(map(str, sorted(source_rows['year'].unique())))
        page_label = f" · PDF p. {int(page)}" if pd.notna(page) else ""
        st.caption(f"{years} · {', '.join(labels)} · [Source]({url}){page_label}")
