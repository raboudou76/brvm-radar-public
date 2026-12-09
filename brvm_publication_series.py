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
    'PALC': ('PALMCI', 'PALC_CLIENT_SERIES_ENABLED', True, False),
    'SPHC': ('SAPH', 'SAPH_CLIENT_SERIES_ENABLED', True, True),
    'STBC': ('SITAB', 'SITAB_CLIENT_SERIES_ENABLED', True, True),
    'SDCC': ('SODECI', 'SDCC_CLIENT_SERIES_ENABLED', False, True),
    'BOAB': ('BOA Bénin', 'BOAB_CLIENT_SERIES_ENABLED', False, True),
    'SMBC': ('SMB', 'SMBC_CLIENT_SERIES_ENABLED', False, True),
    'CBIBF': ('Coris Burkina Faso', 'CBIBF_CLIENT_SERIES_ENABLED', False, True),
    'SGBC': ('Société Générale Côte d’Ivoire', 'SGBC_CLIENT_SERIES_ENABLED', False, True),
}

# Bulletin officiel de la cote du 3 décembre 2026, marché des actions.
BRVM_SECTORS = {
    'PALC': 'Consommation de base',
    'SPHC': 'Consommation de base',
    'STBC': 'Consommation de base',
    'SDCC': 'Services publics',
    'BOAB': 'Services financiers',
    'SMBC': 'Énergie',
    'CBIBF': 'Services financiers',
    'SGBC': 'Services financiers',
}

TAX_LABELS = {
    'NET_PUBLIE_PROFIL_NON_PRECISE': 'Net publié · profil fiscal non précisé',
    'CALCULE_PERSONNE_PHYSIQUE_IRVM_12': 'Net calculé · personne physique, IRVM 12 %',
}


def fetch_palc_series(database_url, ticker='PALC'):
    import psycopg

    with psycopg.connect(database_url, connect_timeout=12,
                         options='-c statement_timeout=15000') as conn:
        with conn.cursor() as cursor:
            cursor.execute('SET TRANSACTION READ ONLY')
            cursor.execute("""
                SELECT fiscal_year, indicator, amount_xof, source_url, source_page, tax_basis
                FROM public.v_radar_annual_series
                WHERE ticker = %s
            """, (ticker,))
            return pd.DataFrame(cursor.fetchall(), columns=[
                'year', 'indicator', 'amount', 'source', 'page', 'tax_basis',
            ])


def published_window(rows):
    accounts = rows['indicator'].isin(('TOTAL_ASSETS', 'EQUITY', 'NET_INCOME'))
    last_year = rows.loc[accounts, 'year'].max()
    if pd.isna(last_year):
        return range(0)
    return range(int(last_year) - 4, int(last_year) + 1)


def comparison(rows, *, years=None):
    if years is None:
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


def annual_ratios(rows, *, formatted=True, years=None):
    if years is None:
        years = published_window(rows)
    financial_rows = rows.loc[
        rows['indicator'].isin(('NET_INCOME', 'EQUITY'))
        & rows['year'].between(years.start - 1, years.stop - 1)
    ]
    amounts = financial_rows.pivot(index='year', columns='indicator', values='amount')
    amounts = amounts.reindex(index=range(years.start - 1, years.stop),
                              columns=['NET_INCOME', 'EQUITY'])

    growth = {'Indicateur': 'Croissance du résultat net', 'Unité': '%'}
    roe = {'Indicateur': 'Rentabilité des capitaux propres (ROE)', 'Unité': '%'}
    missing = 'Non disponible' if formatted else None
    for year in years:
        previous_income, opening_equity = amounts.loc[year - 1]
        income, closing_equity = amounts.loc[year]
        growth[str(year)] = missing
        roe[str(year)] = missing
        if pd.isna(income):
            continue
        if pd.notna(previous_income) and previous_income > 0:
            rate = 100 * (income - previous_income) / previous_income
            growth[str(year)] = f'{rate:.2f}'.replace('.', ',') if formatted else float(rate)
        if pd.notna(opening_equity) and pd.notna(closing_equity):
            average_equity = (opening_equity + closing_equity) / 2
            if average_equity > 0:
                rate = 100 * income / average_equity
                roe[str(year)] = f'{rate:.2f}'.replace('.', ',') if formatted else float(rate)
    return pd.DataFrame([growth, roe])


def render_annual_dashboard(st, companies):
    st.subheader('Comparaison annuelle des sociétés')
    if not companies:
        st.info('Aucune comparaison annuelle activée.')
        return

    @st.cache_data(ttl=300, show_spinner=False)
    def load(database_url, selected_tickers):
        return {ticker: fetch_palc_series(database_url, ticker) for ticker in selected_tickers}

    try:
        histories = load(st.secrets['DATABASE_URL'], tuple(companies))
        observations = []
        for ticker, rows in histories.items():
            ratios = annual_ratios(rows, formatted=False)
            net_income = rows.loc[rows['indicator'].eq('NET_INCOME')].set_index('year')['amount']
            for year in published_window(rows):
                amount = net_income.get(year)
                observations.append({
                    'Exercice': year,
                    'Société': companies[ticker],
                    'Symbole': ticker,
                    'Secteur': BRVM_SECTORS.get(ticker, 'Non renseigné'),
                    'Résultat net (Md FCFA)': float(amount / Decimal('1000000000')) if pd.notna(amount) else None,
                    'Croissance du résultat net (%)': ratios.at[0, str(year)],
                    'ROE (%)': ratios.at[1, str(year)],
                })
    except Exception:
        st.warning('La comparaison annuelle est temporairement indisponible.')
        return
    if not observations:
        st.info('Aucun exercice disponible pour cette comparaison.')
        return

    table = pd.DataFrame(observations)
    first, second = st.columns(2)
    year = first.selectbox('Exercice', sorted(table['Exercice'].unique(), reverse=True))
    selected = table.loc[table['Exercice'].eq(year)].drop(columns='Exercice')
    sector = second.selectbox('Secteur', ['Tous les secteurs', *sorted(selected['Secteur'].unique())])
    if sector != 'Tous les secteurs':
        selected = selected.loc[selected['Secteur'].eq(sector)]
    formats = {
        'Résultat net (Md FCFA)': '{:.4f}',
        'Croissance du résultat net (%)': '{:.2f}',
        'ROE (%)': '{:.2f}',
    }
    sort_column = st.selectbox('Trier par', ['Société', *formats])
    selected = selected.sort_values(sort_column, ascending=sort_column == 'Société')
    display = selected.copy()
    for column, number_format in formats.items():
        display[column] = selected[column].map(
            lambda value: number_format.format(value).replace('.', ',')
            if pd.notna(value) else 'Non disponible'
        )
    table_html = display.to_html(index=False, escape=True, border=0)
    for label, wrapped_label in {
        'Résultat net (Md FCFA)': 'Résultat net<br>(Md FCFA)',
        'Croissance du résultat net (%)': '<abbr title="Croissance du résultat net">Croissance du RN</abbr><br>(%)',
        'ROE (%)': 'ROE<br>(%)',
    }.items():
        table_html = table_html.replace(f'<th>{label}</th>', f'<th>{wrapped_label}</th>')
    st.html(
        '<style>'
        '.radar-annual-table { overflow-x: auto; margin-bottom: 1rem; '
        'border: 1px solid rgba(128, 128, 128, .5); border-radius: 8px; }'
        '.radar-annual-table table { width: 100%; min-width: 760px; table-layout: fixed; '
        'border-collapse: collapse; margin: 0; font-size: .9rem; line-height: 1.35; }'
        '.radar-annual-table th, .radar-annual-table td { padding: .45rem .55rem; '
        'text-align: left; vertical-align: middle; white-space: normal; '
        'border: 1px solid rgba(128, 128, 128, .45); }'
        '.radar-annual-table th { background: rgba(128, 128, 128, .14); '
        'font-weight: 600; white-space: nowrap; }'
        '.radar-annual-table abbr { text-decoration: none; }'
        '.radar-annual-table tbody tr:nth-child(even) { background: rgba(128, 128, 128, .05); }'
        '.radar-annual-table th:nth-child(1) { width: 29%; }'
        '.radar-annual-table th:nth-child(2) { width: 10%; }'
        '.radar-annual-table th:nth-child(3) { width: 22%; }'
        '.radar-annual-table th:nth-child(4) { width: 13%; }'
        '.radar-annual-table th:nth-child(5) { width: 15%; }'
        '.radar-annual-table th:nth-child(6) { width: 11%; }'
        '.radar-annual-table td:nth-child(n+4) { text-align: right; font-variant-numeric: tabular-nums; }'
        '</style>'
        f'<div class="radar-annual-table">{table_html}</div>'
    )
    ticker = st.selectbox('Société à consulter', selected['Symbole'].tolist(),
                          format_func=companies.get)

    def open_action():
        st.session_state['radar_action'] = ticker
        st.session_state['radar_navigation'] = 'Fiche action'

    st.button('Ouvrir la fiche action', on_click=open_action)


def render_client_series(st, ticker='PALC'):
    name, option, default, has_tax_basis = COMPANIES[ticker]
    if st.secrets.get(option, default) is not True:
        return

    @st.cache_data(ttl=300, show_spinner=False)
    def load(_database_url, selected_ticker):
        return fetch_palc_series(_database_url, selected_ticker)

    st.subheader(f'Comparaison annuelle {name}')
    try:
        rows = load(st.secrets['DATABASE_URL'], ticker)
        years = published_window(rows)
        older = rows.loc[
            (rows['year'] < years.start) & rows['indicator'].isin(('TOTAL_ASSETS', 'EQUITY', 'NET_INCOME')),
            'year',
        ]
        if not older.empty and st.checkbox('Afficher les exercices antérieurs', key=f'annual-history-{ticker}'):
            years = range(int(older.min()), years.stop)
        table = comparison(rows, years=years)
        ratios = annual_ratios(rows, years=years)
    except Exception:
        st.warning(f'La comparaison annuelle {name} est temporairement indisponible.')
        return
    if len(table.columns) == 2:
        st.info('Aucun exercice disponible pour cette comparaison.')
        return

    st.dataframe(table, hide_index=True, use_container_width=True)
    st.markdown('**Ratios annuels**')
    st.dataframe(ratios, hide_index=True, use_container_width=True)
    st.caption(
        'Croissance du résultat net calculée si le résultat de l’exercice précédent est positif. '
        'ROE calculé sur la moyenne des capitaux propres d’ouverture et de clôture, '
        'si cette moyenne est positive.'
    )
    visible = rows.loc[rows['year'].isin(years) & rows['indicator'].isin(SERIES)]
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
