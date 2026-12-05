BEGIN;

CREATE OR REPLACE VIEW public.v_radar_annual_series AS
WITH rapports (ticker, exercice, exercice_rapport, sha256) AS (
  VALUES
    ('PALC', 2021, 2022, '71a96eaad104c618d991199a9649149bdbcb72766f8c71636c7c9fc864b6cdf4'),
    ('PALC', 2022, 2022, '71a96eaad104c618d991199a9649149bdbcb72766f8c71636c7c9fc864b6cdf4'),
    ('PALC', 2023, 2023, '398ad335086fc564432b2c41215828c81f0a944265d2624c642fe4fce83f0935'),
    ('PALC', 2024, 2025, '6c0784132f9413f53bc212e73507787d4a12aa24bb8f1c40f706b1ddcbc6e684'),
    ('PALC', 2025, 2025, '6c0784132f9413f53bc212e73507787d4a12aa24bb8f1c40f706b1ddcbc6e684'),
    ('SPHC', 2021, 2022, 'f93b017bb7e6f7d35a64073fdf07a36ca90b0cd8c64ac473247e31c3784e219d'),
    ('SPHC', 2022, 2022, 'f93b017bb7e6f7d35a64073fdf07a36ca90b0cd8c64ac473247e31c3784e219d'),
    ('SPHC', 2023, 2023, 'b1ae9286e288516b4f18e52809d04f06c18908579cc14da6fd5537b27b118433'),
    ('SPHC', 2024, 2025, '4b5b335b1a153061854e16be615b3e43832a7354eb19aeca4493d83f9197c6c0'),
    ('SPHC', 2025, 2025, '4b5b335b1a153061854e16be615b3e43832a7354eb19aeca4493d83f9197c6c0'),
    ('STBC', 2021, 2022, '80d20de3b08a399d4c690e8bc88aa5fca2b969676a156f4729fee953b82aee96'),
    ('STBC', 2022, 2022, '80d20de3b08a399d4c690e8bc88aa5fca2b969676a156f4729fee953b82aee96'),
    ('STBC', 2023, 2023, 'a1c6365ed9cc6645032f0416f7a8fec56cf79816135a02b5e39ca18dbdd668a0'),
    ('STBC', 2024, 2025, 'f2e33d987e07c493df342cfe0aeebb37d65ac2438a9bbec159e60dc3a8dc7743'),
    ('STBC', 2025, 2025, 'f2e33d987e07c493df342cfe0aeebb37d65ac2438a9bbec159e60dc3a8dc7743'),
    ('SDCC', 2021, 2022, '4fd1d78f90bb6300c8786169c7b1a03d283292939a0f32671fb099737e1284a8'),
    ('SDCC', 2022, 2022, '4fd1d78f90bb6300c8786169c7b1a03d283292939a0f32671fb099737e1284a8'),
    ('SDCC', 2023, 2024, '9b40ccacecff9e7d4ab819e6e18a2635cc696fef3aff6e73633345b96b924ee9'),
    ('SDCC', 2024, 2024, '9b40ccacecff9e7d4ab819e6e18a2635cc696fef3aff6e73633345b96b924ee9'),
    ('SDCC', 2025, 2025, 'b0e8906f2d7fc0a67afaf413198bbaf53aedb584cfbd085cb27217c2a1cdfdac'),
    ('BOAB', 2021, 2022, 'fe425e1e008995ec868583bdab91b876158b7218182be436f8290b2a6e84080a'),
    ('BOAB', 2022, 2022, 'fe425e1e008995ec868583bdab91b876158b7218182be436f8290b2a6e84080a'),
    ('BOAB', 2023, 2024, '4059fac30d58ea7fe736827e9fe9396711d17ceab7aa165293bf34356b26aaa7'),
    ('BOAB', 2024, 2024, '4059fac30d58ea7fe736827e9fe9396711d17ceab7aa165293bf34356b26aaa7'),
    ('BOAB', 2024, 2025, '0891d841e4e472ee336e9ac56923227160a2afa44814e3002d37e6db51f16528'),
    ('BOAB', 2024, 2025, '9b417faf8246246f10ef70e42c7d0b5c53bbfa07d2871bc45884839c4638d03d'),
    ('BOAB', 2025, 2025, '0891d841e4e472ee336e9ac56923227160a2afa44814e3002d37e6db51f16528'),
    ('BOAB', 2025, 2025, '9b417faf8246246f10ef70e42c7d0b5c53bbfa07d2871bc45884839c4638d03d')
),
dividendes (ticker, exercice, paiement, url, page, base_fiscale, net_xof) AS (
  VALUES
    ('PALC', 2021, DATE '2022-08-31', 'https://www.brvm.org/fr/palm-ci-paiement-de-dividendes-exercice-2021', 1, NULL::text, 1236.340::numeric),
    ('PALC', 2022, DATE '2023-07-19', 'https://www.brvm.org/sites/default/files/20230622_-_avis_ndeg124_brvmdg_-_paiement_de_dividendes_exo_2022_-_palm_ci.pdf', 1, NULL::text, 1213.632::numeric),
    ('PALC', 2023, DATE '2024-07-26', 'https://bfin.brvm.org/boc/BOC_JOUR/BOC_20240715.pdf#page=19', 19, NULL::text, 563.306::numeric),
    ('PALC', 2024, DATE '2025-09-10', 'https://www.brvm.org/fr/bulletin-officiel-de-la-cote-du-29-aout-2025', 22, NULL::text, 451.451::numeric),
    ('PALC', 2025, DATE '2026-06-29', 'https://www.brvm.org/fr/bulletin-officiel-de-la-cote-du-25-juin-2026', 24, NULL::text, 441.404::numeric),
    ('SPHC', 2021, DATE '2022-08-04', 'https://www.brvm.org/fr/saph-ci-paiement-de-dividendes-exercice-2021', NULL::integer, 'NET_PUBLIE_PROFIL_NON_PRECISE', 365.40::numeric),
    ('SPHC', 2022, DATE '2023-09-29', 'https://www.brvm.org/fr/saph-ci-paiement-de-dividendes-exercice-2022', NULL::integer, 'NET_PUBLIE_PROFIL_NON_PRECISE', 294.30::numeric),
    ('SPHC', 2023, DATE '2024-08-12', 'https://www.brvm.org/fr/saph-ci-paiement-de-dividendes-exercice-2023', NULL::integer, 'NET_PUBLIE_PROFIL_NON_PRECISE', 64.80::numeric),
    ('SPHC', 2024, DATE '2025-07-17', 'https://www.brvm.org/fr/saph-cote-divoire-paiement-de-dividendes-exercice-2024', NULL::integer, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 323.84::numeric),
    ('SPHC', 2025, DATE '2026-08-28', 'https://www.brvm.org/sites/default/files/20260812_-_avis_ndeg238_brvmdg_-_paiement_de_dividendes_exo_2025_-_saph_ci.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 430.32::numeric),
    ('STBC', 2021, DATE '2022-07-21', 'https://www.brvm.org/sites/default/files/20220706_-_avis_ndeg127_brvmdg_-_paiement_de_dividendes_exercice_2021_-_sitab.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 445.117::numeric),
    ('STBC', 2022, DATE '2023-07-27', 'https://www.brvm.org/sites/default/files/20230713_-_avis_ndeg145_brvmdg_-_paiement_de_dividendes_exercice_2022_-_sitab_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 551.000::numeric),
    ('STBC', 2023, DATE '2024-07-29', 'https://bfin.brvm.org/boc/BOC_JOUR/BOC_20240712.pdf#page=25', 25, 'NET_PUBLIE_PROFIL_NON_PRECISE', 675.000::numeric),
    ('STBC', 2024, DATE '2025-08-29', 'https://www.brvm.org/sites/default/files/20250814_-_avis_ndeg200_brvmdg_-_paiement_de_dividendes_exercice_2024_-_sitab_ci-.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 2090.000::numeric),
    ('STBC', 2025, DATE '2026-08-13', 'https://www.brvm.org/sites/default/files/20261009_-_calendrier_de_paiement_des_dividendes_-_exercice_2025.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 1707.200::numeric),
    ('SDCC', 2021, DATE '2022-10-21', 'https://www.brvm.org/sites/default/files/20221007_-_avis_ndeg203_brvmdg_-_paiement_de_dividendes_exo_2020_-_sode_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 432::numeric),
    ('SDCC', 2022, DATE '2023-09-15', 'https://www.brvm.org/sites/default/files/20230821_-_avis_ndeg174_brvmdg_-_paiement_de_dividendes_exercice_2022_-_sode_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 450::numeric),
    ('SDCC', 2023, DATE '2024-09-25', 'https://www.brvm.org/sites/default/files/20240812_-_avis_ndeg189_brvmdg_-_paiement_de_dividendes_exercice_2023_-_sode_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 481.5::numeric),
    ('SDCC', 2024, DATE '2025-09-30', 'https://www.brvm.org/sites/default/files/20240821_-_avis_ndeg206_brvmdg_-_paiement_de_dividendes_exercice_2024_-_sode_ci.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 352::numeric),
    ('SDCC', 2025, DATE '2026-09-16', 'https://www.brvm.org/sites/default/files/20260902_-_avis_ndeg259_brvmdg_-_paiement_de_dividendes_exercice_2025_-_sode_ci.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 462::numeric),
    ('BOAB', 2021, DATE '2022-05-25', 'https://www.brvm.org/sites/default/files/20220427_-_avis_ndeg067_brvmdg_-_paiement_de_dividendes_exo_2021_-_boab_0.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 546::numeric),
    ('BOAB', 2022, DATE '2023-05-25', 'https://www.brvm.org/sites/default/files/20230420_-_avis_ndeg064_brvmdg_-_paiement_de_dividendes_exo_2022_-_boab.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 627::numeric),
    ('BOAB', 2023, DATE '2024-05-27', 'https://www.brvm.org/sites/default/files/20240422_-_avis_ndeg070_brvmdg_-_paiement_de_dividendes_exo_2023_-_boab.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 706::numeric),
    ('BOAB', 2024, DATE '2025-06-03', 'https://www.brvm.org/sites/default/files/20250519_-_avis_ndeg113_brvmdg_-_paiement_de_dividendes_exo_2024_-_boab.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 468::numeric),
    ('BOAB', 2025, DATE '2026-05-26', 'https://www.brvm.org/sites/default/files/20260508_-_avis_ndeg121_brvmdg_-_paiement_de_dividendes_exo_2025_-_boab.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 585::numeric)
)
SELECT c.ticker, f.fiscal_year, f.standardized_account AS indicator,
       f.amount AS amount_xof, r.report_url AS source_url,
       f.source_page AS source_page, NULL::text AS tax_basis
FROM public.financial_facts AS f
JOIN public.companies AS c ON c.company_id = f.company_id
JOIN public.financial_reports AS r
  ON r.report_id = f.report_id AND r.company_id = f.company_id
JOIN rapports AS source
  ON source.ticker = c.ticker
 AND source.exercice = f.fiscal_year
 AND source.exercice_rapport = r.fiscal_year
 AND source.sha256 = r.document_sha256::text
WHERE r.report_status IN ('DRAFT', 'ACTIVE')
  AND r.fiscal_period = 'ANNUEL'
  AND f.standardized_account IN ('TOTAL_ASSETS', 'EQUITY', 'NET_INCOME')
  AND (
    source.ticker <> 'BOAB' OR source.exercice <> 2024
    OR (source.exercice_rapport = 2024 AND f.standardized_account = 'TOTAL_ASSETS')
    OR (source.exercice_rapport = 2025 AND f.standardized_account IN ('EQUITY', 'NET_INCOME'))
  )
  AND f.fiscal_period = 'ANNUEL'
  AND f.period_basis = 'REPORTED'
  AND f.currency = 'XOF'
  AND f.scale_factor = CASE WHEN source.ticker = 'SDCC' THEN 1000 ELSE 1 END
  AND f.quality_status IN ('PROVISIONAL', 'VALIDATED')
  AND f.amount IS NOT NULL

UNION ALL

SELECT c.ticker, d.fiscal_year, 'DIVIDEND_NET_PER_SHARE',
       d.net_per_share, d.source_url, source.page, d.tax_basis
FROM public.dividends AS d
JOIN public.companies AS c ON c.company_id = d.company_id
JOIN dividendes AS source
  ON source.ticker = c.ticker
 AND source.exercice = d.fiscal_year
 AND source.paiement = d.payment_date
 AND source.url = d.source_url
 AND source.net_xof = d.net_per_share
 AND source.base_fiscale IS NOT DISTINCT FROM d.tax_basis;

REVOKE ALL ON public.v_radar_annual_series FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.v_radar_annual_series TO brvm_radar_reader;
COMMIT;
