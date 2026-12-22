# PriceFlow – Backend

FastAPI + SQLAlchemy (SQLite) + Agno/Gemini. Especificação: [BACKEND.md](BACKEND.md).

## Executar

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Docs interativas: http://localhost:8000/docs · Prefixo da API: `/api/v1`.

## Configuração (`.env`, veja `.env.example`)

- `API_GEMINI`: chave da Gemini API (Google AI Studio, normalmente `AIza...`). Apenas no backend.
- `GEMINI_MODEL` (padrão `gemini-2.5-flash`), `CORS_ORIGINS`, `MAX_UPLOAD_MB`, `MAX_PDF_PAGES`.
- `TESSERACT_CMD`: caminho do Tesseract (opcional). Sem Tesseract, páginas escaneadas são
  enviadas como imagem ao Gemini (leitura visual).
- Regras: `MIN_CONFIDENCE`, `OUTLIER_RATIO`, `OUTLIER_MIN_GROUP`, `CORRECTION_PRECEDENCE`
  (`APPLY` aplica o preço da seção de correções preservando o impresso; `REVIEW` só sinaliza).

## Testes

```powershell
python -m pytest
```

A IA é simulada nos testes (casos do PDF de exemplo: JAT-02, CAM-01, QUA-45, ALE-65, página 5).

## Observações

- Processamento via `BackgroundTasks` (não durável): ao reiniciar, documentos em andamento viram `FAILED`.
- Sem migrações: as tabelas são criadas na inicialização (`create_all`). Use Alembic em produção.
