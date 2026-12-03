# Belief Revision Applied to the University Course Timetabling Problem

Implementação desenvolvida no Trabalho de Conclusão de Curso II de Ciência da Computação da Universidade Federal do Ceará (UFC), campus Quixadá. O projeto investiga a aplicação de operadores de revisão de crenças ao problema de replanejamento de horários universitários, preservando tanto quanto possível as decisões da grade original após perturbações.

## Abordagens implementadas

| Família | Critério A | Critério B |
|---|---|---|
| Kernel | `kernel-reiter` | `kernel-reiter-lex` |
| Partial Meet | `partial-meet-reiter` | `partial-meet-reiter-lex` |
| MaxSAT | `maxsat-rc2` | `maxsat-rc2-lex` |

O critério A minimiza a distância de Hamming sobre as decisões de alocação originais. O critério B minimiza lexicograficamente a distância de Hamming e a quantidade de alterações de horário. A modelagem proposicional representa as decisões de professor por turma e de horário e sala por encontro, com restrições de viabilidade e perturbações protegidas. Os experimentos finais não impõem restrições de capacidade de sala, conflitos curriculares nem limite de deslocamento temporal.

## Estrutura do projeto

- `src/timetable_revision/`: modelagem, codificação proposicional, operadores, integração SAT/MaxSAT e infraestrutura experimental.
- `scripts/`: preparação de dados, execução dos estudos, análise dos resíduos e consolidação dos resultados.
- `tests/`: testes automatizados, incluindo testes com entradas experimentais históricas.
- `data/`: dados de origem e instâncias auxiliares.
- `results/`: entradas experimentais, resultados históricos e análise consolidada.

## Ambiente e instalação

Ambiente histórico da bateria principal: Windows 11, Python 3.12.3 (64 bits), `python-sat==1.9.dev6`, `pandas==3.0.6` e `numpy==2.5.3`. O arquivo `requirements-experiments.txt` registra as versões instaladas no ambiente de consolidação. Os manifestos históricos preservam as versões registradas nas execuções originais.

A partir da raiz do repositório, em PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -VV
python -m pip install -r requirements-experiments.txt
python -m pip install --no-deps -e ".[dev,analysis]"
python -m pip check
python -m pytest -q
```

A suíte consolidada possui 241 testes. Recomenda-se Python 3.12.3 para reproduzir o ambiente histórico. O arquivo de dependências fixadas descreve o ambiente Windows de referência; outros sistemas ou versões de Python podem exigir ajustes de instalação e nova validação.

## Protocolo experimental

A base final contém 108 turmas, 210 encontros e 528 decisões de alocação originais. A bateria principal utiliza 50 cenários de cada tipo de perturbação (InvalidTime e InvalidRoom), em cada uma das duas condições de disponibilidade de salas, com seis configurações de revisão por cenário. A geração utiliza semente 2026 e probabilidades de perturbação 0,21 (InvalidTime) e 0,25 (InvalidRoom). A ordem de execução da bateria principal utiliza a semente 2026112505.

| Estudo | Condição | Execuções oficiais |
|---|---|---:|
| I | 22 salas (R22) | 600 |
| II | 13 salas (R13) | 600 |
| III | Cenário de saturação com 13 salas | 6 |
| IV | Comparação controlada de disponibilidade: R13 e R14 | 36 |
| Total | | 1.242 |

O Estudo III inclui adicionalmente a análise de 625 resíduos de cardinalidade máxima e a comparação de políticas de desempate. Essas execuções complementares não integram a contagem de 1.242 execuções oficiais. Resultados preliminares e regressões também não integram essa contagem.

### Verificar o material histórico sem reexecutar os operadores

```powershell
python scripts/analyze_final_results.py --check-only --require-all-historical-inputs
python scripts/run_final_experimental_battery.py --check-only
python scripts/run_peak_six_operator_comparison.py --check-only
python scripts/run_remainder_analysis.py --check-only --compare-historical
python scripts/run_room_availability_battery.py --check-only
```

A análise definitiva valida 27 referências históricas por hash, as tabelas de origem e as comparações experimentais. Os comandos `--check-only` não produzem novos resultados experimentais. Se ocorrer uma divergência de hash após o clone, investigue a integridade e os finais de linha dos arquivos; não substitua os hashes dos manifestos originais para contornar a validação.

### Reexecutar os quatro estudos

Os comandos seguintes utilizam as entradas históricas já preparadas. Execute-os a partir da raiz do repositório, com o ambiente instalado. Utilize diretórios de saída novos e separados das evidências históricas. A bateria principal e o estudo controlado devem manter o mesmo diretório de saída entre suas etapas, sem modificar código, entradas ou ambiente durante uma execução ou retomada.

**Estudos I e II (bateria principal):**

```powershell
python scripts/run_final_experimental_battery.py --stage pilot --output-dir ../reproducao_tcc2/main
python scripts/run_final_experimental_battery.py --stage full --output-dir ../reproducao_tcc2/main
```

A primeira etapa executa 24 configurações; a segunda, as 1.176 restantes. O limite histórico da bateria é de 300 segundos por subprocesso experimental.

**Estudo III (seis configurações no cenário de saturação):**

```powershell
python scripts/run_peak_six_operator_comparison.py --output-dir ../reproducao_tcc2/study3
python scripts/run_remainder_analysis.py --compare-historical --output-dir ../reproducao_tcc2/remainders
```

O segundo comando reproduz a análise de resíduos e compara os resultados com as evidências históricas, incluindo o desempate entre o primeiro e o último resíduo de cardinalidade máxima.

**Estudo IV (disponibilidade controlada de salas):**

```powershell
python scripts/run_room_availability_battery.py --stage 1 --output-dir ../reproducao_tcc2/study4
python scripts/run_room_availability_battery.py --stage 2 --output-dir ../reproducao_tcc2/study4
```

As duas etapas totalizam 36 configurações. As novas execuções registram os resultados em seus próprios diretórios, sem sobrescrever os arquivos históricos.

### Regenerar as entradas dos Estudos I e II

Esta etapa é opcional para a reexecução dos operadores, que utiliza as entradas históricas já armazenadas. Para verificar também o processo de preparação das instâncias e geração dos cenários:

```powershell
python scripts/prepare_experimental_data.py --data-dir data/sigaa_lemos_2026_2 --output-dir ../reproducao_tcc2/input_R22 --max-sections 0 --scenario-count 50 --invalid-time-probability 0.21 --invalid-room-probability 0.25 --seed 2026
python scripts/prepare_reduced_room_data.py --input-dir ../reproducao_tcc2/input_R22 --output-dir ../reproducao_tcc2/input_R13 --scenario-count 50 --invalid-time-probability 0.21 --invalid-room-probability 0.25 --seed 2026
```

Os novos dados devem ser comparados com as entradas históricas, e não copiados por cima delas. O Estudo II utiliza a primeira grade reduzida (`candidate_01`). As entradas dos Estudos III e IV estão preservadas nos respectivos diretórios históricos.

### Reproduzir a análise histórica

Para reconstruir as 53 tabelas e as 12 figuras da análise consolidada sem executar os operadores:

```powershell
python scripts/analyze_final_results.py --require-all-historical-inputs --output-dir ../reproducao_tcc2/analysis
```

O script lê as evidências históricas em `results/`, não os diretórios de novas execuções acima. A saída de referência é `results/final_analysis_v2/`. A comparação dos resultados de novas execuções com os históricos deve considerar os identificadores dos cenários, critérios, validade das soluções e métricas de mudança mínima, não a identidade dos tempos de execução.

## Localização das evidências experimentais

| Diretório em `results/` | Conteúdo |
|---|---|
| `final_battery_108_s50/` | Entradas R22 e resultados históricos anteriores à bateria definitiva |
| `room_reduction_13_candidates/` | Preparação das grades reduzidas |
| `room_reduction_13_scenarios/` | Cenários R13; `candidate_01` utilizado no Estudo II |
| `final_experimental_battery/` | Resultados oficiais dos Estudos I e II, plano, auditoria e manifesto |
| `room_reduction_13_peak_single_input/` | Entrada do Estudo III |
| `peak_six_operator_comparison/` | Resultados dos seis operadores no Estudo III |
| `peak_partial_meet_remainder_analysis/` | Resíduos e crenças removidas |
| `peak_partial_meet_last_tie/` | Comparação complementar de desempate |
| `room_availability_controlled_input/` | Entradas R13/R14 do Estudo IV |
| `room_availability_controlled_result/` | Resultados, comparações e auditoria do Estudo IV |
| `final_analysis_v2/` | Tabelas, figuras e manifesto da análise definitiva |

Outros diretórios históricos correspondem a etapas exploratórias ou intermediárias. Os logs de terminal `execution.log` das baterias finais não são necessários à análise e não foram versionados no commit de consolidação dos resultados.

## Interpretação e limites de reprodução

Os tempos de execução dependem do hardware, do sistema operacional, das versões das bibliotecas e da carga do ambiente. Soluções distintas podem ter o mesmo custo ótimo. A reprodução deve distinguir igualdade dos objetivos, validade da solução e identidade da grade produzida.

As consultas SAT e os tamanhos dos núcleos de insatisfatibilidade são registrados pelo oráculo utilizado em Kernel e Partial Meet. O campo `sat_max_core_size` corresponde ao maior UNSAT core retornado pelo solucionador, não necessariamente a um kernel minimal. As consultas internas do RC2 não foram instrumentadas na bateria final; valores ausentes nessas métricas não representam zero consultas.

A implementação consolidada está identificada pelo commit `e4e95a1`; os resultados definitivos foram incorporados em `5233341`. Os manifestos preservam a proveniência histórica das execuções, inclusive hashes das entradas e, quando registrados, do código original anterior à refatoração. A regressão após a refatoração verificou 66 execuções selecionadas, sem reexecutar toda a bateria principal.

## Licença

O código-fonte deste projeto é disponibilizado sob a licença
MIT, conforme o arquivo LICENSE.

Os dados institucionais e resultados experimentais são
disponibilizados para fins de reprodução científica.
A licença MIT do código não se estende automaticamente
aos dados de terceiros.