# Retrieval-Augmented Generation

## Overview
Retrieval-Augmented Generation (RAG) combines a retriever with a language model. Documents are split into chunks, each chunk is converted into a vector by an embedding model, and the vectors are stored in an index such as FAISS. At query time the system retrieves the chunks most similar to the question and passes them to the language model as context, so that answers can be grounded in, and cite, the source documents.

## Chunking
Chunk size is a trade-off. Small chunks are precise but can lose surrounding context; large chunks keep context but dilute relevance and use more of the model's context window. Splitting on headings and adding a small overlap between consecutive chunks is a common starting point.

## Hybrid retrieval and reranking
Lexical retrieval such as BM25 matches exact terms and identifiers well, while dense embeddings match meaning and paraphrases. Hybrid retrieval combines both, for example with reciprocal rank fusion. A reranker then rescores the top candidates more carefully before they are passed to the generator.

## Evaluating RAG
Retrieval is evaluated with recall at k and mean reciprocal rank against questions whose correct source is known. Answers are evaluated for correctness, relevance and faithfulness, meaning every claim is supported by the retrieved context. A RAG system should abstain and say that the evidence is insufficient when the retrieved context does not answer the question.
