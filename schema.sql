-- Run inside Supabase SQL Editor if recreating from scratch
CREATE TABLE IF NOT EXISTS public.leads (
    id BIGSERIAL PRIMARY KEY,
    company_name TEXT NOT NULL,
    contact_name TEXT,
    project_name TEXT NOT NULL,
    city TEXT,
    state TEXT,
    project_type TEXT,
    unit_count INTEGER,
    status TEXT,
    notes TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS leads_norm_key ON public.leads (
    btrim(regexp_replace(lower(normalize(company_name, NFKC)), '[^[:alnum:]]+', ' ', 'g')),
    btrim(regexp_replace(lower(normalize(project_name, NFKC)), '[^[:alnum:]]+', ' ', 'g'))    
);

ALTER TABLE public.leads ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.leads FROM anon, authenticated;
REVOKE ALL ON SEQUENCE public.leads_id_seq FROM anon, authenticated;