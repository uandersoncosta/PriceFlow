# PriceFlow — Sistema Inteligente de Leitura e Gestão de Tabelas de Preços

Prova de conceito desenvolvida para a **Novo Ambiente** com o objetivo de automatizar a leitura, estruturação, validação, revisão humana e exportação de tabelas de preços de fornecedores em PDF.

## Funcionalidades

- **Gestão de fornecedores:** cadastro e listagem de fornecedores (com validação de CNPJ).
- **Upload seguro de PDFs:** validação de extensão, MIME type, assinatura real (`%PDF-`), limite de tamanho, detecção de duplicidade por hash SHA-256 e armazenamento com nome aleatório.
- **Extração híbrida:**
  - Texto digital via **PyMuPDF** e tabelas estruturadas via **pdfplumber**.
  - Fallback automático para **OCR (Tesseract)** em páginas escaneadas e **leitura visual via Gemini** quando necessário.
- **Interpretação com IA:** agente **Agno** integrado ao **Google Gemini** com saída estruturada validada por **Pydantic v2**.
- **Normalização e validação determinística:**
  - Conversão de moeda brasileira para `Decimal` feita por código (nunca por inferência da IA).
  - Diferenciação entre preço disponível, `sob consulta` (`ON_REQUEST`) e não oferecido (`NOT_OFFERED`).
  - Sinalização automática para revisão humana em casos de preço discrepante, ausência de evidência na página, duplicidade, confiança baixa, condições temporais/promocionais e correções de edição (preservando o valor impresso original).
- **Conferência humana auditável:**
  - Modal de detalhes com valor original extraído, valor validado, evidência, página de origem e histórico completo de revisões.
  - Aprovação individual, correção com justificativa obrigatória e **aprovação em massa** de itens pendentes.
- **Consulta e exportação Excel (`.xlsx`):** filtros por fornecedor, status, documento, busca textual e itens sinalizados; paginação e ordenação no servidor; exportação geral ou filtrada com `openpyxl`.
- **Dashboard:** indicadores consolidados via endpoint de resumo (`/dashboard/summary`).

## Estrutura do Projeto

```text
priceflow_novoambiente/
├── backend/                  # API FastAPI, pipeline de extração/IA e SQLite
│   ├── app/
│   │   ├── agents/           # Agente Agno + Gemini
│   │   ├── api/routes/       # Endpoints REST (/api/v1)
│   │   ├── core/             # Configurações e logging
│   │   ├── db/models/        # Modelos SQLAlchemy (Supplier, PriceDocument, PriceItem, PriceItemReview)
│   │   ├── repositories/     # Consultas e regras de agregação
│   │   ├── schemas/          # Schemas Pydantic v2
│   │   └── services/         # Extração PDF, OCR, IA, normalização, validação e exportação XLSX
│   ├── storage/documents/    # PDFs recebidos (armazenamento local)
│   ├── tests/                # Testes unitários e de integração (pytest)
│   ├── BACKEND.md            # Especificação técnica do backend
│   └── .env.example
├── frontend/                 # Aplicação React + Vite + Bootstrap
│   ├── src/
│   │   ├── api/              # Cliente Axios e serviços HTTP
│   │   ├── components/       # Layout, tabela, filtros, modal de revisão, upload e status
│   │   ├── hooks/            # Hooks de busca e polling de processamento
│   │   ├── pages/            # Dashboard, Produtos, Upload, Documentos e Fornecedores
│   │   └── utils/            # Formatação de moeda, datas e rótulos
│   ├── FRONTEND.md           # Especificação técnica do frontend
│   └── .env.example
└── README.MD
```

## Stack Tecnológica

- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x, SQLite, Agno, Google Gemini API (`google-genai`), PyMuPDF, pdfplumber, pytesseract, openpyxl, pytest.
- **Frontend:** React 19, Vite, React Router, Axios, Bootstrap 5, CSS Modules.

## Pré-requisitos

- **Python 3.11+**
- **Node.js 18+** e npm
- **Chave da API do Google Gemini** (gerada no [Google AI Studio](https://aistudio.google.com/))
- **Tesseract OCR** (opcional — recomendado para páginas digitalizadas com idiomas `por` e `eng`; sem ele, páginas escaneadas são enviadas como imagem ao Gemini)

## Como Executar

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Crie o arquivo `backend/.env` a partir de `backend/.env.example`:

```env
API_GEMINI=sua_chave_aqui
GEMINI_MODEL=gemini-2.5-flash
CORS_ORIGINS=http://localhost:5173
MAX_UPLOAD_MB=20
# TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
# CORRECTION_PRECEDENCE=APPLY
```

Inicie o servidor:

```powershell
uvicorn app.main:app --reload
```

- API: `http://localhost:8000/api/v1`
- Documentação interativa (Swagger): `http://localhost:8000/docs`
- Healthcheck: `http://localhost:8000/health`

### 2. Frontend

Em outro terminal:

```powershell
cd frontend
npm install
```

Crie o arquivo `frontend/.env` a partir de `frontend/.env.example`:

```env
VITE_API_URL=http://localhost:8000/api/v1
```

Inicie a aplicação:

```powershell
npm run dev
```

- Interface web: `http://localhost:5173`

> **Segurança:** a chave do Gemini permanece exclusivamente no `backend/.env` e nunca é exposta ao navegador.

## Principais Endpoints (`/api/v1`)

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` / `GET` | `/suppliers` | Cadastrar e listar fornecedores |
| `GET` | `/suppliers/{id}` | Consultar fornecedor |
| `POST` / `GET` | `/documents` | Enviar PDF (`202 Accepted`) e listar documentos |
| `GET` | `/documents/{id}` | Consultar status, etapa e resumo do processamento |
| `GET` | `/documents/{id}/items` | Listar itens extraídos de um documento |
| `GET` | `/products` | Consultar itens com filtros, ordenação e paginação |
| `GET` | `/products/{id}` | Detalhe do item, evidência e histórico de revisões |
| `PATCH` | `/products/{id}/review` | Aprovar ou corrigir um item |
| `POST` | `/products/review/bulk-approve` | Aprovar itens pendentes em massa |
| `GET` | `/products/export` | Exportar planilha `.xlsx` (geral ou filtrada) |
| `GET` | `/dashboard/summary` | Indicadores resumidos |

## Testes e Verificação

**Backend** (a IA é simulada nos testes automatizados):

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

**Frontend:**

```powershell
cd frontend
npm run lint
npm run build
```

## Observações da Prova de Conceito

- O processamento de PDFs usa `BackgroundTasks` do FastAPI (não é uma fila durável); ao reiniciar o servidor, documentos que ficaram em andamento são marcados automaticamente como `FAILED`.
- As tabelas do SQLite são criadas na inicialização (`create_all`).
- Para ambiente de produção, recomenda-se evoluir para PostgreSQL + Alembic, fila durável (Celery/RQ), armazenamento de arquivos em object storage e autenticação/autorização de usuários.

Para detalhes completos da especificação, consulte [backend/BACKEND.md](backend/BACKEND.md) e [frontend/FRONTEND.md](frontend/FRONTEND.md).
