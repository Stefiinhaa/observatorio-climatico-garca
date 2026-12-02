-- =====================================================================
-- CONSULTAS ANALÍTICAS — OBSERVATÓRIO CLIMÁTICO LOCAL (GARÇA - SP)
-- =====================================================================

-- 1. KPIs Consolidados do Período (KPI 1, KPI 2, KPI 3 e KPI 4 - Risco de Geada)
SELECT
    ROUND(AVG(temp_media_c), 2)                                          AS kpi1_temp_media_c,
    ROUND(AVG(amplitude_termica_c), 2)                                   AS kpi1_amplitude_media_c,
    ROUND(SUM(precipitacao_mm), 1)                                       AS kpi2_precipitacao_total_mm,
    MAX(precipitacao_mm)                                                 AS kpi2_maior_chuva_diaria_mm,
    SUM(CASE WHEN condicao_hidrica = 'Dia Seco (< 1 mm)' THEN 1 ELSE 0 END)    AS kpi3_dias_secos,
    SUM(CASE WHEN condicao_hidrica = 'Dia Chuvoso (>= 1 mm)' THEN 1 ELSE 0 END) AS kpi3_dias_chuvosos,
    SUM(CASE WHEN condicao_hidrica = 'Sem registro' THEN 1 ELSE 0 END)   AS kpi3_dias_sem_registro,
    SUM(CASE WHEN risco_geada = 'Risco de Geada (<= 2 °C)' THEN 1 ELSE 0 END) AS kpi4_dias_risco_geada
FROM vw_clima_diario_analitico;

-- 2. PA1: Extremos Térmicos Absolutos (COM TRATAMENTO DE EMPATES)
SELECT 'Maior Máxima (°C)' AS extremo, data_registro, temp_max_c AS valor_c
FROM vw_clima_diario_analitico
WHERE temp_max_c = (SELECT MAX(temp_max_c) FROM vw_clima_diario_analitico)
UNION ALL
SELECT 'Menor Mínima (°C)' AS extremo, data_registro, temp_min_c AS valor_c
FROM vw_clima_diario_analitico
WHERE temp_min_c = (SELECT MIN(temp_min_c) FROM vw_clima_diario_analitico)
ORDER BY extremo, data_registro;

-- 3. PA2: Top 5 Dias Mais Chuvosos e Participação no Total
SELECT
    data_registro,
    precipitacao_mm,
    temp_max_c,
    temp_min_c,
    ROUND(100.0 * precipitacao_mm / NULLIF((SELECT SUM(precipitacao_mm) FROM vw_clima_diario_analitico), 0), 1) AS pct_chuva_total
FROM vw_clima_diario_analitico
WHERE precipitacao_mm > 0
ORDER BY precipitacao_mm DESC
LIMIT 5;

-- 4. PA3: Comportamento Térmico — Dias Chuvosos vs. Dias Secos
SELECT
    condicao_hidrica,
    COUNT(*)                           AS qtd_dias,
    ROUND(AVG(temp_max_c), 2)          AS media_temp_max_c,
    ROUND(AVG(temp_min_c), 2)          AS media_temp_min_c,
    ROUND(AVG(amplitude_termica_c), 2) AS media_amplitude_c,
    ROUND(SUM(precipitacao_mm), 1)     AS chuva_acumulada_mm
FROM vw_clima_diario_analitico
GROUP BY condicao_hidrica;
