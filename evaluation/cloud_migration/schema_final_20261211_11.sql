--
-- PostgreSQL database dump
--

\restrict vlAmaxTiJrbWqap5ig8bXHrTDHNllfcEwOjhGRvpyA0O1NQqzcovMgdURZXt4ij

-- Dumped from database version 17.12
-- Dumped by pg_dump version 17.12

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: anomaly_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.anomaly_results (
    id uuid NOT NULL,
    resume_id uuid NOT NULL,
    model_version character varying(128) NOT NULL,
    flags jsonb NOT NULL,
    review_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    application_id uuid,
    extraction_version character varying(128),
    resume_version integer,
    reference_date timestamp with time zone,
    stale boolean DEFAULT false NOT NULL,
    stale_reason character varying(255)
);


--
-- Name: applications; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.applications (
    id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    job_id uuid NOT NULL,
    status character varying(32) NOT NULL,
    human_review_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    resume_id uuid NOT NULL,
    shared_at timestamp with time zone DEFAULT now() NOT NULL,
    withdrawn_at timestamp with time zone
);


--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.audit_logs (
    id uuid NOT NULL,
    actor_user_id uuid,
    action character varying(128) NOT NULL,
    resource_type character varying(128) NOT NULL,
    resource_id uuid,
    details jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: candidate_profiles; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.candidate_profiles (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    display_name character varying(200),
    location character varying(200),
    review_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: email_auth_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.email_auth_tokens (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    purpose character varying(32) NOT NULL,
    token_hash character varying(64) NOT NULL,
    email_key_hash character varying(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: employer_profiles; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.employer_profiles (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    organization_name character varying(255) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: job_recommendations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.job_recommendations (
    id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    job_id uuid NOT NULL,
    model_version character varying(128) NOT NULL,
    output jsonb NOT NULL,
    review_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    resume_id uuid,
    run_id uuid,
    rank integer,
    resume_version integer,
    job_version integer,
    catalog_version character varying(128),
    stale boolean DEFAULT false NOT NULL,
    stale_reason character varying(255)
);


--
-- Name: job_skills; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.job_skills (
    id uuid NOT NULL,
    job_id uuid NOT NULL,
    skill_id uuid NOT NULL,
    requirement_type character varying(32) NOT NULL,
    verification_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: jobs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.jobs (
    id uuid NOT NULL,
    employer_id uuid NOT NULL,
    title character varying(255) NOT NULL,
    description text NOT NULL,
    status character varying(32) NOT NULL,
    extraction_data jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    location character varying(200),
    employment_type character varying(64),
    content_version integer DEFAULT 1 NOT NULL
);


--
-- Name: learning_roadmaps; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.learning_roadmaps (
    id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    skill_gap_result_id uuid,
    knowledge_graph_version character varying(128) NOT NULL,
    output jsonb NOT NULL,
    review_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    job_id uuid,
    resume_version integer,
    job_version integer,
    stale boolean DEFAULT false NOT NULL,
    stale_reason character varying(255)
);


--
-- Name: match_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.match_results (
    id uuid NOT NULL,
    application_id uuid,
    model_version character varying(128) NOT NULL,
    artifact_provenance jsonb NOT NULL,
    score double precision,
    output jsonb NOT NULL,
    human_review_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    resume_id uuid,
    job_id uuid,
    resume_version integer,
    job_version integer
);


--
-- Name: ranking_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ranking_results (
    id uuid NOT NULL,
    ranking_run_id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    rank integer NOT NULL,
    score double precision,
    output jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    application_id uuid,
    retrieval_rank integer
);


--
-- Name: ranking_runs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ranking_runs (
    id uuid NOT NULL,
    job_id uuid NOT NULL,
    model_version character varying(128) NOT NULL,
    artifact_provenance jsonb NOT NULL,
    status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    top_k integer DEFAULT 50 NOT NULL
);


--
-- Name: refresh_sessions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.refresh_sessions (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    token_hash character varying(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    revoked_at timestamp with time zone,
    replaced_by_id uuid,
    user_agent character varying(512),
    ip_address character varying(64),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: reports; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reports (
    id uuid NOT NULL,
    owner_user_id uuid NOT NULL,
    report_type character varying(64) NOT NULL,
    storage_uri character varying(1024),
    report_data jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    report_format character varying(16) DEFAULT 'json'::character varying NOT NULL,
    status character varying(32) DEFAULT 'completed'::character varying NOT NULL,
    source_ids json DEFAULT '{}'::json NOT NULL,
    authorization_scope json DEFAULT '{}'::json NOT NULL,
    source_versions json DEFAULT '{}'::json NOT NULL,
    content_sha256 character varying(64),
    file_size_bytes integer,
    content_type character varying(127),
    stale boolean DEFAULT false NOT NULL,
    stale_reason character varying(255)
);


--
-- Name: resume_extractions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.resume_extractions (
    id uuid NOT NULL,
    resume_id uuid NOT NULL,
    parser_version character varying(64) NOT NULL,
    extracted_data jsonb NOT NULL,
    review_required boolean NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    extracted_text text,
    model_provenance jsonb DEFAULT '{}'::jsonb NOT NULL,
    processing_seconds double precision
);


--
-- Name: resume_skills; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.resume_skills (
    id uuid NOT NULL,
    resume_id uuid NOT NULL,
    skill_id uuid NOT NULL,
    status character varying(32) NOT NULL,
    evidence jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: resumes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.resumes (
    id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    storage_uri character varying(1024) NOT NULL,
    original_filename character varying(255) NOT NULL,
    content_sha256 character varying(64) NOT NULL,
    mime_type character varying(127),
    extraction_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    file_size_bytes integer DEFAULT 0 NOT NULL,
    human_review_status character varying(32) DEFAULT 'pending'::character varying NOT NULL,
    processing_error text,
    content_version integer DEFAULT 1 NOT NULL
);


--
-- Name: skill_gap_confirmations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.skill_gap_confirmations (
    id uuid NOT NULL,
    skill_gap_result_id uuid NOT NULL,
    skill_key character varying(200) NOT NULL,
    canonical_name character varying(200),
    decision character varying(64) NOT NULL,
    note character varying(500),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: skill_gap_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.skill_gap_results (
    id uuid NOT NULL,
    candidate_id uuid NOT NULL,
    job_id uuid NOT NULL,
    model_version character varying(128) NOT NULL,
    output jsonb NOT NULL,
    verification_status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    resume_id uuid,
    resume_version integer,
    job_version integer,
    stale boolean DEFAULT false NOT NULL,
    stale_reason character varying(255)
);


--
-- Name: skills; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.skills (
    id uuid NOT NULL,
    canonical_name character varying(200) NOT NULL,
    skill_key character varying(200) NOT NULL,
    taxonomy_version character varying(64),
    metadata_json jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: supabase_identity_links; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.supabase_identity_links (
    id uuid NOT NULL,
    provider character varying(32) DEFAULT 'supabase'::character varying NOT NULL,
    provider_subject character varying(128) NOT NULL,
    application_user_id uuid NOT NULL,
    provider_email character varying(320),
    email_verified_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id uuid NOT NULL,
    email character varying(320) NOT NULL,
    password_hash character varying(255),
    role character varying(32) NOT NULL,
    status character varying(32) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: anomaly_results anomaly_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.anomaly_results
    ADD CONSTRAINT anomaly_results_pkey PRIMARY KEY (id);


--
-- Name: applications applications_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT applications_pkey PRIMARY KEY (id);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: candidate_profiles candidate_profiles_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.candidate_profiles
    ADD CONSTRAINT candidate_profiles_pkey PRIMARY KEY (id);


--
-- Name: candidate_profiles candidate_profiles_user_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.candidate_profiles
    ADD CONSTRAINT candidate_profiles_user_id_key UNIQUE (user_id);


--
-- Name: email_auth_tokens email_auth_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_auth_tokens
    ADD CONSTRAINT email_auth_tokens_pkey PRIMARY KEY (id);


--
-- Name: employer_profiles employer_profiles_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employer_profiles
    ADD CONSTRAINT employer_profiles_pkey PRIMARY KEY (id);


--
-- Name: employer_profiles employer_profiles_user_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employer_profiles
    ADD CONSTRAINT employer_profiles_user_id_key UNIQUE (user_id);


--
-- Name: job_recommendations job_recommendations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_recommendations
    ADD CONSTRAINT job_recommendations_pkey PRIMARY KEY (id);


--
-- Name: job_skills job_skills_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_skills
    ADD CONSTRAINT job_skills_pkey PRIMARY KEY (id);


--
-- Name: jobs jobs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.jobs
    ADD CONSTRAINT jobs_pkey PRIMARY KEY (id);


--
-- Name: learning_roadmaps learning_roadmaps_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_roadmaps
    ADD CONSTRAINT learning_roadmaps_pkey PRIMARY KEY (id);


--
-- Name: match_results match_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.match_results
    ADD CONSTRAINT match_results_pkey PRIMARY KEY (id);


--
-- Name: ranking_results ranking_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ranking_results
    ADD CONSTRAINT ranking_results_pkey PRIMARY KEY (id);


--
-- Name: ranking_runs ranking_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ranking_runs
    ADD CONSTRAINT ranking_runs_pkey PRIMARY KEY (id);


--
-- Name: refresh_sessions refresh_sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_sessions
    ADD CONSTRAINT refresh_sessions_pkey PRIMARY KEY (id);


--
-- Name: refresh_sessions refresh_sessions_token_hash_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_sessions
    ADD CONSTRAINT refresh_sessions_token_hash_key UNIQUE (token_hash);


--
-- Name: reports reports_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reports
    ADD CONSTRAINT reports_pkey PRIMARY KEY (id);


--
-- Name: resume_extractions resume_extractions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resume_extractions
    ADD CONSTRAINT resume_extractions_pkey PRIMARY KEY (id);


--
-- Name: resume_extractions resume_extractions_resume_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resume_extractions
    ADD CONSTRAINT resume_extractions_resume_id_key UNIQUE (resume_id);


--
-- Name: resume_skills resume_skills_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resume_skills
    ADD CONSTRAINT resume_skills_pkey PRIMARY KEY (id);


--
-- Name: resumes resumes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resumes
    ADD CONSTRAINT resumes_pkey PRIMARY KEY (id);


--
-- Name: skill_gap_confirmations skill_gap_confirmations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skill_gap_confirmations
    ADD CONSTRAINT skill_gap_confirmations_pkey PRIMARY KEY (id);


--
-- Name: skill_gap_results skill_gap_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skill_gap_results
    ADD CONSTRAINT skill_gap_results_pkey PRIMARY KEY (id);


--
-- Name: skills skills_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skills
    ADD CONSTRAINT skills_pkey PRIMARY KEY (id);


--
-- Name: supabase_identity_links supabase_identity_links_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supabase_identity_links
    ADD CONSTRAINT supabase_identity_links_pkey PRIMARY KEY (id);


--
-- Name: applications uq_application_candidate_job; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT uq_application_candidate_job UNIQUE (candidate_id, job_id);


--
-- Name: email_auth_tokens uq_email_auth_tokens_token_hash; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_auth_tokens
    ADD CONSTRAINT uq_email_auth_tokens_token_hash UNIQUE (token_hash);


--
-- Name: job_skills uq_job_skill; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_skills
    ADD CONSTRAINT uq_job_skill UNIQUE (job_id, skill_id);


--
-- Name: resume_skills uq_resume_skill; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resume_skills
    ADD CONSTRAINT uq_resume_skill UNIQUE (resume_id, skill_id);


--
-- Name: skill_gap_confirmations uq_skill_gap_confirmation_skill; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skill_gap_confirmations
    ADD CONSTRAINT uq_skill_gap_confirmation_skill UNIQUE (skill_gap_result_id, skill_key);


--
-- Name: supabase_identity_links uq_supabase_identity_application_user; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supabase_identity_links
    ADD CONSTRAINT uq_supabase_identity_application_user UNIQUE (provider, application_user_id);


--
-- Name: supabase_identity_links uq_supabase_identity_provider_subject; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supabase_identity_links
    ADD CONSTRAINT uq_supabase_identity_provider_subject UNIQUE (provider, provider_subject);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_anomaly_results_application_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_anomaly_results_application_id ON public.anomaly_results USING btree (application_id);


--
-- Name: ix_anomaly_results_resume_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_anomaly_results_resume_id ON public.anomaly_results USING btree (resume_id);


--
-- Name: ix_anomaly_results_stale; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_anomaly_results_stale ON public.anomaly_results USING btree (stale);


--
-- Name: ix_applications_candidate_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_candidate_id ON public.applications USING btree (candidate_id);


--
-- Name: ix_applications_job_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_job_id ON public.applications USING btree (job_id);


--
-- Name: ix_applications_resume_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_resume_id ON public.applications USING btree (resume_id);


--
-- Name: ix_applications_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_applications_status ON public.applications USING btree (status);


--
-- Name: ix_audit_logs_action; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_logs_action ON public.audit_logs USING btree (action);


--
-- Name: ix_audit_logs_actor_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_logs_actor_user_id ON public.audit_logs USING btree (actor_user_id);


--
-- Name: ix_audit_logs_resource; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_logs_resource ON public.audit_logs USING btree (resource_type, resource_id);


--
-- Name: ix_email_auth_tokens_email_key_hash; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_email_auth_tokens_email_key_hash ON public.email_auth_tokens USING btree (email_key_hash);


--
-- Name: ix_email_auth_tokens_email_purpose_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_email_auth_tokens_email_purpose_created ON public.email_auth_tokens USING btree (email_key_hash, purpose, created_at);


--
-- Name: ix_email_auth_tokens_expires_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_email_auth_tokens_expires_at ON public.email_auth_tokens USING btree (expires_at);


--
-- Name: ix_email_auth_tokens_token_hash; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_email_auth_tokens_token_hash ON public.email_auth_tokens USING btree (token_hash);


--
-- Name: ix_email_auth_tokens_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_email_auth_tokens_user_id ON public.email_auth_tokens USING btree (user_id);


--
-- Name: ix_job_recommendations_candidate_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_job_recommendations_candidate_id ON public.job_recommendations USING btree (candidate_id);


--
-- Name: ix_job_recommendations_job_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_job_recommendations_job_id ON public.job_recommendations USING btree (job_id);


--
-- Name: ix_job_recommendations_resume_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_job_recommendations_resume_id ON public.job_recommendations USING btree (resume_id);


--
-- Name: ix_job_recommendations_run_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_job_recommendations_run_id ON public.job_recommendations USING btree (run_id);


--
-- Name: ix_job_recommendations_stale; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_job_recommendations_stale ON public.job_recommendations USING btree (stale);


--
-- Name: ix_job_skills_job_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_job_skills_job_id ON public.job_skills USING btree (job_id);


--
-- Name: ix_job_skills_skill_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_job_skills_skill_id ON public.job_skills USING btree (skill_id);


--
-- Name: ix_jobs_employer_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_jobs_employer_id ON public.jobs USING btree (employer_id);


--
-- Name: ix_jobs_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_jobs_status ON public.jobs USING btree (status);


--
-- Name: ix_learning_roadmaps_candidate_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_learning_roadmaps_candidate_id ON public.learning_roadmaps USING btree (candidate_id);


--
-- Name: ix_learning_roadmaps_job_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_learning_roadmaps_job_id ON public.learning_roadmaps USING btree (job_id);


--
-- Name: ix_learning_roadmaps_stale; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_learning_roadmaps_stale ON public.learning_roadmaps USING btree (stale);


--
-- Name: ix_match_results_application_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_match_results_application_id ON public.match_results USING btree (application_id);


--
-- Name: ix_match_results_job_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_match_results_job_id ON public.match_results USING btree (job_id);


--
-- Name: ix_match_results_resume_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_match_results_resume_id ON public.match_results USING btree (resume_id);


--
-- Name: ix_ranking_results_application_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ranking_results_application_id ON public.ranking_results USING btree (application_id);


--
-- Name: ix_ranking_results_candidate_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ranking_results_candidate_id ON public.ranking_results USING btree (candidate_id);


--
-- Name: ix_ranking_results_ranking_run_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ranking_results_ranking_run_id ON public.ranking_results USING btree (ranking_run_id);


--
-- Name: ix_ranking_results_run_rank; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ranking_results_run_rank ON public.ranking_results USING btree (ranking_run_id, rank);


--
-- Name: ix_ranking_runs_job_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ranking_runs_job_id ON public.ranking_runs USING btree (job_id);


--
-- Name: ix_refresh_sessions_expires_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_refresh_sessions_expires_at ON public.refresh_sessions USING btree (expires_at);


--
-- Name: ix_refresh_sessions_token_hash; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_refresh_sessions_token_hash ON public.refresh_sessions USING btree (token_hash);


--
-- Name: ix_refresh_sessions_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_refresh_sessions_user_id ON public.refresh_sessions USING btree (user_id);


--
-- Name: ix_reports_owner_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_reports_owner_user_id ON public.reports USING btree (owner_user_id);


--
-- Name: ix_reports_stale; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_reports_stale ON public.reports USING btree (stale);


--
-- Name: ix_reports_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_reports_status ON public.reports USING btree (status);


--
-- Name: ix_resume_skills_resume_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_resume_skills_resume_id ON public.resume_skills USING btree (resume_id);


--
-- Name: ix_resume_skills_skill_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_resume_skills_skill_id ON public.resume_skills USING btree (skill_id);


--
-- Name: ix_resumes_candidate_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_resumes_candidate_id ON public.resumes USING btree (candidate_id);


--
-- Name: ix_resumes_content_sha256; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_resumes_content_sha256 ON public.resumes USING btree (content_sha256);


--
-- Name: ix_resumes_extraction_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_resumes_extraction_status ON public.resumes USING btree (extraction_status);


--
-- Name: ix_skill_gap_confirmations_result_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_skill_gap_confirmations_result_id ON public.skill_gap_confirmations USING btree (skill_gap_result_id);


--
-- Name: ix_skill_gap_results_candidate_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_skill_gap_results_candidate_id ON public.skill_gap_results USING btree (candidate_id);


--
-- Name: ix_skill_gap_results_job_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_skill_gap_results_job_id ON public.skill_gap_results USING btree (job_id);


--
-- Name: ix_skill_gap_results_resume_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_skill_gap_results_resume_id ON public.skill_gap_results USING btree (resume_id);


--
-- Name: ix_skill_gap_results_stale; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_skill_gap_results_stale ON public.skill_gap_results USING btree (stale);


--
-- Name: ix_skills_canonical_name; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_skills_canonical_name ON public.skills USING btree (canonical_name);


--
-- Name: ix_skills_skill_key; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_skills_skill_key ON public.skills USING btree (skill_key);


--
-- Name: ix_supabase_identity_links_application_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_supabase_identity_links_application_user_id ON public.supabase_identity_links USING btree (application_user_id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_users_role; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_users_role ON public.users USING btree (role);


--
-- Name: ix_users_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_users_status ON public.users USING btree (status);


--
-- Name: anomaly_results anomaly_results_resume_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.anomaly_results
    ADD CONSTRAINT anomaly_results_resume_id_fkey FOREIGN KEY (resume_id) REFERENCES public.resumes(id) ON DELETE CASCADE;


--
-- Name: applications applications_candidate_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT applications_candidate_id_fkey FOREIGN KEY (candidate_id) REFERENCES public.candidate_profiles(id) ON DELETE CASCADE;


--
-- Name: applications applications_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT applications_job_id_fkey FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE CASCADE;


--
-- Name: audit_logs audit_logs_actor_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_actor_user_id_fkey FOREIGN KEY (actor_user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: candidate_profiles candidate_profiles_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.candidate_profiles
    ADD CONSTRAINT candidate_profiles_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: email_auth_tokens email_auth_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_auth_tokens
    ADD CONSTRAINT email_auth_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: employer_profiles employer_profiles_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employer_profiles
    ADD CONSTRAINT employer_profiles_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: anomaly_results fk_anomaly_results_application_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.anomaly_results
    ADD CONSTRAINT fk_anomaly_results_application_id FOREIGN KEY (application_id) REFERENCES public.applications(id) ON DELETE SET NULL;


--
-- Name: applications fk_applications_resume_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.applications
    ADD CONSTRAINT fk_applications_resume_id FOREIGN KEY (resume_id) REFERENCES public.resumes(id) ON DELETE RESTRICT;


--
-- Name: job_recommendations fk_job_recommendations_resume_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_recommendations
    ADD CONSTRAINT fk_job_recommendations_resume_id FOREIGN KEY (resume_id) REFERENCES public.resumes(id) ON DELETE CASCADE;


--
-- Name: learning_roadmaps fk_learning_roadmaps_job_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_roadmaps
    ADD CONSTRAINT fk_learning_roadmaps_job_id FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE CASCADE;


--
-- Name: match_results fk_match_results_job_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.match_results
    ADD CONSTRAINT fk_match_results_job_id FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE CASCADE;


--
-- Name: match_results fk_match_results_resume_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.match_results
    ADD CONSTRAINT fk_match_results_resume_id FOREIGN KEY (resume_id) REFERENCES public.resumes(id) ON DELETE CASCADE;


--
-- Name: ranking_results fk_ranking_results_application_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ranking_results
    ADD CONSTRAINT fk_ranking_results_application_id FOREIGN KEY (application_id) REFERENCES public.applications(id) ON DELETE SET NULL;


--
-- Name: skill_gap_results fk_skill_gap_results_resume_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skill_gap_results
    ADD CONSTRAINT fk_skill_gap_results_resume_id FOREIGN KEY (resume_id) REFERENCES public.resumes(id) ON DELETE CASCADE;


--
-- Name: job_recommendations job_recommendations_candidate_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_recommendations
    ADD CONSTRAINT job_recommendations_candidate_id_fkey FOREIGN KEY (candidate_id) REFERENCES public.candidate_profiles(id) ON DELETE CASCADE;


--
-- Name: job_recommendations job_recommendations_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_recommendations
    ADD CONSTRAINT job_recommendations_job_id_fkey FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE CASCADE;


--
-- Name: job_skills job_skills_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_skills
    ADD CONSTRAINT job_skills_job_id_fkey FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE CASCADE;


--
-- Name: job_skills job_skills_skill_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_skills
    ADD CONSTRAINT job_skills_skill_id_fkey FOREIGN KEY (skill_id) REFERENCES public.skills(id) ON DELETE RESTRICT;


--
-- Name: jobs jobs_employer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.jobs
    ADD CONSTRAINT jobs_employer_id_fkey FOREIGN KEY (employer_id) REFERENCES public.employer_profiles(id) ON DELETE CASCADE;


--
-- Name: learning_roadmaps learning_roadmaps_candidate_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_roadmaps
    ADD CONSTRAINT learning_roadmaps_candidate_id_fkey FOREIGN KEY (candidate_id) REFERENCES public.candidate_profiles(id) ON DELETE CASCADE;


--
-- Name: learning_roadmaps learning_roadmaps_skill_gap_result_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_roadmaps
    ADD CONSTRAINT learning_roadmaps_skill_gap_result_id_fkey FOREIGN KEY (skill_gap_result_id) REFERENCES public.skill_gap_results(id) ON DELETE SET NULL;


--
-- Name: match_results match_results_application_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.match_results
    ADD CONSTRAINT match_results_application_id_fkey FOREIGN KEY (application_id) REFERENCES public.applications(id) ON DELETE CASCADE;


--
-- Name: ranking_results ranking_results_candidate_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ranking_results
    ADD CONSTRAINT ranking_results_candidate_id_fkey FOREIGN KEY (candidate_id) REFERENCES public.candidate_profiles(id) ON DELETE CASCADE;


--
-- Name: ranking_results ranking_results_ranking_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ranking_results
    ADD CONSTRAINT ranking_results_ranking_run_id_fkey FOREIGN KEY (ranking_run_id) REFERENCES public.ranking_runs(id) ON DELETE CASCADE;


--
-- Name: ranking_runs ranking_runs_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ranking_runs
    ADD CONSTRAINT ranking_runs_job_id_fkey FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE CASCADE;


--
-- Name: refresh_sessions refresh_sessions_replaced_by_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_sessions
    ADD CONSTRAINT refresh_sessions_replaced_by_id_fkey FOREIGN KEY (replaced_by_id) REFERENCES public.refresh_sessions(id) ON DELETE SET NULL;


--
-- Name: refresh_sessions refresh_sessions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_sessions
    ADD CONSTRAINT refresh_sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: reports reports_owner_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reports
    ADD CONSTRAINT reports_owner_user_id_fkey FOREIGN KEY (owner_user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: resume_extractions resume_extractions_resume_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resume_extractions
    ADD CONSTRAINT resume_extractions_resume_id_fkey FOREIGN KEY (resume_id) REFERENCES public.resumes(id) ON DELETE CASCADE;


--
-- Name: resume_skills resume_skills_resume_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resume_skills
    ADD CONSTRAINT resume_skills_resume_id_fkey FOREIGN KEY (resume_id) REFERENCES public.resumes(id) ON DELETE CASCADE;


--
-- Name: resume_skills resume_skills_skill_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resume_skills
    ADD CONSTRAINT resume_skills_skill_id_fkey FOREIGN KEY (skill_id) REFERENCES public.skills(id) ON DELETE RESTRICT;


--
-- Name: resumes resumes_candidate_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.resumes
    ADD CONSTRAINT resumes_candidate_id_fkey FOREIGN KEY (candidate_id) REFERENCES public.candidate_profiles(id) ON DELETE CASCADE;


--
-- Name: skill_gap_confirmations skill_gap_confirmations_skill_gap_result_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skill_gap_confirmations
    ADD CONSTRAINT skill_gap_confirmations_skill_gap_result_id_fkey FOREIGN KEY (skill_gap_result_id) REFERENCES public.skill_gap_results(id) ON DELETE CASCADE;


--
-- Name: skill_gap_results skill_gap_results_candidate_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skill_gap_results
    ADD CONSTRAINT skill_gap_results_candidate_id_fkey FOREIGN KEY (candidate_id) REFERENCES public.candidate_profiles(id) ON DELETE CASCADE;


--
-- Name: skill_gap_results skill_gap_results_job_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.skill_gap_results
    ADD CONSTRAINT skill_gap_results_job_id_fkey FOREIGN KEY (job_id) REFERENCES public.jobs(id) ON DELETE CASCADE;


--
-- Name: supabase_identity_links supabase_identity_links_application_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supabase_identity_links
    ADD CONSTRAINT supabase_identity_links_application_user_id_fkey FOREIGN KEY (application_user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: email_auth_tokens backend_only; Type: POLICY; Schema: public; Owner: -
--

CREATE POLICY backend_only ON public.email_auth_tokens TO cv_analyzer_app USING (true) WITH CHECK (true);


--
-- Name: supabase_identity_links backend_only; Type: POLICY; Schema: public; Owner: -
--

CREATE POLICY backend_only ON public.supabase_identity_links TO cv_analyzer_app USING (true) WITH CHECK (true);


--
-- Name: email_auth_tokens; Type: ROW SECURITY; Schema: public; Owner: -
--

ALTER TABLE public.email_auth_tokens ENABLE ROW LEVEL SECURITY;

--
-- Name: supabase_identity_links; Type: ROW SECURITY; Schema: public; Owner: -
--

ALTER TABLE public.supabase_identity_links ENABLE ROW LEVEL SECURITY;

--
-- PostgreSQL database dump complete
--

\unrestrict vlAmaxTiJrbWqap5ig8bXHrTDHNllfcEwOjhGRvpyA0O1NQqzcovMgdURZXt4ij

