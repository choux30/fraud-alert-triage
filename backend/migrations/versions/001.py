"""Synthetic ledger. Provision login credentials outside migrations."""

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
    DO $$ BEGIN
      IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='triage_api') THEN CREATE ROLE triage_api LOGIN; END IF;
      IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='triage_train') THEN CREATE ROLE triage_train NOLOGIN; END IF;
    END $$;
    CREATE TABLE accounts(id int primary key, opened int, owl boolean, variable boolean);
    CREATE TABLE transactions(id int primary key, account int references accounts, ts int, cents int check(cents>0), category int,channel int,device int,cell int);
    CREATE INDEX history ON transactions(account,ts,id);
    CREATE INDEX by_day ON transactions(ts);
    CREATE TABLE ground_truth(id int primary key references transactions, fraud boolean,pattern text,version int);
    REVOKE ALL ON ground_truth FROM PUBLIC,triage_train,triage_api;
    CREATE TABLE feature_snapshots(id int references transactions, schema_version text, features jsonb not null, computed_at timestamptz default now(), history_window text default 'past 90 days plus latest prior event',primary key(id,schema_version));
    CREATE TABLE model_versions(version text primary key,algorithm text,train_start int,train_end int,schema_version text,generator text,metrics jsonb,burden jsonb,post_shift jsonb,limits text,status text check (status in ('serving','shadow','candidate','retired')),promotion_ref bigint,rollback_ref bigint,
    check(status!='serving' OR (jsonb_array_length(coalesce(burden,'[]'))>0 AND coalesce((post_shift->>'start')::int,0)>=110 AND coalesce((post_shift->>'reviews')::int,0)>0)));
    CREATE UNIQUE INDEX one_active ON model_versions(status) WHERE status='serving';
    CREATE TABLE policy_versions(version int primary key, budget int not null check(budget between 1 and 500), exploration float not null check(exploration between 0 and 0.5), rules jsonb, templates text, effective int unique not null, reason text not null check(length(trim(reason))>0));
    CREATE VIEW policy_ranges AS SELECT *,lead(effective) over(order by effective)-1 AS through_day FROM policy_versions;
    CREATE TABLE cases(id text primary key,account int references accounts,day int,expected float, outcome text, provenance text,override text,unique(account,day));
    CREATE TABLE alerts(id int references transactions,account int references accounts,case_id text not null references cases,model text references model_versions,policy int references policy_versions,score float,rank int,source text check(source in ('model','rule','both','exploration')),reasons jsonb not null check(jsonb_typeof(reasons)='array' AND jsonb_array_length(reasons)>0 AND coalesce(length(trim(reasons->0->>'text')),0)>0),status text default 'queued', primary key(id,policy));
    CREATE INDEX case_alerts ON alerts(case_id);
    CREATE TABLE dispositions(case_id text primary key references cases, outcome text not null check(outcome in ('confirmed','legitimate','inconclusive')),decided_at timestamptz default now(), provenance text not null check(provenance in ('alert','exploration','dispute')),override text,check(outcome='confirmed' OR coalesce(length(trim(override)),0)>0));
    CREATE FUNCTION check_case() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
      IF NOT EXISTS(SELECT FROM alerts WHERE case_id=NEW.case_id) THEN RAISE EXCEPTION 'case never queued'; END IF;
      RETURN NEW; END $$;
    CREATE TRIGGER require_alert BEFORE INSERT ON dispositions FOR EACH ROW EXECUTE FUNCTION check_case();
    CREATE TABLE audit_log(seq bigserial primary key, event jsonb not null, prev text not null,digest text not null unique);
    ALTER TABLE model_versions ADD FOREIGN KEY(promotion_ref) REFERENCES audit_log, ADD FOREIGN KEY(rollback_ref) REFERENCES audit_log;
    CREATE FUNCTION immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'append only'; END $$;
    DO $$ DECLARE tab text; BEGIN
       FOREACH tab IN ARRAY ARRAY['audit_log','policy_versions','dispositions','alerts','feature_snapshots'] LOOP
       EXECUTE format('CREATE TRIGGER locked BEFORE UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION immutable()',tab);
       END LOOP; END $$;
    CREATE VIEW training_rows AS SELECT a.id,d.outcome,d.provenance,a.source,f.features,d.decided_at FROM dispositions d JOIN alerts a USING(case_id) JOIN feature_snapshots f ON f.id=a.id AND f.schema_version=a.model WHERE d.outcome!='inconclusive';
    GRANT SELECT ON training_rows TO triage_train;
    GRANT SELECT ON transactions,feature_snapshots,alerts,cases,model_versions,policy_versions,policy_ranges,audit_log,dispositions TO triage_api;
    GRANT INSERT ON cases,alerts,dispositions,audit_log,policy_versions TO triage_api;
    GRANT UPDATE(outcome,provenance,override) ON cases TO triage_api;
    GRANT UPDATE(status,promotion_ref,rollback_ref) ON model_versions TO triage_api;
    GRANT USAGE ON SEQUENCE audit_log_seq_seq TO triage_api;
    """)


def downgrade():
    raise RuntimeError("Use a fresh development database to preserve the audit trail.")
