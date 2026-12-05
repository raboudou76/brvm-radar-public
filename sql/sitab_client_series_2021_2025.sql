BEGIN;

CREATE VIEW public.v_radar_sitab_client_series AS
SELECT f.fiscal_year, f.standardized_account AS indicator,
       f.amount AS amount_xof, r.report_url AS source_url,
       f.source_page AS source_page, NULL::text AS tax_basis
FROM public.financial_facts AS f
JOIN public.companies AS c ON c.company_id = f.company_id
JOIN public.financial_reports AS r
  ON r.report_id = f.report_id AND r.company_id = f.company_id
WHERE c.ticker = 'STBC'
  AND (f.fiscal_year, r.fiscal_year, r.document_sha256::text) IN (
    (2021, 2022, '80d20de3b08a399d4c690e8bc88aa5fca2b969676a156f4729fee953b82aee96'),
    (2022, 2022, '80d20de3b08a399d4c690e8bc88aa5fca2b969676a156f4729fee953b82aee96'),
    (2023, 2023, 'a1c6365ed9cc6645032f0416f7a8fec56cf79816135a02b5e39ca18dbdd668a0'),
    (2024, 2025, 'f2e33d987e07c493df342cfe0aeebb37d65ac2438a9bbec159e60dc3a8dc7743'),
    (2025, 2025, 'f2e33d987e07c493df342cfe0aeebb37d65ac2438a9bbec159e60dc3a8dc7743')
  )
  AND r.report_status IN ('DRAFT', 'ACTIVE')
  AND r.fiscal_period = 'ANNUEL'
  AND f.standardized_account IN ('TOTAL_ASSETS', 'EQUITY', 'NET_INCOME')
  AND f.fiscal_period = 'ANNUEL'
  AND f.period_basis = 'REPORTED'
  AND f.currency = 'XOF'
  AND f.scale_factor = 1
  AND f.quality_status IN ('PROVISIONAL', 'VALIDATED')
  AND f.amount IS NOT NULL

UNION ALL

SELECT d.fiscal_year, 'DIVIDEND_NET_PER_SHARE',
       d.net_per_share, d.source_url, sources.source_page, d.tax_basis
FROM public.dividends AS d
JOIN public.companies AS c ON c.company_id = d.company_id
JOIN (VALUES
  (2021, DATE '2022-07-21', 'https://www.brvm.org/sites/default/files/20220706_-_avis_ndeg127_brvmdg_-_paiement_de_dividendes_exercice_2021_-_sitab.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 445.117::numeric),
  (2022, DATE '2023-07-27', 'https://www.brvm.org/sites/default/files/20230713_-_avis_ndeg145_brvmdg_-_paiement_de_dividendes_exercice_2022_-_sitab_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 551.000::numeric),
  (2023, DATE '2024-07-29', 'https://bfin.brvm.org/boc/BOC_JOUR/BOC_20240712.pdf#page=25', 25, 'NET_PUBLIE_PROFIL_NON_PRECISE', 675.000::numeric),
  (2024, DATE '2025-08-29', 'https://www.brvm.org/sites/default/files/20250814_-_avis_ndeg200_brvmdg_-_paiement_de_dividendes_exercice_2024_-_sitab_ci-.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 2090.000::numeric),
  (2025, DATE '2026-08-13', 'https://www.brvm.org/sites/default/files/20261009_-_calendrier_de_paiement_des_dividendes_-_exercice_2025.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 1707.200::numeric)
) AS sources(fiscal_year, payment_date, source_url, source_page, tax_basis, net_per_share)
  ON d.fiscal_year = sources.fiscal_year
 AND d.payment_date = sources.payment_date
 AND d.source_url = sources.source_url
 AND d.tax_basis = sources.tax_basis
 AND d.net_per_share = sources.net_per_share
WHERE c.ticker = 'STBC' AND d.net_per_share IS NOT NULL;

REVOKE ALL ON public.v_radar_sitab_client_series FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.v_radar_sitab_client_series TO brvm_radar_reader;

COMMIT;
