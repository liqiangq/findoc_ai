from app.core.config import Settings
from app.services.vector_store import SearchResult


SYSTEM_PROMPT = """You are InsureDoc AI, an insurance document assistant.
Answer only from the supplied source excerpts.
Do not provide legal, financial, or insurance advice.
If the sources are insufficient, say the uploaded document does not contain enough information.
Use clear, simple language and cite page numbers inline where useful."""


def build_answer(question: str, results: list[SearchResult], settings: Settings) -> str:
    if not results:
        return "I could not find enough information in the uploaded documents to answer that."

    if settings.llm_enabled:
        return _build_llm_answer(question, results, settings)

    return _build_extractive_answer(results)


def _build_llm_answer(question: str, results: list[SearchResult], settings: Settings) -> str:
    try:
        from openai import OpenAI

        client_kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            client_kwargs["base_url"] = settings.openai_base_url
        client = OpenAI(**client_kwargs)
        source_block = "\n\n".join(
            f"[Source {index}] {result.citation.document_name}, page {result.citation.page_number}\n{result.text}"
            for index, result in enumerate(results, start=1)
        )
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nSources:\n{source_block}",
                },
            ],
            temperature=0.1,
        )
        answer = response.choices[0].message.content
        if answer:
            return answer.strip()
    except Exception:
        pass

    return _build_extractive_answer(results)


def _build_extractive_answer(results: list[SearchResult]) -> str:
    source_lines = []
    for result in results[:3]:
        citation = result.citation
        source_lines.append(
            f"- {citation.document_name}, page {citation.page_number}: {citation.snippet}"
        )
    return (
        "The uploaded documents contain the following relevant passages. "
        "Review the cited pages before relying on the information:\n\n"
        + "\n".join(source_lines)
    )
