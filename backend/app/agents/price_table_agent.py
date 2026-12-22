from agno.agent import Agent
from agno.models.google import Gemini

from app.core.config import get_settings
from app.schemas.extraction import AIExtractionResult

INSTRUCTIONS = """\
Você interpreta tabelas de preços de fornecedores (em português do Brasil).
Extraia somente informações sustentadas pelo conteúdo fornecido.
Preserve códigos, nomes, variações, valores e unidades.
Associe cada preço à variação correta (ex.: Grade 1, Grade 2, Couro, acabamento, tecido).
Gere UM item por produto/variação com preço.
Não estime, não calcule e não corrija valores. Copie o preço em `price_text` exatamente como impresso.
Para preço ilegível, ausente ou ambíguo, retorne price_text null e marque needs_review=true com review_reason.
Para "sob consulta" use price_status=ON_REQUEST; para "—" / não oferecido use NOT_OFFERED.
Condições comerciais (prazo, frete, impostos, descontos gerais) NÃO são preço unitário:
registre-as em general_conditions ou em notes do item aplicável.
Condições ligadas a um item (promoção até uma data, preço regular após a data, saída de linha)
vão em price_condition; não crie preços inventados para elas.
Considere notas, condições e correções em TODAS as páginas, inclusive lançamentos que aparecem
depois do fechamento da tabela.
Se houver uma seção de correções que altere um preço impresso, NÃO altere o item: registre a correção
em `corrections` (código, variação, preço impresso, preço corrigido, página e trecho).
Inclua a página de origem (1-based) e um trecho literal de evidência em cada item.
Se um preço parecer incoerente com as demais variações, mantenha o valor extraído e marque needs_review.
Páginas marcadas como leitura visual vêm como imagem anexa: leia a imagem com atenção a dígitos.
Retorne somente dados compatíveis com o schema solicitado.
"""


def build_price_table_agent() -> Agent:
    s = get_settings()
    if not s.gemini_api_key:
        raise RuntimeError("API key do Gemini não configurada (API_GEMINI)")
    model = Gemini(
        id=s.gemini_model,
        api_key=s.gemini_api_key,
        temperature=s.gemini_temperature,
        timeout=s.gemini_timeout_seconds,
    )
    return Agent(
        name="PriceTableAgent",
        model=model,
        instructions=INSTRUCTIONS,
        output_schema=AIExtractionResult,
        retries=s.gemini_retries,
        delay_between_retries=2,
        exponential_backoff=True,
        markdown=False,
    )
