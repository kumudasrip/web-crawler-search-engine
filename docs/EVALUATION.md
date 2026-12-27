# Search and indexing evaluation

M3 provides a repeatable baseline benchmark for the in-memory inverted index and TF-IDF ranker.

Run it from the repository root:

```bash
python -m backend.scripts.benchmark_index --documents 1000
```

The script reports:

- number of indexed documents;
- number of unique terms;
- index build time;
- search and ranking time; and
- number of returned top results.

The benchmark is intended for relative comparisons after indexing changes. Run it on the same machine and with the same document count when comparing results. It is not a production capacity guarantee.

M3 regression coverage also verifies that updating a page removes old terms, deleting a page removes it from search, AND/OR matching behaves as specified, and highlighted snippets escape page content before adding `<mark>` tags.
