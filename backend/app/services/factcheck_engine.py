import logging
import difflib
from app.services.claim_normalizer import normalize_claim
from app.services.spell_corrector import correct_claim_text
from app.database import SessionLocal
from app.services.history_service import save_fact_check, search_fact_checks

# Multi-LLM Agents
from app.services.claim_extractor import extract_primary_claims
from app.services.query_expander import generate_search_queries
from app.services.evidence_retriever import retrieve_relevant_evidence
from app.services.evidence_analyst import extract_facts_from_evidence
from app.services.factcheck_judge import generate_verdict_from_dossier
from app.services.validation_agent import validate_reasoning_logic
from app.services.confidence_engine import calculate_confidence
from app.services.evidence_consensus import analyze_evidence_consensus

logger = logging.getLogger(__name__)

def run_fact_check_pipeline(raw_input: str) -> dict:
    """
    Run the complete Multi-LLM fact-checking pipeline.

    Flow:
    Input -> LLM Claim Extractor -> LLM Query Expander -> Parallel Search APIs -> 
    LLM Evidence Analyst -> LLM Fact-Check Judge -> LLM Validator -> Confidence Engine -> Output
    """
    logger.info(f"🚀 Starting Multi-LLM pipeline for input: '{raw_input}'")

    # ── Step 0: Input Pre-processing & Claim Extraction (LLM 1) ──
    claims = extract_primary_claims(raw_input)
    
    # We will process the primary extracted claim. 
    primary_claim = claims[0] if claims else raw_input
    corrected_claim = correct_claim_text(primary_claim)
    norm_claim = normalize_claim(corrected_claim)
    logger.info(f"🧼 Target normalized claim: '{norm_claim}'")
    
    # DB Check for fast path
    db = SessionLocal()
    try:
        past_checks = search_fact_checks(db, norm_claim, limit=5)
        for pc in past_checks:
            if difflib.SequenceMatcher(None, norm_claim.lower(), pc.claim.lower()).ratio() > 0.85:
                logger.info("⚡ FAST PATH: Found similar historic fact-check in DB.")
                return {
                    "original_claim": raw_input,
                    "corrected_claim": corrected_claim,
                    "normalized_claim": norm_claim,
                    "verdict": pc.verdict,
                    "confidence": pc.confidence,
                    "confidence_breakdown": {"cached": True},
                    "explanation": pc.explanation,
                    "evidence": pc.evidence
                }
    finally:
        db.close()

    # ── Step 1: Query Expansion (LLM 2) ──────────────────────────
    logger.info("🔍 Step 1: Generating search queries via LLM...")
    expanded_queries = generate_search_queries(norm_claim)
    if not expanded_queries:
        expanded_queries = [norm_claim]

    # ── Step 2: RAG Retrieval (Parallel Live Search) ─────────────
    logger.info("📰 Step 2: RAG Retrieval via Parallel Search APIs...")
    retrieval = retrieve_relevant_evidence(norm_claim, expanded_queries, top_k=5)
    relevant_articles = retrieval.get("relevant_articles", [])

    if not relevant_articles:
        logger.warning("No relevant news articles found. Triggering Knowledge Graph Fallback...")
        from app.services.knowledge_graph import fetch_knowledge_graph_fallback
        fallback_results = fetch_knowledge_graph_fallback(norm_claim)
        
        if fallback_results:
            logger.info("Found fallback facts from Knowledge Graph.")
            relevant_articles = fallback_results
        else:
            return _build_unverified_response(raw_input, corrected_claim, norm_claim)

    # ── Step 3: Evidence Analyst (LLM 3) ─────────────────────────
    logger.info("📝 Step 3: LLM Evidence Analyst extracting facts...")
    fact_dossier = extract_facts_from_evidence(norm_claim, relevant_articles)

    consensus_status, agreement_score = analyze_evidence_consensus(norm_claim, relevant_articles)
    
    if consensus_status == "CONTRADICTION" and not fact_dossier:
        return _build_dispute_response(raw_input, corrected_claim, norm_claim, relevant_articles)

    # ── Step 4: Fact-Check Judge (LLM 4) ─────────────────────────
    logger.info("⚖️ Step 4: LLM Fact-Check Judge evaluating dossier...")
    judge_result = generate_verdict_from_dossier(norm_claim, fact_dossier)
    
    verdict = judge_result["verdict"]
    explanation = judge_result["explanation"]
    llm_confidence = judge_result["confidence"]

    # ── Step 5: Validation Agent (LLM 5) ─────────────────────────
    logger.info("🛡️ Step 5: Validation Agent verifying logic...")
    is_logical = validate_reasoning_logic(verdict, explanation)
    
    if not is_logical:
        logger.warning("Validation Failed! Attempting one retry of the Judge...")
        # Self-correction loop: Ask judge to try again
        judge_result_retry = generate_verdict_from_dossier(norm_claim, fact_dossier + "\n\nCRITICAL NOTE: Ensure your explanation strictly aligns with your verdict.")
        verdict = judge_result_retry["verdict"]
        explanation = judge_result_retry["explanation"] + " (Self-Corrected)"
        llm_confidence = judge_result_retry["confidence"]

    # ── Step 6: Multi-signal confidence scoring ───────────────────
    logger.info("📊 Step 6: Calculating multi-signal confidence...")
    
    confidence_result = calculate_confidence(
        llm_confidence=llm_confidence,
        evidence_list=relevant_articles,
        agreement_score=agreement_score
    )

    # ── Step 7: Build final response ──────────────────────────────
    result = {
        "original_claim": raw_input,
        "corrected_claim": corrected_claim,
        "normalized_claim": norm_claim,
        "verdict": verdict,
        "confidence": confidence_result["final_confidence"],
        "confidence_breakdown": {
            "llm_confidence": confidence_result["llm_confidence"],
            "avg_similarity": confidence_result["avg_similarity"],
            "avg_source_score": confidence_result["avg_source_score"],
            "agreement_score": confidence_result["agreement_score"]
        },
        "explanation": explanation,
        "evidence": relevant_articles,
    }

    logger.info(
        f"✅ Pipeline complete: {result['verdict']} "
        f"({result['confidence']:.0%} confidence)"
    )

    _save_to_db(result)
    return result

def _build_unverified_response(raw, corrected, norm):
    return {
        "original_claim": raw,
        "corrected_claim": corrected,
        "normalized_claim": norm,
        "verdict": "UNVERIFIED",
        "confidence": 0.3,
        "confidence_breakdown": {
            "llm_confidence": 0.0,
            "avg_similarity": 0.0,
            "avg_source_score": 0.0,
            "agreement_score": 0.0
        },
        "explanation": "No relevant evidence could be found via live multi-source search to verify this claim.",
        "evidence": [],
    }

def _build_dispute_response(raw, corrected, norm, evidence):
    result = {
        "original_claim": raw,
        "corrected_claim": corrected,
        "normalized_claim": norm,
        "verdict": "UNVERIFIED",
        "confidence": 0.3,
        "confidence_breakdown": {
            "llm_confidence": 0.0,
            "avg_similarity": 0.0,
            "avg_source_score": 0.0,
            "agreement_score": 0.0
        },
        "explanation": "Significant contradiction detected across extracted highly credible sources. The claim cannot be reliably resolved as True or False without further context.",
        "evidence": evidence
    }
    _save_to_db(result)
    return result

def _save_to_db(result: dict):
    logger.info("💾 Saving result to history database...")
    db = SessionLocal()
    try:
        save_fact_check(
            db=db,
            original_claim=result["original_claim"],
            claim=result["corrected_claim"],
            verdict=result["verdict"],
            confidence=result["confidence"],
            explanation=result["explanation"],
            evidence=result["evidence"]
        )
    except Exception as e:
        logger.error(f"DB Save exception: {e}")
    finally:
        db.close()
