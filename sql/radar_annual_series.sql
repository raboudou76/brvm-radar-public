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
    ('BOAB', 2025, DATE '2026-05-26', 'https://www.brvm.org/sites/default/files/20260508_-_avis_ndeg121_brvmdg_-_paiement_de_dividendes_exo_2025_-_boab.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 585::numeric),
    ('CBIBF', 2021, DATE '2022-07-06', 'https://www.brvm.org/sites/default/files/20220622_-_avis_ndeg116_brvmdg_-_paiement_de_dividendes_exo_2021_-_cbibf1.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 448::numeric),
    ('CBIBF', 2022, DATE '2023-07-06', 'https://bfin.brvm.org/boc/BOC_JOUR/BOC_20230912.pdf#page=2', 2, 'NET_PUBLIE_PROFIL_NON_PRECISE', 525::numeric),
    ('CBIBF', 2023, DATE '2024-07-05', 'https://www.brvm.org/sites/default/files/20240614_-_avis_ndeg134_brvmdg_-_paiement_de_dividendes_exo_2023_-_cbibf_0.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 790::numeric),
    ('CBIBF', 2024, DATE '2025-07-07', 'https://www.brvm.org/sites/default/files/20250619_-_avis_ndeg140_brvmdg_-_paiement_de_dividendes_exo_2024_-_cbibf.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 555::numeric),
    ('CBIBF', 2025, DATE '2026-06-19', 'https://www.brvm.org/fr/coris-bank-international-bf-paiement-de-dividendes-exercice-2025', NULL, 'NET_PUBLIE_PROFIL_NON_PRECISE', 900::numeric),
    ('SGBC', 2021, DATE '2022-06-10', 'https://www.brvm.org/sites/default/files/20220523_-_avis_ndeg088_brvmdg_-_paiement_de_dividendes_exercice_2021_-_societe_generale_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 1004.93::numeric),
    ('SGBC', 2022, DATE '2023-05-31', 'https://www.brvm.org/sites/default/files/20230505_-_avis_ndeg077_brvmdg_-_paiement_de_dividendes_exercice_2022_-_societe_generale_ci_0.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 1112.43::numeric),
    ('SGBC', 2023, DATE '2024-06-25', 'https://www.brvm.org/sites/default/files/20240604_-_avis_ndeg118_brvmdg_-_paiement_de_dividendes_exercice_2023_-_societe_generale_ci_0.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 1553.847::numeric),
    ('SGBC', 2024, DATE '2025-08-05', 'https://www.brvm.org/sites/default/files/20250702_-_avis_ndeg149_brvmdg_-_paiement_de_dividendes_exercice_2024_-_societe_generale_ci.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 1639.44::numeric),
    ('SGBC', 2025, DATE '2026-08-24', 'https://www.brvm.org/sites/default/files/20260806_-_avis_ndeg231_brvmdg_-_paiement_de_dividendes_exercice_2025_-_societe_generale_ci.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 2293.28::numeric),
    ('SMBC', 2021, DATE '2022-08-24', 'https://www.brvm.org/sites/default/files/20220809_-_avis_ndeg163_brvmdg_-_paiement_de_dividendes_exercice_2021_-_smb_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 720::numeric),
    ('SMBC', 2022, DATE '2023-08-31', 'https://www.brvm.org/sites/default/files/20230720_-_avis_ndeg154_brvmdg_-_paiement_de_dividendes_exercice_2022_-_smb_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 720::numeric),
    ('SMBC', 2023, DATE '2024-09-30', 'https://www.brvm.org/sites/default/files/20240828_-_avis_ndeg210_brvmdg_-_paiement_de_dividendes_exercice_2023_-_smb_ci.pdf', 1, 'NET_PUBLIE_PROFIL_NON_PRECISE', 1080::numeric),
    ('SMBC', 2024, DATE '2025-09-15', 'https://www.brvm.org/sites/default/files/20250916_-_calendrier_de_paiement_des_dividendes_-_exercice_2024_0.pdf#page=2', 2, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 616::numeric),
    ('SMBC', 2025, DATE '2026-09-18', 'https://www.brvm.org/sites/default/files/20260904_-_avis_ndeg261_brvmdg_-_paiement_de_dividendes_exercice_2025_-_smb_ci.pdf', 1, 'CALCULE_PERSONNE_PHYSIQUE_IRVM_12', 704::numeric)
),
faits_pilotes(ticker, exercice, indicateur, montant, exercice_rapport, url, sha256, page) AS (
  VALUES
    ('CBIBF', 2021, 'TOTAL_ASSETS', 1952977000000, 2022, 'https://www.brvm.org/sites/default/files/20230427_-_etats_financiers_exercice_2022_-_coris_bank_international_bf.pdf', '36477a62b4f17fd78e941763b471f090835bc5fbdc0ed8484e65b226ceeaf938', 1),
    ('CBIBF', 2021, 'EQUITY', 189815000000, 2022, 'https://www.brvm.org/sites/default/files/20230427_-_etats_financiers_exercice_2022_-_coris_bank_international_bf.pdf', '36477a62b4f17fd78e941763b471f090835bc5fbdc0ed8484e65b226ceeaf938', 2),
    ('CBIBF', 2021, 'NET_INCOME', 46549000000, 2022, 'https://www.brvm.org/sites/default/files/20230427_-_etats_financiers_exercice_2022_-_coris_bank_international_bf.pdf', '36477a62b4f17fd78e941763b471f090835bc5fbdc0ed8484e65b226ceeaf938', 4),
    ('CBIBF', 2022, 'TOTAL_ASSETS', 2289034000000, 2022, 'https://www.brvm.org/sites/default/files/20230427_-_etats_financiers_exercice_2022_-_coris_bank_international_bf.pdf', '36477a62b4f17fd78e941763b471f090835bc5fbdc0ed8484e65b226ceeaf938', 1),
    ('CBIBF', 2022, 'EQUITY', 228513000000, 2022, 'https://www.brvm.org/sites/default/files/20230427_-_etats_financiers_exercice_2022_-_coris_bank_international_bf.pdf', '36477a62b4f17fd78e941763b471f090835bc5fbdc0ed8484e65b226ceeaf938', 2),
    ('CBIBF', 2022, 'NET_INCOME', 56478000000, 2022, 'https://www.brvm.org/sites/default/files/20230427_-_etats_financiers_exercice_2022_-_coris_bank_international_bf.pdf', '36477a62b4f17fd78e941763b471f090835bc5fbdc0ed8484e65b226ceeaf938', 4),
    ('CBIBF', 2023, 'TOTAL_ASSETS', 2488601000000, 2023, 'https://www.brvm.org/sites/default/files/20240430_-_rapport_dactivite_annuel_-_exercice_2023_-_coris_bank_international_bf_0.pdf', '262a39220b0dac91112189911eeda05f57d447dabad4d4060eb3f3b501597c98', 1),
    ('CBIBF', 2023, 'EQUITY', 271865000000, 2024, 'https://downloads.bceao.int/sites/default/files/2026-10/Bilans_et_comptes_de_r%C3%A9sultat_des_banques_et_%C3%A9tablissements_financiers_de_l-UMOA-2024.pdf', NULL, 71),
    ('CBIBF', 2023, 'NET_INCOME', 64247000000, 2024, 'https://downloads.bceao.int/sites/default/files/2026-10/Bilans_et_comptes_de_r%C3%A9sultat_des_banques_et_%C3%A9tablissements_financiers_de_l-UMOA-2024.pdf', NULL, 71),
    ('CBIBF', 2024, 'TOTAL_ASSETS', 2682791000000, 2025, 'https://www.brvm.org/sites/default/files/20260707_-_etats_financiers_-_exercice_2025_-_coris_bank_international_bf.pdf', 'eb6578b7ea6fb3792fe0cf79955db9b64211486601b567be778e8e8e5bef95ba', 2),
    ('CBIBF', 2024, 'EQUITY', 287734000000, 2025, 'https://www.brvm.org/sites/default/files/20260707_-_etats_financiers_-_exercice_2025_-_coris_bank_international_bf.pdf', 'eb6578b7ea6fb3792fe0cf79955db9b64211486601b567be778e8e8e5bef95ba', 2),
    ('CBIBF', 2024, 'NET_INCOME', 47937000000, 2025, 'https://www.brvm.org/sites/default/files/20260707_-_etats_financiers_-_exercice_2025_-_coris_bank_international_bf.pdf', 'eb6578b7ea6fb3792fe0cf79955db9b64211486601b567be778e8e8e5bef95ba', 2),
    ('CBIBF', 2025, 'TOTAL_ASSETS', 2997779000000, 2025, 'https://www.brvm.org/sites/default/files/20260707_-_etats_financiers_-_exercice_2025_-_coris_bank_international_bf.pdf', 'eb6578b7ea6fb3792fe0cf79955db9b64211486601b567be778e8e8e5bef95ba', 2),
    ('CBIBF', 2025, 'EQUITY', 330548000000, 2025, 'https://www.brvm.org/sites/default/files/20260707_-_etats_financiers_-_exercice_2025_-_coris_bank_international_bf.pdf', 'eb6578b7ea6fb3792fe0cf79955db9b64211486601b567be778e8e8e5bef95ba', 2),
    ('CBIBF', 2025, 'NET_INCOME', 65495000000, 2025, 'https://www.brvm.org/sites/default/files/20260707_-_etats_financiers_-_exercice_2025_-_coris_bank_international_bf.pdf', 'eb6578b7ea6fb3792fe0cf79955db9b64211486601b567be778e8e8e5bef95ba', 2),
    ('SGBC', 2021, 'TOTAL_ASSETS', 3021480000000, 2022, 'https://www.brvm.org/sites/default/files/20230428_-_rapport_dactivite_annuel_2022_-_sgci.pdf', '9ef41b3e8345a49cc0a5ad833a970dfacb9ffe90a744d12b3e22ad938bc94694', 4),
    ('SGBC', 2021, 'EQUITY', 304994000000, 2022, 'https://www.brvm.org/sites/default/files/20230428_-_rapport_dactivite_annuel_2022_-_sgci.pdf', '9ef41b3e8345a49cc0a5ad833a970dfacb9ffe90a744d12b3e22ad938bc94694', 4),
    ('SGBC', 2021, 'NET_INCOME', 67438000000, 2022, 'https://www.brvm.org/sites/default/files/20230428_-_rapport_dactivite_annuel_2022_-_sgci.pdf', '9ef41b3e8345a49cc0a5ad833a970dfacb9ffe90a744d12b3e22ad938bc94694', 3),
    ('SGBC', 2022, 'TOTAL_ASSETS', 3345284000000, 2022, 'https://www.brvm.org/sites/default/files/20230428_-_rapport_dactivite_annuel_2022_-_sgci.pdf', '9ef41b3e8345a49cc0a5ad833a970dfacb9ffe90a744d12b3e22ad938bc94694', 4),
    ('SGBC', 2022, 'EQUITY', 345011000000, 2022, 'https://www.brvm.org/sites/default/files/20230428_-_rapport_dactivite_annuel_2022_-_sgci.pdf', '9ef41b3e8345a49cc0a5ad833a970dfacb9ffe90a744d12b3e22ad938bc94694', 4),
    ('SGBC', 2022, 'NET_INCOME', 74612000000, 2022, 'https://www.brvm.org/sites/default/files/20230428_-_rapport_dactivite_annuel_2022_-_sgci.pdf', '9ef41b3e8345a49cc0a5ad833a970dfacb9ffe90a744d12b3e22ad938bc94694', 3),
    ('SGBC', 2023, 'TOTAL_ASSETS', 3437669000000, 2023, 'https://www.brvm.org/sites/default/files/20240209_-_rapport_dactivites_annuel_-_exercice_2023_-_societe_generale_ci.pdf', '1846d3a886c6a2f1aeeb14282880dcb55e954527bb8aa36fb16b121e6a743e67', 3),
    ('SGBC', 2023, 'EQUITY', 403973000000, 2023, 'https://www.brvm.org/sites/default/files/20240209_-_rapport_dactivites_annuel_-_exercice_2023_-_societe_generale_ci.pdf', '1846d3a886c6a2f1aeeb14282880dcb55e954527bb8aa36fb16b121e6a743e67', 3),
    ('SGBC', 2023, 'NET_INCOME', 97230000000, 2023, 'https://www.brvm.org/sites/default/files/20240209_-_rapport_dactivites_annuel_-_exercice_2023_-_societe_generale_ci.pdf', '1846d3a886c6a2f1aeeb14282880dcb55e954527bb8aa36fb16b121e6a743e67', 4),
    ('SGBC', 2024, 'TOTAL_ASSETS', 3614195000000, 2025, 'https://www.brvm.org/sites/default/files/20260421_-_rapport_dactivites_annuel_et_etats_financiers_-_exercice_2025_-_societe_generale_ci_annule_et_remplace_le_precedent.pdf', 'b0ae476e489b6abec03724c43efb3b08287bddc12137ccf79aa01fea789b2fa1', 4),
    ('SGBC', 2024, 'EQUITY', 451721000000, 2025, 'https://www.brvm.org/sites/default/files/20260421_-_rapport_dactivites_annuel_et_etats_financiers_-_exercice_2025_-_societe_generale_ci_annule_et_remplace_le_precedent.pdf', 'b0ae476e489b6abec03724c43efb3b08287bddc12137ccf79aa01fea789b2fa1', 4),
    ('SGBC', 2024, 'NET_INCOME', 101228000000, 2025, 'https://www.brvm.org/sites/default/files/20260421_-_rapport_dactivites_annuel_et_etats_financiers_-_exercice_2025_-_societe_generale_ci_annule_et_remplace_le_precedent.pdf', 'b0ae476e489b6abec03724c43efb3b08287bddc12137ccf79aa01fea789b2fa1', 4),
    ('SGBC', 2025, 'TOTAL_ASSETS', 3769174000000, 2025, 'https://www.brvm.org/sites/default/files/20260421_-_rapport_dactivites_annuel_et_etats_financiers_-_exercice_2025_-_societe_generale_ci_annule_et_remplace_le_precedent.pdf', 'b0ae476e489b6abec03724c43efb3b08287bddc12137ccf79aa01fea789b2fa1', 4),
    ('SGBC', 2025, 'EQUITY', 495113000000, 2025, 'https://www.brvm.org/sites/default/files/20260421_-_rapport_dactivites_annuel_et_etats_financiers_-_exercice_2025_-_societe_generale_ci_annule_et_remplace_le_precedent.pdf', 'b0ae476e489b6abec03724c43efb3b08287bddc12137ccf79aa01fea789b2fa1', 4),
    ('SGBC', 2025, 'NET_INCOME', 101352000000, 2025, 'https://www.brvm.org/sites/default/files/20260421_-_rapport_dactivites_annuel_et_etats_financiers_-_exercice_2025_-_societe_generale_ci_annule_et_remplace_le_precedent.pdf', 'b0ae476e489b6abec03724c43efb3b08287bddc12137ccf79aa01fea789b2fa1', 4),
    ('SMBC', 2021, 'TOTAL_ASSETS', 107351000000, 2022, 'https://www.brvm.org/sites/default/files/20230510_-_etats_financiers_exercice_2022_-_smb_ci_0.pdf', 'a67c4804b719a357c9b124f584772a1b14fb0b6bfcc52c498fbc1b367a943403', 1),
    ('SMBC', 2021, 'EQUITY', 21747000000, 2022, 'https://www.brvm.org/sites/default/files/20230510_-_etats_financiers_exercice_2022_-_smb_ci_0.pdf', 'a67c4804b719a357c9b124f584772a1b14fb0b6bfcc52c498fbc1b367a943403', 1),
    ('SMBC', 2021, 'NET_INCOME', 8623000000, 2022, 'https://www.brvm.org/sites/default/files/20230510_-_etats_financiers_exercice_2022_-_smb_ci_0.pdf', 'a67c4804b719a357c9b124f584772a1b14fb0b6bfcc52c498fbc1b367a943403', 1),
    ('SMBC', 2022, 'TOTAL_ASSETS', 164761000000, 2023, 'https://www.brvm.org/sites/default/files/20240513_-_etats_financiers_de_synthese_-_exercice_2023_-_smb_ci.pdf', 'ba24518c745bc692cd9a280230cfc87c2624754b4ee011313fd9b1dc0b2d28e5', 1),
    ('SMBC', 2022, 'EQUITY', 24932000000, 2023, 'https://www.brvm.org/sites/default/files/20240513_-_etats_financiers_de_synthese_-_exercice_2023_-_smb_ci.pdf', 'ba24518c745bc692cd9a280230cfc87c2624754b4ee011313fd9b1dc0b2d28e5', 1),
    ('SMBC', 2022, 'NET_INCOME', 9421000000, 2023, 'https://www.brvm.org/sites/default/files/20240513_-_etats_financiers_de_synthese_-_exercice_2023_-_smb_ci.pdf', 'ba24518c745bc692cd9a280230cfc87c2624754b4ee011313fd9b1dc0b2d28e5', 1),
    ('SMBC', 2023, 'TOTAL_ASSETS', 183993000000, 2023, 'https://www.brvm.org/sites/default/files/20240513_-_etats_financiers_de_synthese_-_exercice_2023_-_smb_ci.pdf', 'ba24518c745bc692cd9a280230cfc87c2624754b4ee011313fd9b1dc0b2d28e5', 1),
    ('SMBC', 2023, 'EQUITY', 35951000000, 2023, 'https://www.brvm.org/sites/default/files/20240513_-_etats_financiers_de_synthese_-_exercice_2023_-_smb_ci.pdf', 'ba24518c745bc692cd9a280230cfc87c2624754b4ee011313fd9b1dc0b2d28e5', 1),
    ('SMBC', 2023, 'NET_INCOME', 17255000000, 2023, 'https://www.brvm.org/sites/default/files/20240513_-_etats_financiers_de_synthese_-_exercice_2023_-_smb_ci.pdf', 'ba24518c745bc692cd9a280230cfc87c2624754b4ee011313fd9b1dc0b2d28e5', 1),
    ('SMBC', 2024, 'TOTAL_ASSETS', 163113000000, 2025, 'https://www.brvm.org/sites/default/files/20260512_-_etats_financiers_et_projet_daffectation_du_resultat_-_exercice_2025_-_smb_ci.pdf', '9c60affc9b01b082b9a2f8bfff02eba11e077fa00750154ac113a8f88ccb3b0b', 1),
    ('SMBC', 2024, 'EQUITY', 35294000000, 2025, 'https://www.brvm.org/sites/default/files/20260512_-_etats_financiers_et_projet_daffectation_du_resultat_-_exercice_2025_-_smb_ci.pdf', '9c60affc9b01b082b9a2f8bfff02eba11e077fa00750154ac113a8f88ccb3b0b', 1),
    ('SMBC', 2024, 'NET_INCOME', 8698000000, 2025, 'https://www.brvm.org/sites/default/files/20260512_-_etats_financiers_et_projet_daffectation_du_resultat_-_exercice_2025_-_smb_ci.pdf', '9c60affc9b01b082b9a2f8bfff02eba11e077fa00750154ac113a8f88ccb3b0b', 1),
    ('SMBC', 2025, 'TOTAL_ASSETS', 180003000000, 2025, 'https://www.brvm.org/sites/default/files/20260512_-_etats_financiers_et_projet_daffectation_du_resultat_-_exercice_2025_-_smb_ci.pdf', '9c60affc9b01b082b9a2f8bfff02eba11e077fa00750154ac113a8f88ccb3b0b', 1),
    ('SMBC', 2025, 'EQUITY', 42913000000, 2025, 'https://www.brvm.org/sites/default/files/20260512_-_etats_financiers_et_projet_daffectation_du_resultat_-_exercice_2025_-_smb_ci.pdf', '9c60affc9b01b082b9a2f8bfff02eba11e077fa00750154ac113a8f88ccb3b0b', 1),
    ('SMBC', 2025, 'NET_INCOME', 13075000000, 2025, 'https://www.brvm.org/sites/default/files/20260512_-_etats_financiers_et_projet_daffectation_du_resultat_-_exercice_2025_-_smb_ci.pdf', '9c60affc9b01b082b9a2f8bfff02eba11e077fa00750154ac113a8f88ccb3b0b', 1)
)
SELECT c.ticker, f.fiscal_year, f.standardized_account AS indicator,
       f.amount AS amount_xof, r.report_url AS source_url,
       f.source_page AS source_page, NULL::text AS tax_basis
FROM public.financial_facts AS f
JOIN public.companies AS c ON c.company_id = f.company_id
JOIN public.financial_reports AS r
  ON r.report_id = f.report_id AND r.company_id = f.company_id
WHERE r.report_status IN ('DRAFT', 'ACTIVE')
  AND r.fiscal_period = 'ANNUEL'
  AND f.standardized_account IN ('TOTAL_ASSETS', 'EQUITY', 'NET_INCOME')
  AND (
    EXISTS (
      SELECT 1 FROM rapports AS source
      WHERE source.ticker = c.ticker AND source.exercice = f.fiscal_year
        AND source.exercice_rapport = r.fiscal_year
        AND source.sha256 = r.document_sha256::text
        AND f.scale_factor = CASE WHEN source.ticker = 'SDCC' THEN 1000 ELSE 1 END
        AND (
          source.ticker <> 'BOAB' OR source.exercice <> 2024
          OR (source.exercice_rapport = 2024 AND f.standardized_account = 'TOTAL_ASSETS')
          OR (source.exercice_rapport = 2025 AND f.standardized_account IN ('EQUITY', 'NET_INCOME'))
        )
    )
    OR EXISTS (
      SELECT 1 FROM faits_pilotes AS source
      WHERE source.ticker = c.ticker AND source.exercice = f.fiscal_year
        AND source.indicateur = f.standardized_account AND source.montant = f.amount
        AND source.exercice_rapport = r.fiscal_year AND source.url = r.report_url
        AND (source.sha256 IS NULL OR source.sha256 = r.document_sha256::text)
        AND source.page = f.source_page AND f.scale_factor = 1000000
    )
  )
  AND f.fiscal_period = 'ANNUEL'
  AND f.period_basis = 'REPORTED'
  AND f.currency = 'XOF'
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
