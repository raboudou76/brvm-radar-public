"""Compléments validés des trois sociétés pilotes, lus en base de recette."""
import psycopg
from psycopg import errors, sql
from psycopg.rows import dict_row

PILOTES = {
    "SMBC": ("SMB", "v_radar_complements_smb_recette"),
    "SDCC": ("SODECI", "v_radar_gearing_sodeci_recette"),
    "SPHC": ("SAPH", "v_radar_complements_saph_recette"),
}

RAPPORT = "https://groupesifca.com/wp-content/uploads/2026/04/RA-SAPH-2025.pdf"
DIVIDENDE = "https://www.brvm.org/sites/default/files/20260812_-_avis_ndeg238_brvmdg_-_paiement_de_dividendes_exo_2025_-_saph_ci.pdf#page=1"


def french_amount(value, decimals=0):
    return f"{value:,.{decimals}f}".replace(",", "\u202f").replace(".", ",")


def render_complements(st, ticker, database_url):
    pilot = PILOTES.get(ticker)
    if not database_url or pilot is None:
        return
    try:
        with psycopg.connect(database_url, connect_timeout=5, row_factory=dict_row) as conn:
            conn.read_only = True
            records = conn.execute(
                sql.SQL("SELECT * FROM {} ORDER BY exercice DESC").format(
                    sql.Identifier("public", pilot[1])
                )
            ).fetchall()
    except psycopg.ProgrammingError as exc:
        if isinstance(exc, errors.UndefinedTable):
            st.warning(f"La vue de recette des compléments {pilot[0]} est introuvable dans la base connectée.")
        elif isinstance(exc, errors.InsufficientPrivilege):
            st.warning(f"Le rôle PostgreSQL n’a pas le droit de lire les compléments {pilot[0]}.")
        elif exc.sqlstate is None:
            st.warning("Le format du secret BRVM_COMPLEMENTS_RECETTE_DATABASE_URL est invalide.")
        else:
            st.warning("La requête des compléments financiers a échoué.")
        return
    except psycopg.OperationalError:
        st.warning("Connexion PostgreSQL à la recette impossible. Vérifie l’URL Session pooler et les identifiants du rôle de lecture.")
        return
    except psycopg.Error:
        st.warning("La lecture des compléments financiers a échoué.")
        return
    if not records:
        return
    if ticker == "SMBC":
        render_smb(st, records[0])
    elif ticker == "SDCC":
        render_sodeci(st, records)
    else:
        render_saph(st, records)


def render_smb(st, record):
    st.subheader(f"SMB · Dividende et endettement · {record['exercice']}")
    st.caption("SYSCOHADA individuel")
    debt, dividend = st.columns(2)
    with debt:
        st.metric("Gearing net", french_amount(record["gearing_pct"], 2) + " %")
        st.write(f"Dette financière brute · {french_amount(record['dette_brute'])} FCFA")
        st.write(f"Dette financière nette · {french_amount(record['dette_nette'])} FCFA")
        st.caption("Dette financière nette rapportée aux capitaux propres.")
        st.link_button("États financiers", record["source_bilan"])
    with dividend:
        st.metric("Dividende brut", french_amount(record["dividende_brut"]) + " FCFA/action")
        st.write(f"Net calculé · {french_amount(record['dividende_net_physique'])} FCFA/action pour une personne physique")
        st.write(f"Net calculé · {french_amount(record['dividende_net_morale'])} FCFA/action pour une personne morale")
        st.caption(f"Ex-dividende le {record['ex_dividende']:%d/%m/%Y} · Paiement le {record['paiement']:%d/%m/%Y}")
        st.link_button("Avis de paiement", record["source_dividende"])
    if record["titres_inscrits"] != record["base_dividende_implicite"]:
        st.info(
            f"Actions à rapprocher pour le BPA · {french_amount(record['titres_inscrits'])} titres inscrits au 31/12/2025 "
            f"et {french_amount(record['base_dividende_implicite'])} dans la base implicite du dividende. BPA annuel à confirmer."
        )
        st.link_button("Avis sur le flottant", record["source_actions"])


def render_sodeci(st, records):
    st.subheader("SODECI · Endettement")
    st.caption("IFRS individuel · Dettes locatives IFRS 16 incluses")
    st.caption("Gearing net = (dette financière brute − trésorerie et équivalents) ÷ capitaux propres.")
    for column, record in zip(st.columns(len(records)), records):
        with column:
            st.metric(f"Gearing net · {record['exercice']}", french_amount(record["gearing_pct"], 2) + " %")
            st.write(f"Dette financière brute · {french_amount(record['dette_brute'])} FCFA")
            st.write(f"Dette financière nette · {french_amount(record['dette_nette'])} FCFA")
    st.link_button("États financiers SODECI · page 3", records[0]["source_url"])


def render_saph(st, rows):
    st.subheader("SAPH · Compléments financiers")
    st.caption("Gearing Radar · SYSCOHADA individuel · Dettes locatives et concours bancaires inclus")
    st.caption("SAPH publie une dette nette fondée sur son endettement à moyen et long terme et sa trésorerie nette.")
    for column, row in zip(st.columns(len(rows)), rows):
        with column:
            st.subheader(str(row["exercice"]))
            st.metric("Gearing net calculé", french_amount(row["gearing_pct"], 2) + " %")
            st.write(f"Dette nette calculée · {french_amount(row['dette_nette'])} FCFA")
            st.write(f"Gearing publié par SAPH · {french_amount(row['gearing_publie_pct'])} %")
            st.write(f"Dette nette publiée · {french_amount(row['dette_nette_publiee'])} FCFA")
            st.metric("BPA calculé · IFRS", french_amount(row["bpa_ifrs"], 2) + " FCFA")
            st.write(f"Actions en moyenne pondérée · {french_amount(row['actions_moyennes'])}")
            if row["dividende_brut"] is not None:
                st.metric("Dividende brut par action", french_amount(row["dividende_brut"]) + " FCFA")
                st.caption(f"Mise en paiement le {row['paiement']:%d/%m/%Y}")
    st.link_button("Bilan détaillé SYSCOHADA · page 14", RAPPORT + "#page=14")
    st.link_button("Gearing publié par SAPH · page 21", RAPPORT + "#page=21")
    st.link_button("Résultat et actions IFRS · page 32", RAPPORT + "#page=32")
    st.link_button("Avis de paiement BRVM", DIVIDENDE)
