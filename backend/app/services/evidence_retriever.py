"""
Evidence Retriever Service (Persistent RAG with Cross-Encoder Re-Ranking).

Orchestrates the retrieval pipeline:
1. Embed the claim.
2. Search persistent FAISS vector database.
3. If sufficient matches exist, return them instantly.
4. Else, fetch live articles via multi-source search.
5. Download and extract articles in parallel (Jina Reader).
6. Chunk text and ingest into FAISS.
7. Re-query to get top 15.
8. Re-rank top 15 using Cross-Encoder to find top 5.
"""

import logging
import concurrent.futures
from typing import Dict, List, Any
from app.services.vector_store import VectorStore
from app.services.multi_source_search import multi_source_search
from app.services.article_extractor import extract_article
from app.services.chunk_service import chunk_text
from app.services.re_ranker import rerank_evidence

logger = logging.getLogger(__name__)

def retrieve_relevant_evidence(claim: str, queries: List[str], top_k: int = 5) -> Dict[str, Any]:
    """
    RAG Retrieval Pipeline using FAISS, Parallel Article Extraction, and Cross-Encoder Re-Ranking.
    """
    logger.info(f"🎯 RAG Retrieval for claim: '{claim}'")
    store = VectorStore()
    
    # 1. Start with historically stored FAISS chunks
    historical_results = store.search(claim, top_k=15)
    
    high_quality_results = [r for r in historical_results if r.get('score', 0) > 0.6]
    
    if len(historical_results) >= 5 and len(high_quality_results) >= 3:
        logger.info(f"⚡ FAST PATH RAG: Found {len(historical_results)} good semantic matches in FAISS. Re-ranking...")
        ranked_top_k = rerank_evidence(claim, historical_results, top_k=top_k)
        return {"claim": claim, "relevant_articles": ranked_top_k}

    logger.info("⚠️ Insufficient context in persistent DB. Falling back to live search...")
    
    # 2. Live Search
    live_articles = multi_source_search(queries)
    
    if not live_articles:
        logger.warning("Live search returned no articles.")
        # Fallback to whatever we had
        ranked_fail = rerank_evidence(claim, historical_results, top_k=top_k) if historical_results else []
        return {"claim": claim, "relevant_articles": ranked_fail}
        
    # 3. Parallel Article Extraction (Jina Reader)
    logger.info(f"📥 Extracting {len(live_articles)} articles in parallel...")
    extracted_data = []
    
    def fetch_and_parse(article_meta: Dict) -> Dict:
        url = article_meta.get("url")
        if not url:
            return None
        full_art = extract_article(url)
        if full_art and full_art.get("text"):
            # Merge API metadata with extracted text
            merged = article_meta.copy()
            merged["text"] = full_art["text"]
            merged["summary"] = full_art.get("summary", "")
            return merged
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(fetch_and_parse, art) for art in live_articles]
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if res:
                extracted_data.append(res)
                
    # 4. Chunk Extracted Markdown Documents
    all_chunks = []
    for art in extracted_data:
        chunks = chunk_text(art["text"], art, chunk_size=800, chunk_overlap=100)
        all_chunks.extend(chunks)
        
    # 5. Ingest into Persistent FAISS database
    if all_chunks:
        added = store.add_documents(all_chunks)
        logger.info(f"📥 Ingested {added} new article chunks into FAISS.")
    else:
        logger.info("📥 No valid chunks extracted from live articles.")
        
    # 6. Re-query FAISS for the broadest top 15 matches (now featuring the new data)
    enhanced_results = store.search(claim, top_k=15)
    
    # 7. Cross-Encoder Re-Ranking to find absolute best 5 chunks
    if not enhanced_results:
        return {"claim": claim, "relevant_articles": []}
        
    logger.info(f"⚖️ Re-ranking Top 15 semantic matches with Cross-Encoder...")
    best_chunks = rerank_evidence(claim, enhanced_results, top_k=top_k)
    
    return {"claim": claim, "relevant_articles": best_chunks}
