# Data Pilot

Painel didático de vendas com chat em português. O Pandas prepara os dados, funções Python calculam os indicadores, Streamlit apresenta o painel e Plotly desenha a receita mensal. O GroqCloud escolhe ferramentas locais de Python e explica os resultados; não é responsável por calcular os números.

> **Dados:** `data/sales.csv` é uma base sintética, determinística e criada para esta reconstrução. Não é o CSV original do professor e não contém registros reais de clientes. Tem 225 linhas. O ETL cria localmente `data/processed/sales_clean.csv` ao iniciar o app.

## Tecnologias e módulos

- Python 3.10+, pandas, Streamlit, Plotly, SDK `openai` compatível e python-dotenv.
- pytest para testes locais; não há dependência extra do SDK Groq.

| Arquivo | Responsabilidade |
|---|---|
| `src/app.py` | Dashboard, filtro de categoria e interface de conversa |
| `src/data_processor.py` | Leitura, validação, limpeza e persistência dos CSVs |
| `src/metrics.py` | Cálculo das métricas em Python |
| `src/charts.py` | Gráfico mensal Plotly |
| `src/formatting.py` | Apresentação de moeda e percentuais no padrão brasileiro |
| `src/tools.py` | Schemas e catálogo de ferramentas permitidas |
| `src/chat.py` | Histórico e ciclo limitado de Function Calling |
| `src/llm_client.py` | Cliente GroqCloud, configuração do modelo e mensagens seguras de erro |
| `src/generate_sample_data.py` | Geração reproduzível da base didática |
| `tests/` | Testes de ETL, métricas, dashboard, formatação e ferramentas |

## Estrutura

```text
data-pilot/
├── data/
│   ├── sales.csv
│   └── processed/                 # CSV limpo local, regenerado pelo app
├── screenshots/                   # pasta reservada a capturas reais
├── src/                           # aplicação e módulos descritos acima
├── tests/                         # testes automatizados
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
└── requirements.txt
```

## Instalação e execução

Na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e ".[dev]"
streamlit run src/app.py
```

No macOS/Linux, ative o ambiente com `source .venv/bin/activate`. O dashboard, ETL, filtros, gráficos e métricas funcionam sem credencial. A primeira execução prepara `data/processed/sales_clean.csv`. Para regenerar os dados de exemplo: `python src/generate_sample_data.py`.

## Métricas e regras

O ETL valida campos essenciais, datas e números; rejeita quantidades vazias, inválidas, fracionárias ou não positivas, preços negativos e pedidos com atributos incompatíveis. Remove apenas linhas integralmente duplicadas e calcula receita por linha como quantidade × preço unitário. O arquivo limpo usa `;` como separador e vírgula como decimal.

- Receita, pedidos, ticket médio, unidades e clientes únicos usam pedidos concluídos.
- Cancelamento = pedidos cancelados distintos ÷ pedidos totais distintos × 100.
- O filtro de categoria é aplicado aos indicadores, série mensal e contexto enviado às ferramentas.
- Valores são formatados em pt-BR, por exemplo `R$ 326.954,25` e `25,78%`.

## GroqCloud e Function Calling

O cliente usa o SDK OpenAI existente com endpoint compatível do GroqCloud. O modelo fixado é `openai/gpt-oss-20b`. `src/llm_client.py` rejeita outro valor em `GROQ_MODEL` para evitar troca inadvertida de modelo. O modelo documentado oferece uso de ferramentas e a mensagem do assistente é preservada no histórico, incluindo campos adicionais retornados pelo provedor. O projeto não define chamadas paralelas; as funções são executadas em sequência pelo código local.

O ciclo é: pergunta → modelo escolhe uma ferramenta → Python valida e executa → resultado Python volta com o `tool_call_id` → modelo explica. O retorno à IA contém os valores numéricos calculados e, ao lado, a apresentação pt-BR preparada pelo Python para evitar formatação ambígua. A interface exibe separadamente a evidência formatada. Cada resposta tem limite de `max_completion_tokens=1024`; se o provedor indicar `finish_reason=length`, a aplicação informa que a resposta ficou incompleta e não repete a chamada automaticamente. Há limite de quatro rodadas e de dezesseis execuções numa pergunta. Não há retries automáticos nem fallback para outro modelo/provedor.

Ferramentas disponíveis:

| Ferramenta | Resultado calculado em Python |
|---|---|
| `sales_summary` | Receita, pedidos concluídos, ticket médio, unidades, clientes e indicadores associados |
| `monthly_revenue` | Receita de pedidos concluídos por mês |
| `cancellation_rate` | Cancelamentos distintos sobre todos os pedidos distintos |
| `revenue_per_customer` | Melhoria: receita concluída média por cliente único |

### Configurar a chave local

1. Confira no console GroqCloud que a organização continua no plano **Free** e que `openai/gpt-oss-20b` está nos limites da conta. Não faça upgrade, não adicione método de pagamento ou créditos.
2. Copie `.env.example` para `.env` na raiz do projeto.
3. Edite `.env` localmente e preencha `GROQ_API_KEY` com a chave criada pelo proprietário. Nunca a envie no chat, terminal compartilhado, README, captura ou GitHub.
4. Mantenha `GROQ_MODEL=openai/gpt-oss-20b` e reinicie o Streamlit.

Sem `GROQ_API_KEY`, a tela de conversa informa a configuração pendente e desativa apenas o campo de pergunta. Uma chave ausente ou incorreta, timeout, conexão indisponível ou limite excedido resulta em aviso legível; nenhuma troca automática de modelo é feita.

### Custo e limites conhecidos

A conta foi informada pelo proprietário como Free, com limites de modelo consultados no console em 22/12/2026. Os limites são por organização e podem variar; a página oficial apresenta os limites atuais por plano e recomenda conferir os limites exatos da organização no console. O modelo também tem preço listado para o Developer tier. **A gratuidade depende de permanecer no Free tier**: o projeto não altera planos, não adiciona pagamento e não solicita upgrade.

Fontes oficiais consultadas:

- [Groq OpenAI Compatibility](https://console.groq.com/docs/openai)
- [GPT OSS 20B: modelo, preço e capacidades](https://console.groq.com/docs/model/openai/gpt-oss-20b)
- [Tool Use e modelos compatíveis](https://console.groq.com/docs/tool-use/overview)
- [Rate Limits](https://console.groq.com/docs/rate-limits)
- [Billing FAQs](https://console.groq.com/docs/billing-faqs)

## Testes

```powershell
python -m pytest -q
```

Os testes automatizados que dependem do provedor usam mocks; eles não comprovam a integração real. A suíte local aprovou **63 testes**, sem falhas ou testes ignorados. Além da cobertura de ETL, métricas, configuração do cliente, erros simulados e dashboard sem chave, os testes verificam preservação de números e caracteres acentuados, envio de números e formatação pt-BR no retorno da ferramenta, serialização mensal com o `tool_call_id` correspondente, limite de saída por chamada, rejeição de respostas truncadas e renderização de valores e evidência Python na interface. A validação real de 22/12/2026 acionou `sales_summary`, `cancellation_rate` e `monthly_revenue`; a pergunta mensal também foi validada na interface. As chamadas reais não fazem parte da suíte automatizada.

## Evidências e publicação

`screenshots/` contém três capturas reais em PNG: `01_dashboard_principal.png` mostra o painel geral, `02_dashboard_com_filtro.png` mostra a categoria Casa selecionada e os indicadores filtrados, e `03_chat_receita_mensal.png` mostra a pergunta real, a resposta com os doze meses e a seção de evidência calculada pelo Python. Não registre credenciais em capturas. O repositório está publicado no GitHub. As três capturas reais em PNG documentam o painel geral, o filtro de categoria Casa e a interação do chat com a ferramenta de receita mensal. O arquivo `.env`, o ambiente virtual, os caches e o CSV processado permanecem excluídos do controle de versão pelas regras do `.gitignore`.
