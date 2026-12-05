BEGIN;

CREATE OR REPLACE VIEW public.v_radar_palc_client_series AS
SELECT f.fiscal_year, f.standardized_account AS indicator,
       f.amount AS amount_xof, r.report_url AS source_url,
       f.source_page AS source_page
FROM public.financial_facts AS f
JOIN public.companies AS c ON c.company_id = f.company_id
JOIN public.financial_reports AS r
  ON r.report_id = f.report_id AND r.company_id = f.company_id
WHERE c.ticker = 'PALC'
  AND (f.fiscal_year, r.fiscal_year, r.document_sha256::text) IN (
    (2021, 2022, '71a96eaad104c618d991199a9649149bdbcb72766f8c71636c7c9fc864b6cdf4'),
    (2022, 2022, '71a96eaad104c618d991199a9649149bdbcb72766f8c71636c7c9fc864b6cdf4'),
    (2023, 2023, '398ad335086fc564432b2c41215828c81f0a944265d2624c642fe4fce83f0935'),
    (2024, 2025, '6c0784132f9413f53bc212e73507787d4a12aa24bb8f1c40f706b1ddcbc6e684'),
    (2025, 2025, '6c0784132f9413f53bc212e73507787d4a12aa24bb8f1c40f706b1ddcbc6e684')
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
       d.net_per_share, d.source_url, sources.source_page
FROM public.dividends AS d
JOIN public.companies AS c ON c.company_id = d.company_id
JOIN (VALUES
  (2021, DATE '2022-08-31', 'https://www.brvm.org/fr/palm-ci-paiement-de-dividendes-exercice-2021', 1),
  (2022, DATE '2023-07-19', 'https://www.brvm.org/sites/default/files/20230622_-_avis_ndeg124_brvmdg_-_paiement_de_dividendes_exo_2022_-_palm_ci.pdf', 1),
  (2023, DATE '2024-07-26', 'https://bfin.brvm.org/boc/BOC_JOUR/BOC_20240715.pdf#page=19', 19),
  (2024, DATE '2025-09-10', 'https://www.brvm.org/fr/bulletin-officiel-de-la-cote-du-29-aout-2025', 22),
  (2025, DATE '2026-06-29', 'https://www.brvm.org/fr/bulletin-officiel-de-la-cote-du-25-juin-2026', 24)
) AS sources(fiscal_year, payment_date, source_url, source_page)
  ON d.fiscal_year = sources.fiscal_year
 AND d.payment_date = sources.payment_date
 AND d.source_url = sources.source_url
WHERE c.ticker = 'PALC' AND d.net_per_share IS NOT NULL;

REVOKE ALL ON public.v_radar_palc_client_series FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.v_radar_palc_client_series TO brvm_radar_reader;

COMMIT;
