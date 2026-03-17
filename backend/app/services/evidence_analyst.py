"""
Evidence Analyst Agent.

Uses Llama-3.3-70B-Instruct (via OpenRouter) to read article excerpts/markdown 
and extract a bulleted list of sterile, objective facts relevant to the claim.
"""

import logging
from app.config import settings
from app.services.openrouter_client import get_openrouter_client

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a meticulous investigative researcher.
Your ONLY job is to read raw articles and extract a list of objective, verifiable facts related to the user's claim.

Rules:
1. You MUST NOT draw conclusions or state whether the claim is true or false.
2. You MUST NOT include your own opinion. Do not evaluate the reliability of the source.
3. Extract exactly what each source says as a sterile bullet point.
4. If the article contains no facts relevant to the claim, skip it.
5. Return ONLY a valid JSON object matching the format below.

Output format:
{
  "facts": [
    {
      "source": "Reuters",
      "fact": "Afghan officials reported fewer than 50 casualties."
    }
  ]
}
"""

def extract_facts_from_evidence(claim: str, articles: list[dict]) -> str:
    """
    Reads retrieved articles and outputs a sterile fact dossier.
    """
    logger.info(f"📚 Extracting evidence dossier for claim using {len(articles)} articles.")

    if not articles:
        return ""

    # Build the context
    context_blocks = []
    for i, art in enumerate(articles, 1):
        source = art.get("source", "Unknown")
        text = art.get("text", art.get("content", ""))[:2000] # Limit chunk length
        if len(text) > 2000:
            text += "..."
        context_blocks.append(f"--- SOURCE: {source} ---\n{text}")

    context_str = "\n\n".join(context_blocks)

    try:
        client = get_openrouter_client()
        response = client.chat.completions.create(
            model=settings.MODEL_EVIDENCE_ANALYST,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Claim: {claim}\n\nArticles:\n{context_str}"},
            ],
            temperature=0.0,  # Strict extraction
            response_format={ "type": "json_object" }
        )

        dossier = response.choices[0].message.content.strip()
        logger.info(f"✅ Generated Fact Dossier ({len(dossier)} chars)")
        return dossier

    except Exception as e:
        logger.error(f"❌ Evidence Analyst failed: {e}")
        return ""
