CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks (
    id          BIGSERIAL PRIMARY KEY,
    source      TEXT NOT NULL,          -- 'kubernetes' | 'terraform'
    doc_path    TEXT NOT NULL,          -- citation id, e.g. content/en/docs/.../x.md
    doc_title   TEXT NOT NULL,
    section     TEXT NOT NULL,
    chunk_index INT NOT NULL,
    text        TEXT NOT NULL,
    embedding   vector(384) NOT NULL,
    tsv         tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED
);

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw
    ON chunks USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS chunks_tsv_gin ON chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_doc_path_idx ON chunks (doc_path);
