BEGIN;

CREATE VIEW public.v_radar_saph_client_series AS
SELECT f.fiscal_year, f.standardized_account AS indicator,
       f.amount AS amount_xof, r.report_url AS source_url,
       f.source_page AS source_page, NULL::text AS tax_basis
FROM public.financial_facts AS f
JOIN public.companies AS c ON c.company_id = f.company_id
JOIN public.financial_reports AS r
  ON r.report_id = f.report_id AND r.company_id = f.company_id
WHERE c.ticker = 'SPHC'
  AND (f.fiscal_year, r.fiscal_year, r.document_sha256::text) IN (
    (2021, 2022, 'f93b017bb7e6f7d35a64073fdf07a36ca90b0cd8c64ac473247e31c3784e219d'),
    (2022, 2022, 'f93b017bb7e6f7d35a64073fdf07a36ca90b0cd8c64ac473247e31c3784e219d'),
    (2023, 2023, 'b1ae9286e288516b4f18e52809d04f06c18908579cc14da6fd5537b27b118433'),
    (2024, 2025, '4b5b335b1a153061854e16be615b3e43832a7354eb19aeca4493d83f9197c6c0'),
    (2025, 2025, '4b5b335b1a153061854e16be615b3e43832a7354eb19aeca4493d83f9197c6c0')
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
  (2021, DATE '2022-08-04', 'https://www.brvm.org/fr/saph-ci-paiement-de-dividendes-exercice-2021', NULL::integer, 'NET_PUBLIE_PROFIL_NON_PRECISE', 365.40::numeric),
  (2022, DATE '2023-09-29', 'https://www.brvm.org/fr/saph-ci-paiement-de-dividendes-exercice-2022', NULL::integer, 'NET_PUBLIE_PROFIL_NON_PRECISE', 294.30::numeric),
  (2023, DATE '2024-08-12', 'https://www.brvm.org/fr/saph-ci-paiement-de-dividendes-exercice-2023', NULL::integer, 'NET_PUBLIE_PROFIL_NON_PRECISE', 64.80::numeric),
  (2024, DATE '2025-07-17', 'https://www.brvm.org/fr/saph-cote-divoire-paiement-de-dividendes-exercice-2024', NULL::integer, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 323.84::numeric),
  (2025, DATE '2026-08-28', 'https://www.brvm.org/sites/default/files/20260812_-_avis_ndeg238_brvmdg_-_paiement_de_dividendes_exo_2025_-_saph_ci.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 430.32::numeric)
) AS sources(fiscal_year, payment_date, source_url, source_page, tax_basis, net_per_share)
  ON d.fiscal_year = sources.fiscal_year
 AND d.payment_date = sources.payment_date
 AND d.source_url = sources.source_url
 AND d.tax_basis = sources.tax_basis
 AND d.net_per_share = sources.net_per_share
WHERE c.ticker = 'SPHC' AND d.net_per_share IS NOT NULL;

REVOKE ALL ON public.v_radar_saph_client_series FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.v_radar_saph_client_series TO brvm_radar_reader;

COMMIT;
