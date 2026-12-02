# Observatório Climático Local — Garça/SP (Projeto Integrador Extensionista II)

Repositório oficial do projeto **Observatório Climático Local**, desenvolvido por **Stefani de Oliveira Santos** na disciplina de **Projeto Integrador Extensionista II** (Prof. Luiz Henrique).

## 1. Objetivo, Público-Alvo e Estágio Atual
- **Objetivo:** Coletar, validar, armazenar em banco analítico local (DuckDB) e disponibilizar em um painel interativo (Streamlit) séries históricas recentes de dados meteorológicos (30 dias consecutivos) do município de **Garça — SP**, traduzindo os números em indicadores práticos para o manejo agrícola.
- **Público-alvo / Beneficiários:** Pequenos produtores rurais, cafeicultores familiares (especialmente no acompanhamento da fase de granação em março), fruticultores, horticultores de feiras locais e técnicos de assistência rural de Garça/SP.
- **Parceiro Local e Devolutiva:** Proposta de devolutiva extensionista articulada com a **Casa da Agricultura / CATI de Garça** e cooperativas locais, utilizando o painel interativo e linguagem acessível ao produtor (como a equivalência `1 mm = 1 L/m²` e a distinção entre chuva efetiva e garoa abaixo de `1,0 mm`).
- **Estágio Atual do Projeto:** **Implementação concluída** — coleta automatizada com preservação do JSON bruto, validação com pandas, modelagem em DuckDB com restrições `CHECK` e `VIEW` analítica, consultas SQL, painel interativo em Streamlit e documentação final.

## 2. Desenho da Solução (Arquitetura do Pipeline)
```text
API Histórica Open-Meteo (ERA5-Land / Reanálise)
   │
   ▼  src/coleta.py (Python + Requests)
Preservação do JSON bruto (dados/clima_garca_bruto.json)
   │
   ▼  src/banco.py (pandas + DuckDB)
Tratamento, validações de qualidade e carga na tabela clima_diario (+ VIEW vw_clima_diario_analitico)
   │
   ▼  sql/consultas.sql (DuckDB SQL)
Cálculo das perguntas analíticas (PA1–PA3) e indicadores (KPIs)
   │
   ▼  src/app.py (Streamlit)
Painel interativo com filtros, KPIs, gráficos, tabela amigável e quadro de limitações
```

## 3. Fonte, Localidade, Período e Variáveis
- **Fonte dos Dados:** API Histórica Open-Meteo (`https://open-meteo.com/` — endpoint `https://archive-api.open-meteo.com/v1/archive`).
- **Localidade:** Garça — SP (identificador padronizado `garca_sp`; coordenadas solicitadas: Latitude `-22.2106`, Longitude `-49.6561`; fuso horário `America/Sao_Paulo`). As coordenadas efetivamente retornadas pela grade da API, a fonte e a data/hora da coleta são preservadas como metadados no banco.
- **Período Analisado:** 30 dias consecutivos (`2026-03-01` a `2026-03-30`).
- **Variáveis Selecionadas:**
  1. `temperature_2m_max` (`temp_max_c`): Temperatura máxima diária a 2 m (°C).
  2. `temperature_2m_min` (`temp_min_c`): Temperatura mínima diária a 2 m (°C).
  3. `precipitation_sum` (`precipitacao_mm`): Precipitação diária acumulada (mm).
- **Indicadores (KPIs) e Qualidade:**
  - Temperatura média do período, extremos térmicos (com tratamento de empates) e amplitude térmica diária (calculados dinamicamente na `VIEW` `vw_clima_diario_analitico`).
  - Precipitação total acumulada em 30 dias (mm) e maior volume diário (`1 mm = 1 L/m²`).
  - Distribuição de dias secos (`< 1,0 mm`, garoa que não molha a zona radicular), dias chuvosos (`>= 1,0 mm`) e contagem separada de dias sem registro (`NULL`).
  - Indicador de risco de geada e faixa térmica plausível ajustada com piso de `-5,0 °C` (evitando classificar eventos de geada como erro).
  - **Regra de ausentes:** valores ausentes (`NaN`/`NULL`) nunca são substituídos automaticamente por zero.

## 4. Estrutura de Arquivos do Repositório
```text
observatorio-climatico-garca/
├── dados/
│   ├── clima_garca_bruto.json         # Resposta original da API preservada em JSON
│   └── observatorio_garca.duckdb      # Banco de dados analítico DuckDB
├── docs/
│   └── escopo-1/
│       ├── AE1/
│       │   └── Relatorio Tecnico e Analitico AE1 - Garca SP - Stefani.pdf
│       ├── AE2-2/
│       │   └── Desenho da Solucao de Dados AE2-2 - Garca SP.pdf
│       └── Final/
│           └── Relatorio Final - Observatorio Climatico Local - Garca SP.pdf
├── sql/
│   └── consultas.sql                  # Consultas SQL das perguntas analíticas e KPIs
├── src/
│   ├── coleta.py                      # Coleta via Python + Requests e preservação do JSON
│   ├── banco.py                       # Validação com pandas, carga no DuckDB e criação da VIEW
│   └── app.py                         # Dashboard interativo em Streamlit
├── .gitignore                         # Exclusão de .venv, caches e arquivos temporários
├── requirements.txt                   # Dependências do projeto
└── README.md                          # Documentação e instruções de execução
```

## 5. Preparação do Ambiente e Instalação das Dependências

Certifique-se de possuir o Python 3.10+ instalado. No terminal, dentro da pasta raiz do projeto, execute:

**1. Criar o ambiente virtual**
```bash
python -m venv .venv
```

**2. Ativar o ambiente virtual**

No Windows (PowerShell / CMD):
```powershell
.venv\Scripts\activate
```

No Linux / macOS:
```bash
source .venv/bin/activate
```

**3. Instalar as dependências necessárias**
```bash
pip install -r requirements.txt
```

## 6. Ordem e Comandos de Execução (Como Gerar o Banco e Abrir o Painel)

Execute os scripts a partir da raiz do repositório na seguinte ordem:

**Passo 1 — Coleta dos dados na API Open-Meteo:**
Salva a resposta original integral em `dados/clima_garca_bruto.json`, validando unidades e fuso horário.
```bash
python src/coleta.py
```

**Passo 2 — Tratamento, validações e carga no DuckDB:**
Executa as checagens de qualidade com `pandas`, cria a tabela `clima_diario` e a visão `vw_clima_diario_analitico`, executa `sql/consultas.sql` e exibe o resumo no terminal.
```bash
python src/banco.py
```

**Passo 3 — Executar o dashboard interativo em Streamlit:**
Inicia o painel local no navegador (padrão `http://localhost:8501`).
```bash
streamlit run src/app.py
```

> **Nota sobre Idempotência e Integridade:** A tabela `clima_diario` utiliza chave primária composta `(localidade_id, data_registro)` com identificador padronizado (`garca_sp`), restrições `CHECK` (`precipitacao_mm >= 0` e `temp_min_c <= temp_max_c`) e carga via `INSERT OR REPLACE`. Executar `python src/banco.py` repetidas vezes não gera registros duplicados. Os campos derivados (`temp_media_c` e `amplitude_termica_c`) são calculados na `VIEW` `vw_clima_diario_analitico`.

## 7. Principais Limitações e Cuidados Éticos

- **Natureza dos dados e resolução espacial:** Os dados da API Histórica Open-Meteo provêm de modelos de reanálise atmosférica em grade (ERA5-Land / ECMWF) com resolução aproximada de **~10 km**, interpolados para a coordenada de Garça/SP. Não devem ser confundidos com medições diretas de uma estação meteorológica física ou pluviômetro instalado em uma propriedade rural específica.
- **Análise histórica vs. previsão:** Os dados retratam o diagnóstico histórico de 30 dias já ocorridos e não configuram previsão do tempo para dias futuros.
- **Recorte temporal e referência climatológica:** Uma janela de 30 dias não substitui normais climatológicas de longo prazo; sempre que possível, recomenda-se contextualizar os resultados frente às séries históricas de estações oficiais (como **INMET** e **CIIAGRO**).
- **Ética e LGPD:** Em conformidade com a Lei Geral de Proteção de Dados (Lei nº 13.709/2018), o projeto utiliza apenas coordenadas públicas da sede municipal de Garça/SP, sem coletar, armazenar ou expor dados pessoais, contatos ou localização privada de produtores rurais.