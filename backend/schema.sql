-- Operatium database schema. Run in the Supabase SQL editor. Safe to run again.

CREATE EXTENSION IF NOT EXISTS vector;

-- Startups
CREATE TABLE IF NOT EXISTS startups (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  description TEXT NOT NULL,
  industry TEXT NOT NULL,
  stage TEXT NOT NULL DEFAULT 'idea',
  validation_score INTEGER DEFAULT 0,
  executives TEXT[] DEFAULT ARRAY['CEO','CTO','Product Manager','Product Designer','Growth & Marketing','Finance & Operations','Investor & Risk Advisor'],
  meeting_count INTEGER DEFAULT 0,
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS meetings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  startup_id UUID REFERENCES startups(id) ON DELETE CASCADE,
  meeting_type TEXT NOT NULL DEFAULT 'full_board',
  executives TEXT[] NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ DEFAULT now(),
  completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS meeting_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
  executive_role TEXT NOT NULL,
  content TEXT NOT NULL,
  message_type TEXT NOT NULL DEFAULT 'analysis',
  stage TEXT NOT NULL DEFAULT 'analysis',
  sequence_order INTEGER DEFAULT 0,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS reports (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  startup_id UUID REFERENCES startups(id) ON DELETE CASCADE,
  meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
  report_type TEXT NOT NULL DEFAULT 'full',
  content JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS decisions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  startup_id UUID REFERENCES startups(id) ON DELETE CASCADE,
  meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
  decision_text TEXT NOT NULL,
  made_by TEXT NOT NULL,
  decision_type TEXT DEFAULT 'recommendation',
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_meetings_startup_id ON meetings(startup_id);
CREATE INDEX IF NOT EXISTS idx_messages_meeting_id ON meeting_messages(meeting_id);
CREATE INDEX IF NOT EXISTS idx_reports_startup_id ON reports(startup_id);
CREATE INDEX IF NOT EXISTS idx_reports_meeting_id ON reports(meeting_id);
CREATE INDEX IF NOT EXISTS idx_decisions_startup_id ON decisions(startup_id);

-- Knowledge base (RAG). role is an executive role or 'all'; doc_type is
-- 'general' (essays, frameworks) or 'startup' (memory from past meetings).
CREATE TABLE IF NOT EXISTS knowledge_base (
  id          BIGSERIAL PRIMARY KEY,
  content     TEXT NOT NULL,
  embedding   VECTOR(768) NOT NULL,
  metadata    JSONB NOT NULL DEFAULT '{}'
);

ALTER TABLE knowledge_base
  ADD COLUMN IF NOT EXISTS role       TEXT NOT NULL DEFAULT 'all',
  ADD COLUMN IF NOT EXISTS source     TEXT,
  ADD COLUMN IF NOT EXISTS tags       TEXT[] DEFAULT ARRAY[]::TEXT[],
  ADD COLUMN IF NOT EXISTS doc_type   TEXT NOT NULL DEFAULT 'general',
  ADD COLUMN IF NOT EXISTS startup_id UUID,
  ADD COLUMN IF NOT EXISTS chunk_id   TEXT,
  ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT now(),
  ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT now();

CREATE INDEX IF NOT EXISTS knowledge_base_embedding_idx
  ON knowledge_base USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);
CREATE INDEX IF NOT EXISTS knowledge_base_role_idx ON knowledge_base (role);
CREATE INDEX IF NOT EXISTS knowledge_base_startup_id_idx ON knowledge_base (startup_id);
CREATE INDEX IF NOT EXISTS knowledge_base_doc_type_idx ON knowledge_base (doc_type);
CREATE INDEX IF NOT EXISTS knowledge_base_source_idx ON knowledge_base (source);

CREATE OR REPLACE FUNCTION match_knowledge_v2(
  query_embedding      VECTOR(768),
  p_role               TEXT  DEFAULT NULL,
  p_startup_id         UUID  DEFAULT NULL,
  p_doc_type           TEXT  DEFAULT NULL,
  match_count          INT   DEFAULT 5,
  similarity_threshold FLOAT DEFAULT 0.0
)
RETURNS TABLE (
  id BIGINT, content TEXT, metadata JSONB, role TEXT, source TEXT,
  tags TEXT[], doc_type TEXT, startup_id UUID, chunk_id TEXT, similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT kb.id, kb.content, kb.metadata, kb.role, kb.source, kb.tags,
         kb.doc_type, kb.startup_id, kb.chunk_id,
         1 - (kb.embedding <=> query_embedding)
  FROM knowledge_base kb
  WHERE (p_role IS NULL OR kb.role = p_role OR kb.role = 'all')
    AND (p_startup_id IS NULL OR kb.startup_id = p_startup_id)
    AND (p_doc_type IS NULL OR kb.doc_type = p_doc_type)
    AND 1 - (kb.embedding <=> query_embedding) >= similarity_threshold
  ORDER BY kb.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

CREATE OR REPLACE FUNCTION touch_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS update_startups_updated_at ON startups;
CREATE TRIGGER update_startups_updated_at
  BEFORE UPDATE ON startups FOR EACH ROW EXECUTE FUNCTION touch_updated_at();

DROP TRIGGER IF EXISTS knowledge_base_updated_at ON knowledge_base;
CREATE TRIGGER knowledge_base_updated_at
  BEFORE UPDATE ON knowledge_base FOR EACH ROW EXECUTE FUNCTION touch_updated_at();

-- Row level security with no policies: only the backend, which uses the
-- service role key, can read or write. The public anon key gets nothing.
ALTER TABLE startups         ENABLE ROW LEVEL SECURITY;
ALTER TABLE meetings         ENABLE ROW LEVEL SECURITY;
ALTER TABLE meeting_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports          ENABLE ROW LEVEL SECURITY;
ALTER TABLE decisions        ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_base   ENABLE ROW LEVEL SECURITY;

-- Earlier versions of this file granted everyone full access.
DROP POLICY IF EXISTS "Allow all on startups"  ON startups;
DROP POLICY IF EXISTS "Allow all on meetings"  ON meetings;
DROP POLICY IF EXISTS "Allow all on messages"  ON meeting_messages;
DROP POLICY IF EXISTS "Allow all on reports"   ON reports;
DROP POLICY IF EXISTS "Allow all on decisions" ON decisions;
