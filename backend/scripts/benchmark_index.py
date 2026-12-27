"""Small repeatable benchmark for the in-memory index and TF-IDF ranker."""

import argparse
import time

from backend.app.indexer import InvertedIndex, TfIdfRanker, Tokenizer


def run(document_count: int) -> None:
    tokenizer = Tokenizer()
    index = InvertedIndex()
    started = time.perf_counter()
    for page_id in range(document_count):
        text = f'page {page_id} python crawler search engine indexing benchmark'
        index.index_document(page_id, tokenizer.tokenize(text))
    build_seconds = time.perf_counter() - started

    ranker = TfIdfRanker(index)
    query_terms = tokenizer.tokenize('python crawler search')
    started = time.perf_counter()
    matches = index.search(query_terms)
    ranked = ranker.rank_results(query_terms, list(matches), top_k=10)
    search_seconds = time.perf_counter() - started

    print(f'documents={document_count}')
    print(f'unique_terms={index.size()}')
    print(f'build_seconds={build_seconds:.6f}')
    print(f'search_seconds={search_seconds:.6f}')
    print(f'top_results={len(ranked)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--documents', type=int, default=1000)
    run(parser.parse_args().documents)
