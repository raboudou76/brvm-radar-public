import io, re, os
from datetime import datetime, timezone
from urllib.parse import urljoin
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup
from finance_engine import extract_pdf, tables_excel, ratios, dcf_fcfe, dividend_discount, residual_income
from auto_financials import discover, download_pdf, candidates_from_tables
from structured_financials import extract_structured
from analysis_engine import fundamental_analysis, valuation_scenarios
from valuation_engine import reconstruct_fcfe, run_scenarios, SCENARIOS
from dashboard_engine import dashboard_page, history_from_fundamentals, render_history, render_dividend_history, render_live_dividends
from unified_dashboard import unified_dashboard_page
from historical_smb import smb_dividend_history
from investor_indicators import compute_indicators
from valuation_interpretation import interpret_valuation, DEFAULT_THRESHOLDS
from financial_prefill import SMB_REFERENCE, extract_equity_from_pdf, net_dividend
from brvm_irvm_v2881 import rate_for, calculate, reference_for
from brvm_radar_postgres_v281 import render_page as render_validated_financials
from brvm_radar_sync_v284 import render_synced_panel, render_valuation_reference, get_valuation_prefill
from brvm_radar_valuation_v285 import render_annual_valuation

BASE='https://www.brvm.org'
MARKET=BASE+'/fr/cours-actions/0'
FIN=BASE+'/fr/type-document/etats-financiers'
HEADERS={'User-Agent':'Mozilla/5.0 (compatible; BRVMRadarResearch/1.0)'}
st.set_page_config(page_title='BRVM RADAR | Marché et analyse BRVM',page_icon='📈',layout='wide')
st.markdown("""<style>
:root {--navy:#102544;--teal:#087f8c;}
.block-container{padding-top:1.7rem;max-width:1380px}
h1,h2,h3{color:#102544!important;letter-spacing:-.025em}
section[data-testid="stSidebar"]{background:#102544}
section[data-testid="stSidebar"] *{color:#f2f6fc!important}
div[data-testid="stMetric"]{background:#f2f7fa;border:1px solid #dfe8ef;padding:16px;border-radius:13px}
div[data-testid="stMetricValue"]{color:#102544}
div.stButton>button[kind="primary"],div.stDownloadButton>button[kind="primary"]{background:#087f8c}
[data-testid="stDataFrame"]{border:1px solid #e4ebf1;border-radius:10px}
</style>""",unsafe_allow_html=True)

def number(x):
    s=str(x).strip().replace('\u202f','').replace('\xa0','').replace(' ','').replace('%','').replace(',','.')
    try:return float(s)
    except:return None

@st.cache_data(ttl=900,show_spinner=False)
def load_market():
    r=requests.get(MARKET,headers=HEADERS,timeout=25);r.raise_for_status()
    soup=BeautifulSoup(r.text,'html.parser')
    text=soup.get_text(' ',strip=True)
    m=re.search(r'Dernière mise à jour\s*:\s*(.{0,90}?)\s*Symbole',text,re.I)
    updated=m.group(1) if m else 'Date non déterminée — vérifier la source'
    candidates=[]
    for table in soup.find_all('table'):
        headers=[x.get_text(' ',strip=True).lower() for x in table.find_all('th')]
        if any('symbole' in x for x in headers) and any('volume' in x for x in headers):
            for tr in table.find_all('tr'):
                cells=[x.get_text(' ',strip=True) for x in tr.find_all(['td','th'])]
                if len(cells)>=7 and cells[0].upper()!='SYMBOLE':
                    candidates.append({'Symbole':cells[0],'Société':cells[1],'Volume':number(cells[2]),'Cours veille':number(cells[3]),'Ouverture':number(cells[4]),'Clôture':number(cells[5]),'Variation %':number(cells[6])})
    if not candidates:
        # Fallback: pandas HTML tables when BRVM markup differs
        for df in pd.read_html(io.StringIO(r.text)):
            cols=[str(x).lower() for x in df.columns]
            if any('symbole' in x for x in cols) and any('volume' in x for x in cols):
                if len(df.columns)>=7:
                    for v in df.itertuples(index=False,name=None):
                        candidates.append({'Symbole':str(v[0]),'Société':str(v[1]),'Volume':number(v[2]),'Cours veille':number(v[3]),'Ouverture':number(v[4]),'Clôture':number(v[5]),'Variation %':number(v[6])})
                break
    df=pd.DataFrame(candidates)
    if df.empty:raise ValueError('Structure du tableau BRVM non reconnue. Aucune donnée inventée.')
    df=df.drop_duplicates('Symbole').reset_index(drop=True)
    return df,updated

@st.cache_data(ttl=1800, show_spinner=False)
def publications():
    """Inventaire indicatif des liens publiés sur la rubrique officielle.

    Les sites tiers, les PDF indirects et les pages chargées uniquement en JS
    ne sont pas couverts par cette extraction HTML.
    """
    r = requests.get(FIN, headers=HEADERS, timeout=25)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, 'html.parser')
    result = []
    seen = set()
    for a in soup.select('a[href]'):
        href = a.get('href', '').strip()
        if not href or href.startswith(('#', 'javascript:', 'mailto:')):
            continue
        link = urljoin(FIN, href)
        if not link.startswith(('https://www.brvm.org/', 'http://www.brvm.org/')):
            continue
        label = ' '.join(a.get_text(' ', strip=True).split())
        context = ' '.join(a.parent.get_text(' ', strip=True).split())[:350] if a.parent else label
        blob = (label + ' ' + context + ' ' + link).lower()
        is_pdf = bool(re.search(r'\.pdf(?:[?#]|$)', link, re.I))
        is_financial = any(word in blob for word in (
            'financier', 'financière', 'bilan', 'rapport', 'résultat',
            'trimestriel', 'semestriel', 'annuel', 'activité', 'activite',
            'publication', 'document', 'attestation'
        ))
        if not (is_pdf or is_financial):
            continue
        if link in seen or link.rstrip('/') == FIN.rstrip('/'):
            continue
        seen.add(link)
        result.append({
            'Publication': label or context[:120] or 'Document sans titre',
            'Contexte': context,
            'Type': 'PDF direct' if is_pdf else 'Page / lien',
            'Lien': link,
        })
    return pd.DataFrame(result, columns=['Publication', 'Contexte', 'Type', 'Lien'])

def score_session(df):
    # This is a partial signal, NOT the historic 100-point score.
    out=df.copy()
    out['Valeur échangée estimée']=out['Clôture']*out['Volume']
    out['Activité /50']=out['Valeur échangée estimée'].rank(pct=True).fillna(0)*50
    out['Séance /50']=out['Variation %'].clip(lower=-7.5,upper=7.5).add(7.5).div(15).mul(50)
    out['Signal séance /100']=(out['Activité /50']+out['Séance /50']).round(1)
    return out.sort_values('Signal séance /100',ascending=False)

st.sidebar.title('◈ BRVM RADAR')
st.sidebar.caption('Investment Intelligence · V2.8.9.4 — Data Engine')
menu=st.sidebar.radio('Navigation',['Données validées (PostgreSQL)','Dashboard financier','Vue du marché','Synchronisation BRVM','Radar court terme','Fiche action','Analyse fondamentale','Actualisation T1 / S1 / T3','Valorisation et dividendes','Valeur intrinsèque','Publications financières','Analyser un PDF','Portefeuille','Méthodologie','Informations légales'], key='radar_navigation')
st.sidebar.link_button('Site officiel BRVM',BASE)
st.sidebar.caption('Bêta publique · Aucun compte ni ordre de bourse')
st.title('◈ BRVM RADAR')
st.caption('Bêta publique · Plateforme indépendante de recherche et d’aide à la décision · Données non garanties en temps réel')
st.info('Données issues de pages publiques BRVM lorsque la connexion fonctionne. Vérifiez toujours la date, le volume et le cours sur la source officielle. Ce service n’est pas affilié à la BRVM.')

enabled_series = {}
complements_database_url = None
complements_companies = {}
if menu in ('Fiche action', 'Dashboard financier'):
    from streamlit.errors import StreamlitSecretNotFoundError
    from brvm_publication_series import COMPANIES, render_annual_dashboard, render_client_series

    try:
        enabled_series = {
            ticker: name
            for ticker, (name, option, default, _) in COMPANIES.items()
            if st.secrets.get(option, default) is True
        }
    except StreamlitSecretNotFoundError:
        pass

if menu == 'Fiche action':
    from radar_complements_pilotes import PILOTES, render_complements

    try:
        complements_database_url = st.secrets.get('BRVM_COMPLEMENTS_RECETTE_DATABASE_URL')
    except StreamlitSecretNotFoundError:
        pass
    if complements_database_url:
        complements_companies = {ticker: name for ticker, (name, _) in PILOTES.items()}

if menu in ['Dashboard financier','Vue du marché','Radar court terme','Fiche action','Portefeuille']:
    try: df,updated=load_market()
    except Exception as exc:
        st.error(f'Connexion BRVM indisponible ou format modifié : {exc}')
        st.info('Aucun cours de démonstration ne remplace les cours officiels.')
        if menu == 'Dashboard financier':
            render_annual_dashboard(st, enabled_series)
            st.subheader('V2.8.4 — Historique financier et croissance')
            render_synced_panel(st, title='Données validées indépendantes des cotations', key='v282_offline')
            st.stop()
        if not enabled_series and not (menu == 'Fiche action' and complements_companies):
            st.stop()
        df = pd.DataFrame(columns=['Symbole'])
    else:
        st.caption(f'Dernière mise à jour indiquée par la source : {updated} · {len(df)} titres récupérés')

if menu=='Synchronisation BRVM':
    from brvm_sync_v2894 import render_sync_panel
    render_sync_panel(load_market)

elif menu=='Données validées (PostgreSQL)':
    render_validated_financials(st)

elif menu=='Dashboard financier':
    render_annual_dashboard(st, enabled_series)
    st.divider()
    unified_dashboard_page(df)
    st.divider()
    render_synced_panel(st, title='V2.8.4 — Historique financier et croissance', key='v282_dashboard')

elif menu=='Vue du marché':
    a,b,c,d=st.columns(4)
    a.metric('Titres disponibles',len(df));b.metric('En hausse',int((df['Variation %']>0).sum()));c.metric('En baisse',int((df['Variation %']<0).sum()));d.metric('Valeur échangée estimée',f"{(df['Clôture']*df['Volume']).sum()/1e9:.2f} Md FCFA")
    q=st.text_input('Rechercher un titre ou une société')
    view=df[df['Symbole'].str.contains(q,case=False,na=False)|df['Société'].str.contains(q,case=False,na=False)] if q else df
    st.dataframe(view,use_container_width=True,hide_index=True)
    st.download_button('Télécharger les cotations CSV',view.to_csv(index=False).encode('utf-8-sig'),'brvm_cotations.csv','text/csv')

elif menu=='Radar court terme':
    st.warning('Signal de séance exploratoire : ce classement n’est PAS le BRVM Short-Term Score complet. Il manque notamment les historiques 5/20 séances, volatilité, catalyseurs et liquidité moyenne.')
    ranked=score_session(df)
    st.subheader('Radar de séance — 100 points (provisoire)')
    st.caption('50 points : rang de valeur échangée estimée · 50 points : variation de séance bornée entre −7,5 % et +7,5 %. Ce score ne prédit pas la performance future.')
    st.dataframe(ranked[['Symbole','Société','Clôture','Variation %','Volume','Valeur échangée estimée','Signal séance /100']],use_container_width=True,hide_index=True)
    st.download_button('Exporter le radar CSV',ranked.to_csv(index=False).encode('utf-8-sig'),'brvm_radar_session.csv','text/csv')

elif menu=='Fiche action':
    symbols = set(df['Symbole']).union(enabled_series, complements_companies)
    if not symbols:
        st.info('Aucun titre disponible.')
        st.stop()

    company_names = df.set_index('Symbole')['Société'].to_dict() if not df.empty else {}
    company_names.update({ticker: entry[0] for ticker, entry in COMPANIES.items()})
    action_labels = {
        ticker: f'{ticker} — {company_names[ticker]}' if company_names.get(ticker) else ticker
        for ticker in symbols
    }
    symbol = st.selectbox(
        'Action', sorted(symbols), format_func=action_labels.__getitem__, key='radar_action',
    )
    quotes = df.loc[df['Symbole'].eq(symbol)]
    if quotes.empty:
        st.subheader(enabled_series.get(symbol) or complements_companies[symbol])
        st.info(f'Cotation de séance indisponible pour {symbol}.')
    else:
        row = quotes.iloc[0]
        st.subheader(row['Société'])
        close, change, volume = st.columns(3)
        close.metric('Cours de clôture', f"{row['Clôture']:,.0f} FCFA")
        change.metric('Variation séance', f"{row['Variation %']:+.2f}%")
        volume.metric('Volume', f"{row['Volume']:,.0f}")

    if symbol in enabled_series:
        render_client_series(st, ticker=symbol)
    render_complements(st, symbol, complements_database_url)
    render_synced_panel(st, ticker=symbol, title='V2.8.4 — Données financières de cette action', key='v282_fiche')
    st.info('Le score Opportunity et la valorisation intrinsèque restent soumis à des données complémentaires vérifiées.')

elif menu=='Publications financières':
    st.subheader('Publications financières officielles')
    st.write('Consultez les états financiers, rapports et communiqués directement sur le site officiel de la BRVM. La pagination permet de retrouver les publications antérieures, notamment SMB.')
    st.link_button('📄 Consulter les rapports financiers BRVM',
                   'https://www.brvm.org/fr/type-document/etats-financiers?page=1',
                   use_container_width=True)
    st.caption('Lien externe : le contenu et les téléchargements sont gérés par la BRVM.')

elif menu=='Actualisation T1 / S1 / T3':
    st.subheader('V1.6 — Indicateurs actualisés sur 12 mois glissants (TTM)')
    st.caption('Les données intermédiaires sont généralement cumulées depuis janvier. Le moteur évite de multiplier les bénéfices trimestriels par quatre.')
    st.link_button('Rapports officiels SMB — BRVM','https://www.brvm.org/fr/rapports-societe-cotes/smb')
    from interim_engine import compute_ttm, extract_interim
    period=st.selectbox('Dernière période disponible',['T3','S1','T1'])
    year=st.number_input('Année du rapport intermédiaire',min_value=2010,max_value=2100,value=2026,step=1)
    uploaded=st.file_uploader('Rapport intermédiaire officiel PDF (facultatif)',type=['pdf'],key='v16_pdf')
    if uploaded:
        unit=st.selectbox('Unité déclarée dans le rapport',['FCFA','millions FCFA'])
        try:
            found=extract_interim(uploaded.getvalue(),period,int(year),unit)
            if found.empty:st.warning('Aucune ligne reconnue avec assez de certitude. Saisis les montants vérifiés dans le rapport ci-dessous.')
            else:
                st.info('Extraction candidate : vérifier les montants et les colonnes avec le PDF avant de les recopier.')
                st.dataframe(found,hide_index=True,use_container_width=True)
        except Exception as exc:st.warning('Lecture PDF non concluante : '+str(exc))
    st.markdown('#### Calcul contrôlé — montants en millions FCFA')
    st.caption('Renseigner les montants publiés, en distinguant exercice annuel N−1, cumul intermédiaire N et cumul intermédiaire N−1.')
    c1,c2,c3=st.columns(3)
    with c1: annual=st.number_input('Résultat net annuel N−1',value=13075.0,step=1.0)
    with c2: current=st.number_input('Résultat net cumul '+str(year),value=8903.818691 if period=='T3' and year==2026 else 0.0,step=1.0)
    with c3: prior=st.number_input('Résultat net cumul '+str(year-1),value=5687.235678 if period=='T3' and year==2026 else 0.0,step=1.0)
    shares=st.number_input('Nombre d’actions vérifié',min_value=1,value=7795200,step=100)
    quote=st.number_input('Cours daté (FCFA/action ; 0 = absent)',min_value=0.0,value=0.0,step=50.0)
    date_quote=st.date_input('Date du cours de référence') if quote>0 else None
    verified=st.checkbox('Je confirme que les trois résultats nets sont cumulés sur les périodes correctes et que les unités sont cohérentes.',key='v16_verified')
    if st.button('Actualiser BPA et PER TTM',key='v16_compute'):
        if not verified:st.error('Vérification préalable des périodes et montants requise.')
        else:
            try:
                r=compute_ttm(annual*1_000_000,current*1_000_000,prior*1_000_000,shares,quote or None)
                a,b,c=st.columns(3)
                a.metric('Résultat net TTM',f"{r['Résultat net TTM (FCFA)']/1_000_000:,.2f} M FCFA")
                b.metric('BPA TTM',f"{r['BPA TTM (FCFA)']:,.2f} FCFA")
                c.metric('PER TTM',f"{r['PER TTM']:.2f}x" if r['PER TTM'] is not None else 'Cours requis')
                if r['Variation période (%)'] is not None:st.metric('Variation du résultat net cumulé',f"{r['Variation période (%)']:+.1f} %")
                st.caption('PER historique TTM = cours daté / BPA TTM ; non applicable si BPA ≤ 0. Les données sont déclarées par l’utilisateur, pas certifiées par le moteur.')
                out=pd.DataFrame([{'Société':'SMB (exemple à adapter)','Période':period,'Année':year,'Cours date':str(date_quote) if date_quote else '',**r}])
                st.download_button('Exporter les indicateurs TTM CSV',out.to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_v16_ttm.csv','text/csv')
            except Exception as exc:st.error('Calcul impossible : '+str(exc))
    st.warning('La V1.6 ne recalcule pas automatiquement le FCFE/DCF à partir des seuls rapports d’activité : il faut des flux de trésorerie intermédiaires complets et vérifiés.')

elif menu=='Valorisation et dividendes':
    st.subheader('V2.8.8.7 — Valorisation, dividendes et fonds propres')
    st.caption('Références annuelles par société. Les cours et nombres d’actions doivent être vérifiés à leur date de référence.')
    soc=st.text_input('Société / symbole',value='SMB')
    is_smb=soc.strip().upper() in ('SMB','SMBC')
    ref=SMB_REFERENCE if is_smb else {}
    render_valuation_reference(st, 'SMBC' if is_smb else soc.strip().upper())
    ticker_pg = 'SMBC' if is_smb else soc.strip().upper()
    # V2.8.7.4 : isoler les widgets par émetteur, plutôt que recycler
    # les mêmes clés Streamlit pour SMBC, BOAB et les autres titres.
    def valuation_key(field):
        return f'v2874_{ticker_pg}_{field}'

    company_changed = st.session_state.get('v286_form_ticker') != ticker_pg
    if company_changed:
        st.session_state.pop('v286_apply_pending', None)
        st.session_state['v286_form_ticker'] = ticker_pg
        st.session_state['v284_last_prefill'] = ''
    st.markdown('### V2.8.4 — Préremplissage contrôlé depuis PostgreSQL')
    st.caption('Les données annuelles VALIDATED sont récupérées en lecture seule. Les cours, actions, TTM, dividendes et hypothèses restent à renseigner ou confirmer séparément.')
    if st.button('Rechercher les données financières validées', key='v284_rechercher'):
        st.session_state['v284_reference'] = get_valuation_prefill(st, ticker_pg)
        st.session_state['v284_reference_ticker'] = ticker_pg
    # V2.8.8 : charger automatiquement les observations VALIDATED lors
    # du changement de société, sans réécrire les champs à chaque rerun.
    if company_changed:
        try:
            auto_ref = get_valuation_prefill(st, ticker_pg)
            if auto_ref:
                st.session_state['v284_reference'] = auto_ref
                st.session_state['v284_reference_ticker'] = ticker_pg
                for field in ('annual', 'previous', 'equity', 'prior_equity'):
                    if auto_ref.get(field) is not None:
                        st.session_state[valuation_key(field)] = float(auto_ref[field])
                st.session_state['v284_last_prefill'] = f'{ticker_pg} — exercice {auto_ref["year"]} (automatique)'
        except Exception as exc:
            st.warning(f'Préremplissage automatique indisponible : {exc}')
    reference_pg = st.session_state.get('v284_reference') if st.session_state.get('v284_reference_ticker') == ticker_pg else None
    if reference_pg:
        st.success(f"Données annuelles disponibles : {reference_pg['ticker']} — {reference_pg['year']} et {reference_pg['previous_year']}.")
        st.caption('Qualité des montants : « précision non attestée » signifie que la base ne confirme pas le niveau exact d’arrondi, et non que le montant est nécessairement erroné.')
        for nom, precision in reference_pg['precision'].items():
            if precision == 'ROUNDED_MILLION':
                st.caption(f'{nom} : arrondi au million FCFA.')
            elif precision == 'EXACT_OR_UNSPECIFIED':
                st.caption(f'{nom} : précision exacte non attestée par les métadonnées.')
        if st.button('Préremplir les champs annuels disponibles', key='v284_appliquer'):
            mapping = {'annual':valuation_key('annual'),'previous':valuation_key('previous'),
                       'equity':valuation_key('equity'),'prior_equity':valuation_key('prior_equity')}
            for src, widget_key in mapping.items():
                if reference_pg.get(src) is not None:
                    st.session_state[widget_key] = float(reference_pg[src])
            st.session_state['v284_last_prefill'] = f"{ticker_pg} — exercice {reference_pg['year']}"
            st.success('Champs annuels disponibles préremplis. Vérifier avant calcul.')
    else:
        st.info('Clique sur « Rechercher » pour récupérer les références validées de cette société.')
    if st.session_state.get('v284_last_prefill'):
        st.caption('Dernier préremplissage : ' + st.session_state['v284_last_prefill'])

    # V2.8.7.5 — référentiel des fiches émetteurs, invisible pour l'investisseur.
    # Les URLs sont maintenues dans le code et non demandées au client.
    BRVM_ISSUER_PROFILES = {
        'SMBC': 'https://www.brvm.org/fr/emetteurs/societes-cotees/societe-multinationale-de-bitume-de-cote-divoire-smb',
        'BOAB': 'https://www.brvm.org/fr/emetteurs/societes-cotees/bank-africa-benin',
    }
    profile_key = f'v2865_profile_{ticker_pg}'
    if ticker_pg in BRVM_ISSUER_PROFILES and not str(st.session_state.get(profile_key) or '').strip():
        st.session_state[profile_key] = BRVM_ISSUER_PROFILES[ticker_pg]

    # V2.8.8.3 : afficher explicitement la référence active et sa provenance.
    # L'extraction historique de la fiche reste visible pour l'audit, jamais
    # une instruction de remplacement du nombre d'actions utilisé.
    from brvm_sources_v2883 import share_reference, dividend_reference
    from brvm_sources_v2884 import notice_for, estimate_net_from_notice
    active_share_ref = share_reference(ticker_pg)
    if active_share_ref:
        st.info(f"Référence active du capital — {ticker_pg} : {active_share_ref['shares']:,} actions "
                f"(date de référence : {active_share_ref['as_of']}). "
                'Une fiche historique peut afficher un autre nombre : elle ne remplace pas la référence active.')
        st.caption('Justificatif capital : ' + active_share_ref['source'])
    # La fiche émetteur peut être ancienne : son extraction reste consultable,
    # mais ne doit pas apparaître comme une validation obligatoire du capital actif.
    if active_share_ref and ticker_pg in ('BOAB', 'SMBC'):
        with st.expander('Audit : fiche émetteur historique et extraction du marché', expanded=False):
            st.caption('Les demandes de confirmation ci-dessous concernent uniquement la '
                       'référence extraite de la fiche historique, et non le nombre '
                       'd’actions actif retenu pour la valorisation.')
            render_annual_valuation(st, ticker_pg)
    else:
        render_annual_valuation(st, ticker_pg)

    # V2.8.9.1 : lecture groupée des cours officiels, sans écraser un cours
    # déjà renseigné. La synchronisation s'effectue au changement de titre.
    if company_changed:
        try:
            from brvm_sync_v2891 import sync_quotes, quote_for
            sync_quotes(load_market)
            batch_quote=quote_for(ticker_pg)
            if batch_quote and float(batch_quote.get('price') or 0)>0:
                st.session_state.setdefault(f'v286_price_{ticker_pg}', {
                    'price_xof':float(batch_quote['price']),
                    'date':batch_quote['source_date'],
                    'url':batch_quote['url']})
        except Exception as exc:
            st.caption(f'Synchronisation groupée indisponible : {exc}. '
                       'Les cours précédemment mémorisés restent conservés.')

    # V2.8.8.7 : dernier cours officiel positif, isolé par émetteur.
    # Une extraction absente ou égale à zéro ne doit jamais effacer un cours connu.
    # Ne pas réécrire le widget à chaque rerun : préserver les corrections manuelles.
    price_key = valuation_key('price')
    price_snapshot_key = valuation_key('last_official_price')
    # V2.8.8.8 : la navigation ne doit pas exiger un clic manuel dans
    # l'audit pour initialiser le cours. Charger le BOC officiel à l'entrée
    # sur un émetteur, puis conserver la référence par société.
    # Une extraction échouée ne doit jamais effacer une référence positive.
    if company_changed and ticker_pg in ('SMBC', 'BOAB'):
        try:
            from brvm_market_v286 import get_official_market_price
            with st.spinner(f'Lecture du dernier BOC officiel pour {ticker_pg}…'):
                fresh_market = get_official_market_price(ticker_pg)
            if float(fresh_market.get('price_xof') or 0) > 0:
                st.session_state[f'v286_price_{ticker_pg}'] = fresh_market
        except Exception as exc:
            st.caption(f'BOC {ticker_pg} non récupéré automatiquement : {exc}. '
                       'Le dernier cours mémorisé reste prioritaire.')

    official_market = st.session_state.get(f'v286_price_{ticker_pg}')
    if isinstance(official_market, dict):
        try:
            candidate_price = float(official_market.get('price_xof') or 0)
        except (ValueError, TypeError):
            candidate_price = 0.0
        if candidate_price > 0:
            candidate_date = str(official_market.get('date') or '')
            candidate_url = str(official_market.get('url') or '')
            snapshot = {'price': candidate_price, 'date': candidate_date, 'url': candidate_url}
            old_snapshot = st.session_state.get(price_snapshot_key)
            if old_snapshot != snapshot:
                st.session_state[price_snapshot_key] = snapshot
                # Appliquer un nouveau cours officiel seulement si le champ n'a
                # pas été modifié manuellement depuis la précédente référence.
                previous_auto = st.session_state.get(valuation_key('last_auto_price'))
                if price_key not in st.session_state or (
                    previous_auto is not None and st.session_state[price_key] == previous_auto
                ) or st.session_state.get(price_key) == 0:
                    st.session_state[price_key] = candidate_price
                    st.session_state[valuation_key('last_auto_price')] = candidate_price
                    st.session_state[valuation_key('price_date')] = candidate_date
                    st.session_state[valuation_key('price_source')] = candidate_url
                    if candidate_date:
                        try:
                            st.session_state[valuation_key('date')] = datetime.fromisoformat(candidate_date).date()
                        except (ValueError, TypeError):
                            pass
    # Restaurer une référence positive après disparition de la clé du widget
    # (navigation Streamlit), sans transformer un cours ancien en cours actuel.
    saved_price = st.session_state.get(price_snapshot_key)
    if price_key not in st.session_state and isinstance(saved_price, dict) and saved_price.get('price', 0) > 0:
        st.session_state[price_key] = float(saved_price['price'])
        st.session_state[valuation_key('last_auto_price')] = float(saved_price['price'])
        st.session_state[valuation_key('price_date')] = saved_price.get('date', '')
        st.session_state[valuation_key('price_source')] = saved_price.get('url', '')
        if saved_price.get('date'):
            try:
                st.session_state[valuation_key('date')] = datetime.fromisoformat(saved_price['date']).date()
            except (ValueError, TypeError):
                pass
    if isinstance(saved_price, dict) and saved_price.get('price', 0) > 0:
        st.caption(f"Dernier cours officiel mémorisé pour {ticker_pg} : "
                   f"{saved_price['price']:,.0f} FCFA — séance {saved_price.get('date') or 'non datée'}. "
                   "Référence de session, non garantie en temps réel.")
    elif not st.session_state.get(price_key):
        st.warning('Aucun cours officiel positif disponible pour cette société dans cette session. '
                   'Vérifier la cotation BRVM avant tout calcul utilisant le cours.')

    # V2.8.8 : snapshot BRVM récent documenté pour BOAB.
    # Ne pas laisser la fiche de 2015 écraser ce nombre plus récent.
    # Ce snapshot devra être remplacé par un connecteur de capitalisations
    # avec vérification quotidienne et journal des opérations sur capital.
    if ticker_pg == 'BOAB':
        # Initialisation une seule fois : une saisie manuelle reste prioritaire
        # lors des reruns. La référence n'est pas une synchronisation en direct.
        shares_key = valuation_key('shares')
        if shares_key not in st.session_state:
            st.session_state[shares_key] = int(active_share_ref['shares']) if active_share_ref else 40561048
            st.session_state[valuation_key('shares_source')] = (
                str(active_share_ref['source']) if active_share_ref else
                'BRVM — capitalisations / opération sur capital 2024 ; référence de contrôle 13/11/2026'
            )
            st.session_state[valuation_key('applied')] = True
        st.info('BOAB : référence de valorisation 40 561 048 actions. '
                'La fiche historique au 31/12/2015 (1 007 268 actions) est conservée '
                'pour audit et ne remplace pas cette référence. '
                'La synchronisation automatique du capital reste à développer.')

    # V2.8.8.7 : SMB utilise sa référence active documentée, et non une
    # confirmation de la fiche historique à chaque visite.
    if ticker_pg == 'SMBC' and active_share_ref:
        active_key = valuation_key('shares')
        if active_key not in st.session_state:
            st.session_state[active_key] = int(active_share_ref['shares'])
            st.session_state[valuation_key('shares_source')] = str(active_share_ref['source'])
            st.session_state[valuation_key('applied')] = True
        st.caption('SMB : référence active préremplie ; vérifier les opérations sur capital '
                   'postérieures avant une décision d’investissement.')

    # Une valeur historique n'alimente le formulaire qu'après vérification
    # explicite des opérations sur capital.
    official_shares = st.session_state.get(f'v286_shares_{ticker_pg}')
    if (ticker_pg not in ('BOAB', 'SMBC') and isinstance(official_shares, dict)
            and official_shares.get('shares')
            and st.session_state.get(f'v286_confirm_{ticker_pg}')):
        st.session_state[valuation_key('shares')] = int(official_shares['shares'])
        shares_url = str(official_shares.get('url') or '')
        reference_date = str(official_shares.get('reference_date') or 'non précisée')
        st.session_state[valuation_key('shares_source')] = (
            f'{shares_url} — référence {reference_date}'
        )
        st.session_state[valuation_key('applied')] = True
    if st.session_state.get(f'v286_shares_{ticker_pg}'):
        item = st.session_state[f'v286_shares_{ticker_pg}']
        if ticker_pg not in ('BOAB', 'SMBC'):
            st.caption(f"Actions extraites pour {ticker_pg} : {int(item['shares']):,} — référence {item.get('reference_date', 'non précisée')} ; transfert au formulaire soumis à confirmation.")
        else:
            st.caption(f"Fiche historique BOAB (audit uniquement) : {int(item['shares']):,} actions — référence {item.get('reference_date', 'non précisée')} ; sans transfert au formulaire.")
    # Appliquer les valeurs documentées avant la création des widgets Streamlit.
    if st.session_state.get('v286_apply_pending') == ticker_pg:
        st.session_state['v286_apply_pending'] = None
        market = st.session_state.get(f'v286_price_{ticker_pg}')
        shares_data = st.session_state.get(f'v286_shares_{ticker_pg}')
        if ticker_pg not in ('BOAB', 'SMBC') and market and shares_data and st.session_state.get(f'v286_confirm_{ticker_pg}'):
            st.session_state[valuation_key('price')] = float(market['price_xof'])
            st.session_state[valuation_key('shares')] = int(shares_data['shares'])
            st.session_state[valuation_key('price_date')] = str(market['date'])
            st.session_state[valuation_key('date')] = datetime.fromisoformat(str(market['date'])).date()
            st.session_state[valuation_key('price_source')] = str(market['url'])
            # Une fiche HTML BRVM fournit une date de référence, pas de page PDF.
            # Ne jamais accéder directement à shares_data['pdf_page'].
            shares_url = str(shares_data.get('url') or '')
            if shares_data.get('pdf_page') is not None:
                shares_provenance = f"{shares_url} — page PDF {shares_data['pdf_page']}"
            elif shares_data.get('reference_date'):
                shares_provenance = f"{shares_url} — référence {shares_data['reference_date']}"
            else:
                shares_provenance = shares_url + ' — date de référence non précisée'
            st.session_state[valuation_key('shares_source')] = shares_provenance
            st.session_state[valuation_key('applied')] = True
            st.success('Cours et nombre d’actions reportés dans les champs de valorisation ci-dessous.')

    if is_smb:
        st.info('Référence SMB : capitaux propres 2025 = 42 913 millions FCFA ; 2024 = 35 294 millions FCFA. Les dividendes doivent être rapprochés de l’avis officiel de distribution.')
    pdf=st.file_uploader('Facultatif : importer un bilan PDF pour détecter les capitaux propres',type=['pdf'],key='equity_pdf')
    detected=None
    if pdf is not None:
        try:
            detected=extract_equity_from_pdf(pdf.getvalue())
            if detected: st.success(f"Capitaux propres détectés (page {detected['page']}) : {detected['equity_m']:,.0f} et {detected['prior_equity_m']:,.0f} millions FCFA. Vérifier les colonnes et unités du PDF.")
            else: st.warning('Ligne CAPITAUX PROPRES non reconnue : renseigner les montants manuellement.')
        except Exception as exc: st.warning(f'Extraction PDF impossible : {exc}')
    a,b=st.columns(2)
    with a:
        price=st.number_input('Cours (FCFA)',min_value=0.0,value=0.0,step=50.0,key=valuation_key('price'))
        if price == 0:
            st.caption('Cours absent : les ratios dépendant du prix resteront indisponibles.')
        date=st.date_input('Date du cours',value=st.session_state.get(valuation_key('date'), 'today'),key=valuation_key('date')) if price>0 else None
        shares=st.number_input('Nombre d’actions (à vérifier)',min_value=0,value=int(ref.get('shares',0)),step=100,key=valuation_key('shares'),help='0 signifie non renseigné. Ne pas utiliser les actions d’une autre société.')
        ttm=st.number_input('Résultat net TTM (millions FCFA) — à renseigner séparément',value=0.0,step=1.0,key=valuation_key('ttm'))
        annual=st.number_input('Résultat net dernier exercice (millions FCFA)',value=float(ref.get('net_income_m',0.0)),step=1.0,key=valuation_key('annual'))
        previous=st.number_input('Résultat net exercice précédent (millions FCFA ; 0 si absent)',value=8698.0 if is_smb else 0.0,step=1.0,key=valuation_key('previous'))
    with b:
        equity=st.number_input('Capitaux propres dernière clôture (millions FCFA)',value=float(detected['equity_m'] if detected else ref.get('equity_m',0.0)),step=1.0,key=valuation_key('equity'))
        prior_equity=st.number_input('Capitaux propres clôture précédente (millions FCFA)',value=float(detected['prior_equity_m'] if detected else ref.get('prior_equity_m',0.0)),step=1.0,key=valuation_key('prior_equity'))
        # V2.8.8.1 : moteur fiscal isolé, sans modifier les ratios existants.
        # Le dividende officiel NET est prioritaire et n'est jamais retaxé.
        profile=st.selectbox(
            'Qualité fiscale',
            ['Personne physique', 'Personne morale'],
            key=valuation_key('profile'))
        investor_type = 'physical' if profile == 'Personne physique' else 'legal'
        suggested_rate = rate_for(ticker_pg, investor_type)
        ref_div = reference_for(ticker_pg)
        official_div_ref = dividend_reference(ticker_pg)
        notice = notice_for(ticker_pg)
        if notice:
            kind_label = ('net explicitement annoncé' if notice['amount_kind'] == 'NET_EXPLICIT'
                          else 'montant annoncé (brut/net non explicitement qualifié)')
            st.caption(f"Avis {notice['notice_id']} — exercice {notice['fiscal_year']} : "
                       f"{notice['announced_per_share']:g} FCFA/action — {kind_label}.")
            st.caption('Source : ' + notice['source_label'])
            if notice.get('source_url'):
                st.link_button('Voir la source BRVM du dividende', notice['source_url'])
            if ticker_pg == 'SMBC':
                st.info('Avis BRVM n°261-2026 : 800 FCFA/action annoncés ; IRVM 12 % '
                        '(personnes physiques) ou 10 % (personnes morales). '
                        'Le net calculé (704 ou 720 FCFA) est une estimation fiscale, '
                        'et non un montant net explicitement publié par cet avis.')
        # V2.8.8.2 : Streamlit peut supprimer l'état d'un widget lorsqu'on
        # quitte cette page, tout en conservant notre ancien indicateur div_init.
        # Réamorcer uniquement si la clé du champ n'existe plus. Ne jamais
        # écraser une saisie manuelle présente (y compris une valeur de zéro).
        dividend_widget_key = valuation_key('official_net')
        if ref_div and dividend_widget_key not in st.session_state:
            st.session_state[dividend_widget_key] = float(ref_div['net'])
        official_net=st.number_input(
            'Dividende net publié (FCFA/action ; 0 si non disponible)',
            min_value=0.0, value=0.0, step=1.0,
            key=valuation_key('official_net'))
        gross=st.number_input(
            'Dividende brut par action (FCFA ; 0 si non disponible)',
            min_value=0.0, value=float(ref.get('dividend_gross',0.0)),
            step=10.0, key=valuation_key('gross'))
        # Ne pas écraser une correction manuelle du taux au rerun.
        rate_key=valuation_key('tax')
        rate_context_key=valuation_key('tax_context')
        context=(ticker_pg, investor_type)
        if st.session_state.get(rate_context_key) != context:
            st.session_state[rate_key] = float(suggested_rate) if suggested_rate is not None else 0.0
            st.session_state[rate_context_key] = context
        tax=st.number_input(
            'IRVM (%) — taux de travail à vérifier',
            min_value=0.0,max_value=100.0,step=0.5,key=rate_key)
        rate_available = suggested_rate is not None
        if official_net > 0:
            net = float(official_net)
            st.success('Dividende net repris tel quel : aucune seconde retenue IRVM.')
            if ref_div:
                st.caption(ref_div['source']+' — '+ref_div['status'])
        elif gross > 0 and rate_available:
            net = calculate(gross=gross, rate=tax)
            st.caption('Net estimé depuis le brut, selon le taux IRVM de travail.')
        else:
            net = None
            st.warning('Dividende net indisponible : renseigner un net publié ou un brut avec taux documenté.')
        st.metric('Dividende net par action',f'{net:,.2f} FCFA' if net is not None else 'N/D')
        if not rate_available:
            st.caption('Aucun taux automatique validé pour cette catégorie fiscale.')
        source=st.text_input('Source du rapport financier',value=ref.get('financial_source',''),key=valuation_key('financial_source'))
        dividend_source=st.text_input('Source du dividende / avis de paiement',
            value=((notice.get('source_url') or notice['source_label']) if notice else (ref_div['source'] if ref_div else ref.get('dividend_source',''))),
            key=valuation_key('dividend_source'))
    if st.session_state.get(valuation_key('applied')):
        st.caption('Source officielle du cours : ' + st.session_state.get(valuation_key('price_source'),'Non disponible'))
        st.caption('Source officielle du nombre d’actions : ' + st.session_state.get(valuation_key('shares_source'),'Non disponible'))
    st.caption('Le net publié prime et ne subit aucune seconde retenue. Le brut documenté sert au taux de distribution. La résidence fiscale est hors du calcul standard ; des obligations complémentaires peuvent exister.')
    st.markdown('### Historique des dividendes — cinq ans')
    st.caption('Importer un CSV avec Année et Dividende brut (FCFA/action) ; facultativement Dividende net ou IRVM (%). Aucun historique n’est inventé si les avis de paiement manquent.')
    div_history=st.file_uploader('Historique des dividendes CSV',type=['csv'],key='dividend_history_v173')
    if div_history is not None:
        try:
            import io
            df_div=pd.read_csv(io.BytesIO(div_history.getvalue()),sep=None,engine='python',encoding='utf-8-sig')
            render_dividend_history(df_div,default_tax=tax)
        except Exception as exc: st.error('Historique de dividendes non exploitable : '+str(exc))
    elif is_smb:
        st.info('Historique SMB documenté préchargé ; les montants bruts non vérifiés restent vides.')
        st.info('SMB 2025 : avis BRVM n°261-2026 annonçant 800 FCFA/action sans qualification explicite brut/net ; net estimé à 704 FCFA pour une personne physique au taux de 12 %.')
        render_dividend_history(smb_dividend_history(), default_tax=tax)

    render_live_dividends(key="valuation")

    checked=st.checkbox('Je confirme les unités, les périodes, les données financières, le nombre d’actions et la fiscalité appliquée.')
    if st.button('Calculer les indicateurs',type='primary'):
        if not checked: st.error('Veuillez confirmer les données avant calcul.')
        elif price <= 0: st.error('Cours officiel daté requis pour les ratios PER, PBR et rendement.')
        elif shares <= 0: st.error('Nombre d’actions non renseigné pour cette société.')
        elif ttm <= 0: st.error('Renseigne et vérifie un résultat net TTM positif. Le résultat annuel ne remplace pas automatiquement le TTM.')
        elif net is None: st.error('Dividende net non déterminé : calcul des indicateurs suspendu pour éviter un rendement trompeur.')
        else:
            try:
                r=compute_indicators(price=price or None,shares=shares,earnings_ttm=ttm*1e6,
                    equity=equity*1e6 if equity else None,dividend_gross=gross,dividend_net=net,
                    earnings_annual=annual*1e6,earnings_previous=previous*1e6 if previous else None,
                    equity_previous=prior_equity*1e6 if prior_equity else None)
                st.caption(f'Société : {soc} · Date cours : {date or "non renseignée"} · Source : {source or "non précisée"} · Dividende : {dividend_source or "non précisée"}')
                cols=st.columns(4)
                for i,k in enumerate(['BPA TTM','PER TTM','VMC par action','PBR']):
                    v=r[k]; cols[i].metric(k,f'{v:,.2f}' if v is not None else 'N/D')
                st.dataframe(pd.DataFrame([{'Indicateur':k,'Valeur':v} for k,v in r.items()]),hide_index=True,use_container_width=True)
                st.markdown('### Interprétation des indicateurs de valorisation')
                st.caption('Seuils issus du tableau de référence fourni : ils ne sont pas encore calibrés statistiquement sur la BRVM. Une lecture favorable ne constitue pas une recommandation d’achat.')
                with st.expander('Adapter les seuils de la grille (facultatif)'):
                    thresholds={}
                    for metric, (lower, upper) in DEFAULT_THRESHOLDS.items():
                        x,y=st.columns(2)
                        with x: lo=st.number_input(f'{metric} — borne basse',min_value=0.01,value=lower,step=0.1,key='v172_low_'+metric)
                        with y: hi=st.number_input(f'{metric} — borne haute',min_value=0.02,value=upper,step=0.1,key='v172_high_'+metric)
                        thresholds[metric]=(lo,hi)
                try:
                    readings=interpret_valuation(r,price,thresholds)
                    st.dataframe(pd.DataFrame(readings),hide_index=True,use_container_width=True)
                    st.download_button('Exporter les interprétations CSV',pd.DataFrame(readings).to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_interpretations_v172.csv','text/csv',key='v172_export')
                    available=[x for x in readings if x['Valeur'] is not None]
                    if len(available)<4:st.info('Certains ratios ne sont pas interprétables : vérifier cours, BPA TTM et capitaux propres.')
                    st.info('Le RVC (PER × PBR) est corrélé aux deux ratios : il ne constitue pas une troisième preuve indépendante. Les banques et les sociétés industrielles doivent être comparées à des références sectorielles distinctes.')
                except ValueError as err:st.warning('Seuils à corriger : '+str(err))
                st.download_button('Exporter les indicateurs CSV',pd.DataFrame([{'Société':soc,'Date cours':str(date) if date else '', 'Source':source,'Source dividende':dividend_source,'Profil fiscal':profile,'IRVM %':tax,**r}]).to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_indicateurs_v171.csv','text/csv')
                st.caption('PER et PBR sont descriptifs, pas des preuves automatiques de sous-valorisation. Le ROE utilise la moyenne des capitaux propres ; le taux de distribution utilise le dividende brut.')
            except Exception as exc: st.error('Calcul impossible : '+str(exc))

elif menu=='Analyser un PDF':
    st.subheader('Extraction des états financiers — laboratoire')
    st.info('Les tableaux extraits sont des candidats à vérifier, pas des données comptables certifiées. Les PDF scannés nécessitent une reconnaissance OCR externe.')
    uploaded=st.file_uploader('Importer un rapport financier PDF (25 Mo, 100 pages maximum)',type=['pdf'])
    if uploaded:
        try:
            overview,extracted=extract_pdf(uploaded.getvalue())
            st.markdown('#### Diagnostic du document')
            st.dataframe(overview,hide_index=True,use_container_width=True)
            st.metric('Tableaux candidats',len(extracted))
            if not extracted:
                st.warning('Aucun tableau lisible reconnu. Vérifiez si le rapport est un scan. Essayez un PDF natif ou une extraction manuelle contrôlée.')
            else:
                st.download_button('📥 Exporter tous les tableaux en Excel',tables_excel(extracted),
                                   file_name='brvm_extraction_a_verifier.xlsx',
                                   mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                for i,item in enumerate(extracted[:40]):
                    with st.expander(f"Page {item['page']} · Tableau {i+1} · {item['method']}"):
                        st.dataframe(item['data'],hide_index=True,use_container_width=True)
                        st.download_button('Exporter CSV',item['data'].to_csv(index=False,header=False,sep=';').encode('utf-8-sig'),
                                           file_name=f"tableau_page_{item['page']}_{i+1}.csv",mime='text/csv',key=f'extract_{i}')
                if len(extracted)>40: st.caption('40 premiers tableaux affichés ; export Excel limité à 80 tableaux.')
            st.warning('Contrôlez les signes, unités (FCFA, milliers, millions), années, lignes et colonnes avec le PDF original.')
        except Exception as exc: st.error(f'Extraction impossible : {exc}')

elif menu=='Analyse fondamentale':
    st.subheader('Analyse fondamentale — collecte assistée depuis la BRVM')
    st.caption('Sélectionnez une société : aucun chiffre à saisir pour rechercher les publications. Les chiffres extraits restent soumis à vérification des unités et des périodes.')
    ticker=st.text_input('Symbole ou nom présent dans le titre des publications',value='SMB')
    pages=st.slider('Pages de publications à parcourir',1,8,4)
    if st.button('🔎 Rechercher les rapports officiels',type='primary'):
        try:
            with st.spinner('Recherche sur les pages publiques BRVM…'):
                st.session_state['auto_results']=discover(ticker,pages=pages)
                st.session_state.pop('auto_tables',None)
            st.success(f"{len(st.session_state['auto_results'])} liens candidats détectés. Ce n'est pas une garantie d'exhaustivité.")
        except Exception as exc:
            st.error(f'Recherche impossible : {exc}')
    results=st.session_state.get('auto_results',[])
    if results:
        st.dataframe(pd.DataFrame(results),hide_index=True,use_container_width=True,column_config={'URL':st.column_config.LinkColumn('Ouvrir la publication'),'Page source':st.column_config.LinkColumn('Source')})
        pdfs=[x for x in results if x['PDF']]
        if pdfs:
            chosen=st.selectbox('Choisir un PDF officiel à examiner',range(len(pdfs)),format_func=lambda i:pdfs[i]['Titre'][:110]+' · '+pdfs[i]['URL'].split('/')[-1][:45])
            if st.button('📥 Lire et extraire les tableaux du PDF sélectionné'):
                try:
                    with st.spinner('Téléchargement et lecture du rapport…'):
                        raw=download_pdf(pdfs[chosen]['URL'])
                        overview,tables=extract_pdf(raw)
                        st.session_state['auto_tables']={'source':pdfs[chosen]['URL'],'overview':overview,'tables':tables,'candidates':candidates_from_tables(tables),'structured':extract_structured(raw)}
                    st.success('Lecture terminée : consultez les résultats ci-dessous.')
                except Exception as exc: st.error(f'Extraction impossible : {exc}')
        else:
            st.info('Aucun PDF direct détecté. Ouvrez la publication officielle ; certains téléchargements sont générés dynamiquement.')
    extracted=st.session_state.get('auto_tables')
    if extracted:
        st.caption('Document source : '+extracted['source'])
        st.metric('Tableaux candidats',len(extracted['tables']))
        detailed, indicators, checks = extracted.get('structured',(pd.DataFrame(),pd.DataFrame(),pd.DataFrame()))
        if not indicators.empty:
            st.markdown('### États financiers structurés — extraction expérimentale')
            st.caption('Montants et années détectés depuis la position des textes dans le PDF. Les chiffres ne sont pas certifiés.')
            st.dataframe(indicators,hide_index=True,use_container_width=True)
            st.download_button('📥 Télécharger les indicateurs (CSV)',indicators.to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_indicateurs_extraits.csv','text/csv',key='structured_csv')
            fundamentals, ratios_table, analysis = fundamental_analysis(indicators)
            if not fundamentals.empty:
                st.markdown('### Analyse fondamentale calculée automatiquement')
                st.caption('Données en millions FCFA. Les ratios sont dérivés uniquement des valeurs extraites, avec renvoi à la page source. Vérifiez les chiffres avant toute décision.')
                st.dataframe(fundamentals,hide_index=True,use_container_width=True)
                st.download_button('Exporter les états financiers normalisés CSV',fundamentals.to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_etats_normalises.csv','text/csv',key='fundamental_export')
                st.markdown('### Dashboard financier — histogrammes annuels')
                st.caption('Historique limité aux exercices présents dans le rapport extrait. Pour les banques, utiliser le PNB lorsque disponible.')
                hist=history_from_fundamentals(fundamentals)
                if hist.empty or hist["Chiffre d'affaires"].isna().all():
                    st.info('Chiffre d’affaires non disponible dans ce document ; pour les banques, utiliser le dashboard avec un historique PNB.')
                else:
                    render_history(hist,source=extracted['source'])
                st.markdown('#### Ratios fondamentaux')
                st.dataframe(ratios_table,hide_index=True,use_container_width=True)
                st.download_button('Exporter les ratios CSV',ratios_table.to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_ratios.csv','text/csv',key='ratios_export')
                if analysis['ready']:
                    st.success('Contrôle du bilan réussi pour les périodes détectées. Cela ne certifie pas tous les postes.')
                else:
                    st.error('Contrôle du bilan insuffisant : ratios indicatifs, valorisation suspendue.')
                _, valuation_message=valuation_scenarios(analysis)
                st.info('Valorisation automatique : '+valuation_message)
                st.markdown('### V1.5 — Scénarios de valorisation FCFE (indicatifs)')
                st.caption('Pour sociétés non bancaires uniquement. Les flux de financement sont supposés ne contenir que les emprunts nets et dividendes ; vérifier cette hypothèse dans le rapport complet. Les hypothèses ne sont pas des prévisions.')
                bridge, bridge_error = reconstruct_fcfe(analysis)
                if bridge_error:
                    st.warning('Valorisation non disponible : '+bridge_error)
                else:
                    st.write('Réconciliation indicative des flux (millions FCFA)')
                    bridge_rows=[('Flux opérationnels',bridge['operating']),('Flux investissements (signés)',bridge['investing']),('Flux de financement (signés)',bridge['financing']),('Dividendes versés',bridge['dividends']),('Emprunts nets estimés = financement + dividendes',bridge['net_borrowing_proxy']),('FCFE estimé = opérationnels + investissements + emprunts nets',bridge['fcfe_proxy'])]
                    st.dataframe(pd.DataFrame(bridge_rows,columns=['Poste','Millions FCFA']),hide_index=True,use_container_width=True)
                    st.warning('Le FCFE estimé repose sur une seule année et une hypothèse de réconciliation. Les variations du BFR peuvent le rendre non représentatif. Aucun résultat n’est une recommandation d’achat.')
                    confirmed=st.checkbox('Je confirme avoir vérifié le nombre d’actions en circulation et l’absence d’autres flux de capitaux propres significatifs dans le rapport complet.',key='v15_confirm')
                    shares_text=st.text_input('Nombre d’actions en circulation (obligatoire ; aucune valeur présumée)',value='',key='v15_shares')
                    quote_v15=st.number_input('Cours BRVM de référence (FCFA/action ; 0 = non renseigné)',min_value=0.0,value=0.0,step=50.0,key='v15_quote')
                    with st.expander('Hypothèses des trois scénarios — modifiables'):
                        assumptions={}
                        for name,params in SCENARIOS.items():
                            st.markdown('**'+name+'**')
                            c1,c2,c3=st.columns(3)
                            with c1: growth=st.number_input('Croissance annuelle 5 ans (%)',value=float(params['growth']*100),step=0.5,key='v15_g_'+name)/100
                            with c2: discount=st.number_input('Coût des fonds propres (%)',value=float(params['discount']*100),step=0.5,key='v15_d_'+name)/100
                            with c3: terminal=st.number_input('Croissance terminale (%)',value=float(params['terminal_growth']*100),step=0.5,key='v15_t_'+name)/100
                            assumptions[name]={'growth':growth,'discount':discount,'terminal_growth':terminal}
                    if st.button('Calculer les trois scénarios V1.5',key='v15_run'):
                        if not confirmed:st.error('Confirmation des données de capital et des flux requise.')
                        else:
                            try:
                                shares_v15=int(shares_text.replace(' ','').replace('\u00a0',''))
                                if shares_v15<=0:raise ValueError('Le nombre d’actions doit être positif.')
                                table,_,error=run_scenarios(analysis,shares_v15,quote_v15,assumptions)
                                if error:st.error(error)
                                else:
                                    st.session_state['v15_results']=table
                                    st.session_state['v15_source']=extracted['source']
                            except (ValueError,OverflowError) as exc:st.error('Nombre d’actions ou hypothèses invalides : '+str(exc))
                    if st.session_state.get('v15_source')==extracted['source'] and 'v15_results' in st.session_state:
                        st.dataframe(st.session_state['v15_results'],hide_index=True,use_container_width=True)
                        st.download_button('Exporter les scénarios V1.5 (CSV)',st.session_state['v15_results'].to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_v15_valorisation.csv','text/csv',key='v15_export')

            if not checks.empty:
                st.markdown('#### Contrôles de cohérence')
                st.dataframe(checks,hide_index=True,use_container_width=True)
            if not detailed.empty:
                with st.expander('Voir les lignes financières détectées et leurs pages'):
                    st.dataframe(detailed,hide_index=True,use_container_width=True)
            st.info('Extraction expérimentale adaptée aux états de synthèse en colonnes côte à côte. Vérifiez chaque montant avec le PDF avant tout calcul de valorisation.')
        else:
            st.warning('Le format de ce rapport ne correspond pas encore à un modèle de tableau structuré reconnu. Aucun chiffre ne sera inventé.')
        st.dataframe(extracted['overview'],hide_index=True,use_container_width=True)
        candidates=extracted['candidates']
        if candidates.empty:
            st.warning('Aucune ligne financière reconnue avec une certitude suffisante. Consultez les tableaux bruts ou essayez un autre rapport. Aucun ratio automatique ne sera affiché.')
        else:
            st.markdown('#### Montants détectés — non certifiés')
            st.dataframe(candidates,hide_index=True,use_container_width=True)
            st.download_button('Exporter les montants candidats CSV',candidates.to_csv(index=False,sep=';').encode('utf-8-sig'),'brvm_montants_a_verifier.csv','text/csv')
        if extracted['tables']:
            st.download_button('Exporter les tableaux du PDF (Excel)',tables_excel(extracted['tables']),'brvm_tableaux_a_verifier.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            for i,item in enumerate(extracted['tables'][:15]):
                with st.expander(f"Page {item['page']} · Tableau {i+1} · {item['method']}"):
                    st.dataframe(item['data'],hide_index=True,use_container_width=True)
        st.caption('Les résultats de valorisation V1.5 restent conditionnés à la vérification du capital, des flux et des hypothèses. Aucune donnée manquante n’est remplacée par zéro.')
    st.link_button('Voir toutes les publications officielles', 'https://www.brvm.org/fr/type-document/etats-financiers?page=1')

elif menu=='Valeur intrinsèque':
    st.subheader('Valorisation intrinsèque — modèles transparents')
    st.warning('Calculateur de scénarios : les valeurs ne sont pas des estimations vérifiées tant que les hypothèses et les états financiers ne le sont pas.')
    method=st.selectbox('Méthode',['DCF des flux aux actionnaires (FCFE)','Dividendes actualisés (Gordon)','Résultat résiduel (banques / capitaux propres)'])
    source=st.text_input('Titre, période et source des données',placeholder='SMB — rapport annuel vérifié, exercice ...')
    quote=st.number_input('Cours de référence (FCFA / action, 0 si inconnu)',min_value=0.0,value=0.0,step=100.0)
    try:
        if method.startswith('DCF'):
            st.caption('Tous les flux sont exprimés en FCFA (pas en milliers ou millions). FCFE = flux disponibles pour les actionnaires après investissements et financement net.')
            fcfe=st.number_input('FCFE de référence (FCFA)',value=0.0,format='%.2f')
            shares=st.number_input('Nombre d’actions',min_value=1,value=1000000,step=1000)
            growth=st.number_input('Croissance annuelle des flux (%)',value=3.0,step=0.5)/100
            discount=st.number_input('Coût des fonds propres (%)',value=15.0,step=0.5)/100
            terminal=st.number_input('Croissance terminale (%)',value=2.0,step=0.5)/100
            years=st.slider('Horizon explicite (années)',3,10,5)
            if st.button('Calculer la valorisation',type='primary'):
                if fcfe<=0: st.error('Le FCFE doit être positif pour ce modèle simplifié. Utilisez un autre modèle ou une analyse de scénarios adaptée.')
                else:
                    result=dcf_fcfe(fcfe,growth,discount,terminal,shares,years)
                    st.session_state['intrinsic_result']=(method,result['value_per_share'],source,quote)
                    st.caption(f"Part de la valeur terminale : {result['terminal_share']*100:.1f} % (sensibilité potentiellement élevée).")
        elif method.startswith('Dividendes'):
            div=st.number_input('Dernier dividende par action (FCFA)',min_value=0.0,value=0.0)
            growth=st.number_input('Croissance pérenne du dividende (%)',value=2.0)/100
            cost=st.number_input('Coût des fonds propres (%)',value=15.0)/100
            if st.button('Calculer la valorisation',type='primary'):
                st.session_state['intrinsic_result']=(method,dividend_discount(div,growth,cost),source,quote)
        else:
            bv=st.number_input('Capitaux propres par action (FCFA)',min_value=0.0,value=0.0)
            roe=st.number_input('ROE durable (%)',value=12.0)/100
            cost=st.number_input('Coût des fonds propres (%)',value=15.0)/100
            growth=st.number_input('Croissance des résultats résiduels (%)',value=2.0)/100
            if st.button('Calculer la valorisation',type='primary'):
                st.session_state['intrinsic_result']=(method,residual_income(bv,roe,cost,growth),source,quote)
        result=st.session_state.get('intrinsic_result')
        if result and result[0]==method:
            value=result[1]
            st.metric('Valeur intrinsèque modélisée',f'{value:,.0f} FCFA / action')
            if result[3]>0 and value>0:st.metric('Décote / prime par rapport au cours',f'{(value/result[3]-1)*100:+.1f} %')
            st.markdown('#### Prix d’achat selon la marge de sécurité')
            prices=pd.DataFrame([{'Marge de sécurité':f'{m} %','Prix maximum FCFA':round(value*(1-m/100),2)} for m in (10,20,30)])
            st.dataframe(prices,hide_index=True,use_container_width=True)
            st.download_button('Exporter la valorisation CSV',prices.to_csv(index=False,sep=';').encode('utf-8-sig'),'valorisation_scenarios.csv','text/csv')
            if not result[2].strip():st.warning('La période et la source ne sont pas documentées. Résultat non vérifiable.')
    except ValueError as exc:st.error(str(exc))

elif menu=='Portefeuille':
    st.subheader('Simulateur de portefeuille (session locale)')
    st.caption('Les positions ne sont pas enregistrées après fermeture de la session. Aucune transaction réelle.')
    if 'positions' not in st.session_state:st.session_state.positions=[]
    with st.form('position'):
        sym=st.selectbox('Titre',sorted(df['Symbole'].tolist()))
        qty=st.number_input('Quantité',min_value=1,value=10,step=1)
        cost=st.number_input('Prix de revient par action (FCFA)',min_value=1.,value=1000.,step=100.)
        if st.form_submit_button('Ajouter une position'):
            st.session_state.positions.append({'Symbole':sym,'Quantité':qty,'Prix de revient':cost})
    if st.session_state.positions:
        p=pd.DataFrame(st.session_state.positions).merge(df[['Symbole','Clôture']],on='Symbole',how='left')
        p['Coût']=p['Quantité']*p['Prix de revient'];p['Valeur']=p['Quantité']*p['Clôture'];p['P/L']=p['Valeur']-p['Coût']
        st.dataframe(p,hide_index=True,use_container_width=True)
        st.metric('Plus-value / moins-value latente hors frais',f"{p['P/L'].sum():,.0f} FCFA")
        st.download_button(
            '📥 Exporter le portefeuille CSV',
            data=p.to_csv(index=False, sep=';').encode('utf-8-sig'),
            file_name='BRVM_RADAR_Portefeuille.csv',
            mime='text/csv',
            use_container_width=True,
        )
        if st.button('Effacer le portefeuille'):st.session_state.positions=[];st.rerun()

elif menu=='Informations légales':
    st.subheader('Informations légales et confidentialité')
    st.markdown('''**Statut** : outil indépendant de recherche, non affilié à la BRVM. **Aucun conseil personnalisé ni passage d’ordre**. Les données de marché peuvent être différées, incomplètes ou indisponibles. Vérifiez les informations officielles avant toute décision.\n\n**Confidentialité** : n’envoyez pas de données personnelles ou financières confidentielles. Les PDF sont traités en mémoire pendant la session, sans base documentaire persistante dans ce prototype. L’hébergeur peut conserver des journaux techniques selon sa politique. Le portefeuille de démonstration est limité à la session en cours.\n\n**Avant lancement commercial** : confirmer les droits de réutilisation des données BRVM, définir l’éditeur responsable, l’adresse de contact, les conditions d’utilisation, la politique de confidentialité et les obligations légales applicables.''')

elif menu=='Méthodologie':
    st.markdown('''### Objectif final du Short-Term Score /100
- Momentum multi-horizon : 30 points
- Liquidité moyenne en valeur : 20 points
- Accélération récente : 20 points
- Tendance : 15 points
- Valorisation : 5 points
- Risque de retournement : 10 points

**Non disponible dans ce MVP** : séries historiques suffisamment complètes pour calculer ce score, normalisation automatisée de tous les bilans, DCF/valorisation universelle, alertes persistantes et exécution d’ordres.

Les documents financiers rectificatifs doivent prévaloir sur les versions précédentes après vérification. Les banques et assurances nécessitent des règles comptables adaptées.

**Sécurité** : n’insérez aucun identifiant bancaire ni mot de passe de courtage. L’outil ne passe aucun ordre.''')

st.divider()
st.caption('BRVM RADAR · Bêta publique · Non affilié à la BRVM · Pas de recommandation personnalisée · Aucun ordre de bourse')
