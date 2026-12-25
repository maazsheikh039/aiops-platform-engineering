# Ticket Intelligence NLP Microservice

CPU-only AIOps NLP pipeline combining a fine-tuned BERT-Mini ticket classifier, `all-MiniLM-L6-v2` semantic KB retrieval and duplicate detection, log-masked KMeans + c-TF-IDF clustering, and a hybrid spaCy NER (`entity_ruler` + statistical model) behind an offline-ready FastAPI container.

## Architecture
- **Classifier**: `google/bert_uncased_L-4_H-256_A-4` benchmarked against TF-IDF + Logistic Regression on in-domain and OOD tickets.
- **KB Search & Dedup**: Sentence-transformer cosine retrieval evaluated with Recall@k and configurable duplicate thresholds.
- **Clustering**: Priority/host/IP/number masking prior to embedding clustering and class-based TF-IDF topic extraction.
- **Hybrid NER**: Deterministic `entity_ruler` regex patterns for IPs and error codes ahead of a trained spaCy `ner` pipe.
- **Serving**: FastAPI `/health` and `/analyze` endpoints packaged in a non-root Docker image with `HF_HUB_OFFLINE=1`.
