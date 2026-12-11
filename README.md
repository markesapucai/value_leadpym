# LeadPym

### Dados financeiros mais claros. Decisões mais conscientes.

A **LeadPym** é uma aplicação em desenvolvimento que transforma extratos bancários em uma visão de fluxo de caixa para pequenos negócios. A proposta é ajudar empreendedores a entender suas movimentações, organizar categorias, acompanhar metas e receber recomendações em linguagem acessível.

O projeto combina um painel web, importação de arquivos e uma camada de análise financeira com geração opcional de relatório por inteligência artificial.

> **Estágio do projeto:** protótipo em evolução. Os resultados precisam ser conferidos com os extratos originais e não substituem uma análise contábil ou uma consultoria profissional.

---

## O problema que queremos resolver

Quem administra um pequeno negócio nem sempre tem tempo, ferramentas ou apoio especializado para transformar dados financeiros em decisões. Os números acabam espalhados em extratos e planilhas, enquanto perguntas importantes continuam abertas:

- Quanto entrou e quanto saiu no período?
- Quais categorias concentram os gastos?
- O movimento de caixa está próximo das metas definidas?
- Quais lançamentos ainda precisam ser classificados?
- Que ações merecem investigação a partir desses dados?

A LeadPym busca reduzir essa distância: **organizar as movimentações, mostrar o que os dados permitem observar e apoiar os próximos passos do empreendedor**.

## Como funciona

```mermaid
flowchart LR
    A["Cadastro e login"] --> B["Criar ou selecionar conta"]
    B --> C["Importar extrato CSV ou XLSX"]
    C --> D["Conferir resumo da importação"]
    D --> E["Revisar categorias"]
    E --> F["Explorar fluxo de caixa e metas"]
    F --> G["Gerar relatório com IA"]
```

1. **Acesse sua conta:** crie um usuário e entre na aplicação.
2. **Identifique a conta bancária:** crie ou selecione uma conta para associar os novos extratos.
3. **Envie um extrato:** importe um arquivo CSV ou XLSX por vez. Se desejar, informe a data e o saldo existente imediatamente antes dos lançamentos dessa data.
4. **Confira a importação:** veja o total de linhas lidas, válidas e descartadas, além dos lançamentos identificados como possíveis duplicatas.
5. **Revise a análise:** acompanhe o movimento líquido, as categorias, as metas e a estimativa de saldo por conta.
6. **Gere um relatório:** quando o serviço de IA estiver configurado, solicite recomendações em Markdown com base nos indicadores disponíveis.

## O que a aplicação já oferece

| Recurso | Descrição |
| --- | --- |
| Cadastro e autenticação | Acesso por e-mail e senha com token JWT. |
| Contas e extratos | Identificação de contas e associação dos novos lançamentos aos arquivos importados. |
| Importação | Leitura de CSV e XLSX, com resumo das linhas processadas e das possíveis duplicatas. |
| Categorização | Classificação inicial por regras e revisão manual de lançamentos pendentes. |
| Dashboard | Movimento de caixa, indicadores por categoria, metas e orçamentos disponíveis para o período. |
| Saldo estimado | Saldo declarado mais as movimentações importadas a partir da data informada. |
| Relatório com IA | Geração opcional de recomendações com base em indicadores agregados. |

## O que os números significam

- **Movimento líquido** é a diferença entre entradas e saídas importadas no período. Ele não é, por si só, lucro contábil.
- **Saldo estimado** parte do saldo informado pelo usuário e soma as movimentações importadas desde a data correspondente. Extratos ausentes, linhas descartadas e duplicatas podem causar diferenças em relação ao banco.
- **Categorias automáticas** são sugestões baseadas nas regras disponíveis. Revise os lançamentos, especialmente antes de usar os indicadores para tomar decisões.
- **Relatório de IA** é um apoio à interpretação dos dados disponíveis. Confira os valores, as hipóteses e as recomendações antes de agir.

Os lançamentos importados antes da criação do recurso de contas continuam no consolidado, sem associação automática a uma conta.

## Tecnologias

**Frontend**

- React e React Router
- Vite
- Recharts e React Toastify

**Backend**

- Python e Flask
- SQLAlchemy e Flask-JWT-Extended
- Pandas, NumPy e OpenPyXL
- Gemini para geração opcional de relatório

**Dados**

- SQLite para desenvolvimento local
- PostgreSQL como opção de banco configurável

## Estrutura do projeto

```text
VALUE/
├── backend/
│   ├── app.py                    # Aplicação Flask e rotas
│   ├── models.py                 # Modelos do banco de dados
│   ├── parsers.py                # Leitura e padronização dos extratos
│   ├── normalizer.py             # Normalização das descrições
│   ├── rules_engine.py           # Regras de categorização na importação
│   ├── o_script_universal.py     # Análise de fluxo de caixa
│   ├── ai_handler.py             # Integração com IA
│   ├── test_main_flow.py         # Testes de integração com dados fictícios
│   └── requirements.txt
│
├── leadpym-frontend/
│   ├── src/
│   │   ├── components/           # Componentes compartilhados
│   │   ├── pages/                # Páginas da aplicação
│   │   └── App.jsx               # Rotas do frontend
│   ├── public/                   # Imagens e arquivos estáticos
│   └── package.json
│
└── README.md
```

## Começando

As instruções abaixo usam **PowerShell no Windows** e partem da raiz do repositório. Você precisará de Python, Node.js e npm instalados.

### 1. Configure o backend

Abra um terminal na raiz do projeto:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Se o PowerShell bloquear a ativação do ambiente virtual, você pode usar o Python do ambiente diretamente, por exemplo: `.\venv\Scripts\python.exe -m pip install -r requirements.txt`.

Crie o arquivo `backend/.env` com os valores abaixo:

```dotenv
DATABASE_URL=sqlite:///leadpym.db
JWT_SECRET_KEY=troque-por-uma-chave-longa-e-unica
# GOOGLE_API_KEY=sua-chave-do-gemini
```

| Variável | Para que serve |
| --- | --- |
| `DATABASE_URL` | Endereço do banco de dados usado pelo SQLAlchemy. O exemplo cria um banco SQLite local. |
| `JWT_SECRET_KEY` | Chave de assinatura dos tokens de acesso. Use um valor secreto e único. |
| `GOOGLE_API_KEY` | Necessária para gerar o relatório com IA; as demais funções não dependem dela. |

Não compartilhe o arquivo `.env` nem use os valores de exemplo como credenciais reais.

Ainda na pasta `backend`, crie as tabelas e inicie a API:

```powershell
python -m flask --app app create-db
python run.py
```

A API inicia em **http://127.0.0.1:5000**.

> Em uma instalação existente, faça um backup antes de atualizar. O comando `create-db` cria tabelas ausentes sem apagar os dados, mas não altera automaticamente tabelas antigas que precisem de migração.

### 2. Inicie o frontend

Em outro terminal, a partir da raiz do projeto:

```powershell
cd leadpym-frontend
npm install
npm run dev
```

Abra o endereço informado pelo Vite no terminal. O frontend está configurado no código para chamar a API em `http://127.0.0.1:5000`; ambos devem estar acessíveis no computador onde o navegador é executado.

## Testes e comandos úteis

Na pasta `backend`:

```powershell
python -m unittest test_main_flow -v
```

Os testes de integração usam dados fictícios e SQLite em memória. Eles cobrem partes do fluxo de autenticação, importação, contas, saldo estimado, categorias, metas e solicitação de relatório. A resposta da IA é simulada nos testes; isso não valida a comunicação real com o provedor.

Na pasta `leadpym-frontend`:

```powershell
npm run dev       # servidor de desenvolvimento
npm run build     # build de produção
npm run lint      # análise estática
npm run preview   # visualização local do build
```

## API em resumo

As rotas protegidas recebem o token no cabeçalho `Authorization: Bearer <token>`.

| Método | Rota | Finalidade |
| --- | --- | --- |
| `POST` | `/register` | Criar usuário. |
| `POST` | `/login` | Autenticar e obter token. |
| `GET`, `POST` | `/api/accounts` | Listar ou criar contas do usuário. |
| `GET` | `/api/accounts/<id>/balance` | Consultar o saldo estimado de uma conta. |
| `POST` | `/upload` | Importar extrato em `multipart/form-data`. |
| `GET` | `/api/dashboard-data` | Consultar análise do período. |
| `POST` | `/api/bulk-save-rules` | Salvar regras de categorização. |
| `GET`, `POST` | `/api/metas` | Consultar ou salvar metas. |
| `GET`, `POST` | `/api/orcamento` | Consultar ou salvar orçamento. |
| `POST` | `/api/generate-report` | Solicitar relatório gerado por IA. |

O envio aceita arquivos CSV e XLSX, com limite de **10 MB por requisição**. A interface atual envia um arquivo por vez.

## Limitações e próximos passos

A LeadPym ainda está em desenvolvimento. Entre os pontos que merecem atenção:

- **Conferência de dados:** a detecção automática de colunas e categorias precisa ser validada com formatos reais de diferentes bancos.
- **Duplicatas:** arquivos idênticos são identificados por conta, mas a comparação de lançamentos entre extratos sobrepostos continua sujeita a ambiguidades.
- **Saldo:** a aplicação não comprova a continuidade dos extratos. O saldo estimado pode divergir do saldo bancário.
- **Fontes de dados:** a importação atual é voltada a extratos; relatórios de vendas ainda precisam de um fluxo próprio.
- **Indicadores:** lucro contábil, DRE e rentabilidade exigem dados e validações adicionais. As telas antigas de DRE e dossiê ainda precisam de revisão.
- **IA:** é necessário validar a integração real, a qualidade das recomendações e o tratamento dos dados antes do uso com clientes.
- **Implantação:** a URL da API está fixa no frontend, e ainda são necessários ajustes de configuração, segurança e operação para uso em produção.

## Visão de futuro

A evolução do projeto passa por tornar a importação mais confiável, integrar diferentes fontes de dados e transformar a análise em um acompanhamento recorrente: identificar mudanças, ajudar na priorização e acompanhar o resultado das ações ao longo do tempo.
