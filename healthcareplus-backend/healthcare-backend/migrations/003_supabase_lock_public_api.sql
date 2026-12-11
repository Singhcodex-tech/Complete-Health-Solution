-- Run once in Supabase -> SQL Editor (the backend also does this automatically
-- on every start when SUPABASE_LOCK_PUBLIC_API=true).
-- Blocks Supabase's public REST API from reading these tables. The FastAPI
-- backend connects as `postgres`, which bypasses Row Level Security.
DO $$
DECLARE t record;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t.tablename);
  END LOOP;
  REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;
  REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon, authenticated;
END $$;
