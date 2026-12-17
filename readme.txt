Mast, mag aapan Phase 1 pasun suru karu: ek chota working version (Data generate → Postgres madhe load → SQL transformation). Pudhche tools (Spark, Airflow) tyavar nantar add karu.

Adhi data generator script banavto ani test pan karto.

Data generator script tayar ahe (generate_data.py), ani mi test pan kelay. Tyane 5,000 transactions banavtat, tyat jaanbujun bad data ahe: negative amounts, invalid accounts, null amounts, duplicates, case mismatch, ani ek suspicious account (12 mothe debits 12 minutes madhe).

Phase 1: Setup (Day 1-2)

1. Tools install kar

Python 3.10+ (python --version check kar)
Git ani GitHub account
Docker Desktop
VS Code

2. Project folder ani repo banav

bash
mkdir banking-data-pipeline && cd banking-data-pipeline
git init
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
mkdir -p scripts data/raw sql dags tests docs
pip install faker pandas
pip freeze > requirements.txt

Final structure asa disel:

banking-data-pipeline/
├── scripts/      # python scripts (generate, ingest)
├── sql/          # DDL + transformation queries
├── dags/         # Airflow DAGs (nantar)
├── data/raw/     # generated CSVs (gitignore madhe tak)
├── tests/        # data quality tests
├── docs/         # architecture diagram
├── requirements.txt
└── README.md

.gitignore madhe venv/ ani data/ add kar.

3. Data generate kar
generate_data.py scripts/ madhe thev ani run kar:

bash
python scripts/generate_data.py --date 2026-11-30 --txns 5000

data/raw/2026-11-30/ madhe 4 CSV files disatil. Tya Excel/VS Code madhe ughadun bad data swatah bagh. Tuza support experience ithe kaam yeil: "he records production madhe kasa fail zale asate?" ase vichar kar.

Phase 2: Postgres + Bronze layer (Day 3-5)

1. Postgres Docker madhe chalav (docker-compose.yml):

yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: de_user
      POSTGRES_PASSWORD: de_pass
      POSTGRES_DB: bank_dw
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
volumes:
  pgdata:

docker compose up -d run kar. DBeaver kimva pgAdmin ne connect kar.

2. Schemas banav (sql/01_schemas.sql): bronze, silver, gold, ani audit.

3. Ingestion script lihi (scripts/ingest_bronze.py):

CSV vach (pandas) → bronze.transactions madhe as-is load kar (kahi clean karu nakos)
Extra columns add kar: load_date, source_file
audit.load_log table madhe entry tak: file name, rows read, rows loaded, status, time

Hi script mi tula next message madhe lihun deto, jar tula pahije.

Phase 3: Silver layer, SQL madhe (Week 2)

sql/ madhe queries lihi jyat:

Duplicates kadhne (ROW_NUMBER() OVER (PARTITION BY txn_id ...))
Negative/null amount silver.rejected_records madhe taka (reason sobat)
Invalid account (accounts table sobat join karun orphan shodh)
txn_type upper-case kar

Mag reconciliation query: bronze count = silver count + rejected count + duplicates. He zala ki tuza project already production-grade vatel.

Phase 4: Gold layer (Week 2-3)
gold.daily_account_summary
gold.branch_daily_volume
gold.suspicious_transactions: 1 tasat 10+ transactions kimva mothi amount (window functions vapar)

Hya navtar tu PySpark, Airflow, dbt, cloud add karshil, jaa mi pahile sangitla hota.

Aaj karaycha homework
Setup kar ani generator run kar
CSV files bagh, kitine bad rows ahet te manually count kar
GitHub var pahila commit push kar

Hyatla kuthe adakle (install, Docker, errors) tar mala error message paste kar. Setup zala ki mi tula ingest_bronze.py ani Silver layer che SQL lihun deto.


Step 1: Database banav
Left panel madhe postgres connection var right-click → SQL Editor → New SQL script.
Ha command lihi ani Ctrl + Enter daba:
sql
CREATE DATABASE bank_dw;
Left panel madhe Databases var right-click → Refresh (kimva F5). bank_dw disla pahije.
Step 2: bank_dw madhe schemas banav

bank_dw var jaun SQL script ughadnyacha sopa maarg:

Left panel madhe bank_dw select kar.
Top toolbar madhe SQL button (kimva Ctrl + ]) daba. Navin script bank_dw var ughadel.

Mag he run kar. Sagle ekdam run karayla Alt + X (Execute Script) vapar:

sql
CREATE SCHEMA bronze;
CREATE SCHEMA silver;
CREATE SCHEMA gold;
CREATE SCHEMA audit;

bank_dw → Schemas var right-click → Refresh kar. 4 schemas disle pahijet.

Step 3: Project folder ani data generate

Command Prompt kimva VS Code terminal madhe:

bash
mkdir banking-data-pipeline
cd banking-data-pipeline
python -m venv venv
venv\Scripts\activate
mkdir scripts data sql
pip install faker pandas sqlalchemy psycopg2-binary

Maghchya message madhe dilela generate_data.py scripts folder madhe thev, mag run kar:

bash
python scripts\generate_data.py --date 2026-12-03 --txns 5000

data\raw\2026-12-03\ madhe 4 CSV files disle pahijet.

Step 4: Connection test (Python)

test_conn.py file bana:

python
from sqlalchemy import create_engine, text

engine = create_engine("postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/bank_dw")
with engine.connect() as conn:
    print(conn.execute(text("SELECT current_database()")).scalar())

YOUR_PASSWORD badla ani python test_conn.py run kar. bank_dw print zala tar setup ready.

Checklist
[ ] bank_dw database banla
[ ] 4 schemas banle
[ ] CSV files generate zalya
[ ] test_conn.py ne bank_dw print kela

He sagla zala ki "done" sang. Mag mi ingest_bronze.py lihito (CSV te Postgres bronze tables, audit log sobat). Kuthe adakle tar error message kimva screenshot pathav.


mi donhi file scripts ya folder madhe save kele ahet

Mast, mhanje .py files tharavlya jagi ahet. Ata CSV files generate karaychya ahet, karan ingest_bronze.py tyach files vachto.

Step 1: CSV generate kar

PowerShell madhe (project folder, (venv) active):

powershell
cd E:\Projects\banking-data-pipeline
venv\Scripts\activate
pip install faker pandas sqlalchemy psycopg2-binary
python scripts\generate_data.py --date 2026-12-03 --txns 5000

Asa output disla pahije:

Generated files in data\raw\2026-12-03
  branches=20 customers=1000 accounts=1000 transactions=5262

Check kar:

powershell
dir data\raw\2026-12-03

4 files disle pahijet: branches.csv, customers.csv, accounts.csv, transactions.csv.

Step 2: DB password set kar

(YOUR_PASSWORD badla)

powershell
$env:DB_URL = "postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/bank_dw"
Step 3: Bronze load run kar
powershell
python scripts\ingest_bronze.py --date 2026-12-03

Yashasvi output:

... | INFO | branches: read=20 loaded=20 (0.05s)
... | INFO | customers: read=1000 loaded=1000 (0.20s)
... | INFO | accounts: read=1000 loaded=1000 (0.18s)
... | INFO | transactions: read=5262 loaded=5262 (1.10s)
... | INFO | Bronze load completed successfully for all tables.
Step 4: DBeaver madhe verify kar

bank_dw var SQL script ughad (Ctrl + ]) ani run kar (Ctrl + Enter):

sql
SELECT COUNT(*) FROM bronze.transactions;

SELECT table_name, rows_read, rows_loaded, status
FROM audit.load_log
ORDER BY log_id DESC;

bronze → Tables disat nasel tar F5 daba.

------------------------------------------------------
Mast! Ata Silver layer banavuya: Bronze madhla raw data clean karaycha, bad records rejected_records madhe taakaycha, ani reconciliation (count match) karaycha. Adhi SQL ani runner script banavto ani test karto.

Bronze zala, ata Silver layer cha step. Mi he test pan kelay (Postgres var full pipeline chalavun), ani result asa aala:

bronze=5262  silver=4262  rejected=1000  -> MATCH
  DUPLICATE_TXN_ID 250 | INVALID_ACCOUNT 250 | NEGATIVE_OR_ZERO_AMOUNT 250 | NULL_AMOUNT 250
Ya step madhe kay hote
Silver tables: silver.branches, customers, accounts, transactions (proper data types: date, numeric, timestamp).
Cleaning: duplicates kadhtat, txn_type upper-case hote (lowercase 250 rows fix hotat), trim hote.
silver.rejected_records: bad rows reason sobat jatat (duplicate, null amount, negative amount, invalid account). Row cha original data JSON madhe jatoy.
Reconciliation: audit.reconciliation_log madhe bronze = silver + rejected check hoto (MATCH / MISMATCH). Ha tuza production support cha USP ahe.
Script parat chalavli tari duplicates hot nahit.
Step 1: Files thev

Download kar ani ya jagi thev:

banking-data-pipeline\
├── scripts\run_silver.py
└── sql\
    ├── 02_silver_ddl.sql
    ├── 03_silver_transform.sql
    └── 04_reconciliation.sql

sql folder aadhich banvla asel (mkdir sql). Nasel tar bana. SQL files cha naav tasach thev, karan script te naav vaprun shodhto.

Step 2: Run kar

PowerShell madhe (project folder, (venv) active, password set kelela asava):

powershell
cd E:\Projects\banking-data-pipeline
venv\Scripts\activate
$env:DB_URL = "postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/bank_dw"
python scripts\run_silver.py --date 2026-12-03

Terminal restart kela asel tar $env:DB_URL parat set karava lagto. Output madhe -> MATCH disla pahije.

Step 3: DBeaver madhe tapas

bank_dw var SQL script ughad. Schemas F5 kar, mag run kar:

sql
-- 1. Reconciliation result
SELECT * FROM audit.reconciliation_log ORDER BY recon_id DESC;

-- 2. Rejection reasons
SELECT reject_reason, COUNT(*) AS cnt
FROM silver.rejected_records
GROUP BY reject_reason ORDER BY cnt DESC;

-- 3. Rejected rows pahun ghe
SELECT record_key, reject_reason, raw_record
FROM silver.rejected_records LIMIT 10;

-- 4. Silver madhe sagla clean ahe ka
SELECT txn_type, COUNT(*) FROM silver.transactions GROUP BY txn_type;
SELECT COUNT(*) FROM silver.transactions WHERE amount <= 0 OR amount IS NULL;  -- 0 pahije

Tuza count thoda veglaa asu shakto (random data), pan MATCH pahije. Script parat run karun tapas, count tasach rahila pahije (idempotent).

Samajun ghe (interview sathi)
Pratyek row exactly ekda classify hote: silver kimva rejected, mhanun reconciliation match hote.
Priority order: duplicate → null amount → invalid format → negative → invalid account. Ek row madhe don problems astil tar pahila reason lagto.
Pratyek SQL file ek transaction madhe chalte. Madhe fail zala tar sagla rollback hoto, adhurya state madhe data rahat nahi.
Pudhe: Gold layer

Pudhcha step: gold.daily_account_summary, gold.branch_daily_volume, ani gold.suspicious_transactions (window functions: 1 tasat 10+ transactions, mothi amount). Aapan ti SQL lihu.

Run kelyavar output (ki error) paste kar. MATCH aala tar "done" sang, mag Gold layer deto.

Run silver
Code
·PY
02 silver ddl
Code
·SQL
03 silver transform
Code
·SQL
04 reconciliation
Code
·SQL
------------------------------------

Mast! Ata Gold layer banavto ani Postgres var test karto.

Velocity rule madhe ek limitation disli: fakt 10 vya transaction pasun pudhchya (3 rows) flag zalya, pan burst madhil sarvach 12 flag vhayla pahije. Te fix karto.

Ata Gold layer tayar ahe. Mi Postgres var test pan kelay. Result asa aala:

gold.daily_account_summary: 992 rows
gold.branch_daily_volume: 20 rows
gold.suspicious_transactions: 22 rows  (VELOCITY 12 + HIGH_VALUE 10)
RECON silver vs gold -> MATCH

Generator ne jaanbujun ghalleli suspicious account (12 transactions 12 minutes madhe) barobar pakadli gelit.

Gold madhe kay ahe
Table	Arth
gold.daily_account_summary	Pratyek account cha daily debit/credit total, net amount, failed count
gold.branch_daily_volume	Branch-wise daily txn count, total/avg amount, unique accounts
gold.suspicious_transactions	Fraud rules: VELOCITY (1 tasat 10+ txns, burst madhil sagle flag hotat) ani HIGH_VALUE (50,000+)

Reconciliation pan ahe: silver madhle count ani amount gold shi match hotat ka te check hote.

Step 1: Files thev
banking-data-pipeline\
├── scripts\run_gold.py
└── sql\
    ├── 05_gold_ddl.sql
    ├── 06_gold_transform.sql
    └── 07_gold_reconciliation.sql
Step 2: Run kar

PowerShell madhe (project folder, (venv) active):

powershell
$env:DB_URL = "postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/bank_dw"
python scripts\run_gold.py --date 2026-12-03

Output madhe shevti RECON silver vs gold -> MATCH disla pahije.

Step 3: DBeaver madhe tapas

bank_dw var SQL script ughad. Schemas F5 kar:

sql
-- 1. Suspicious accounts
SELECT account_id, rule_name, COUNT(*) AS flagged_txns,
       MIN(txn_timestamp) AS first_txn, MAX(txn_timestamp) AS last_txn
FROM gold.suspicious_transactions
GROUP BY account_id, rule_name
ORDER BY flagged_txns DESC;

-- 2. Top 5 branches by volume
SELECT branch_name, city, txn_count, total_amount
FROM gold.branch_daily_volume
ORDER BY total_amount DESC LIMIT 5;

-- 3. Sarvat jast debit karnare accounts
SELECT account_id, total_debit, txn_count
FROM gold.daily_account_summary
ORDER BY total_debit DESC LIMIT 10;

-- 4. Sagle reconciliation results ek jagi
SELECT table_name, load_date, bronze_count, silver_count, rejected_count, status
FROM audit.reconciliation_log ORDER BY recon_id;
Samajun ghe
Window function: COUNT(*) OVER (PARTITION BY account_id ORDER BY txn_timestamp RANGE BETWEEN INTERVAL '1 hour' PRECEDING AND CURRENT ROW) he rolling 1-hour count ahe. Interview madhe vicharla jato.
FILTER (WHERE ...): ek query madhe debit ani credit vegle sum karnyacha Postgres cha sopa maarg.
Fraud rules fakt sample ahet (thresholds, jaste 50,000, tu badlu shakshil). Real bank madhe rules compliance team tharavte.
Pudhe kay

Tuzya kade ata Bronze → Silver → Gold, audit, ani reconciliation ahe. Pudhche steps:

Git commit + README (ata kar, he lagech karaycha): project GitHub var jail.
Tuzya pipeline cha ek run-all script (ingest → silver → gold ek command madhe) ani dusrya divsacha data (--date 2026-12-04) load karun multi-day pipeline test kar.
Airflow: ya sarva steps cha daily DAG (retry, failure alert). 8 GB RAM madhe WSL2 kimva Codespaces vaprun karu.
Dashboard: Metabase kimva Power BI gold tables var.
PySpark version of silver transformation.

Mazi suggestion: adhi 2 kar, mhanje pipeline real daily run sarkha vagel. Mag git/README, mag Airflow.

Gold run zala ki output paste kar kimva "done" sang. Mag mi run-all script ani multi-day test cha plan deto.

Run gold
Code
·PY
05 gold ddl
Code
·SQL
06 gold transform
Code
·SQL
07 gold reconciliation
Code
·SQL

-- 1. Suspicious accounts
SELECT account_id, rule_name, COUNT(*) AS flagged_txns,
       MIN(txn_timestamp) AS first_txn, MAX(txn_timestamp) AS last_txn
FROM gold.suspicious_transactions
GROUP BY account_id, rule_name
ORDER BY flagged_txns DESC;

-- 2. Top 5 branches by volume
SELECT branch_name, city, txn_count, total_amount
FROM gold.branch_daily_volume
ORDER BY total_amount DESC LIMIT 5;

-- 3. Sarvat jast debit karnare accounts
SELECT account_id, total_debit, txn_count
FROM gold.daily_account_summary
ORDER BY total_debit DESC LIMIT 10;

-- 4. Sagle reconciliation results ek jagi
SELECT table_name, load_date, bronze_count, silver_count, rejected_count, status
FROM audit.reconciliation_log ORDER BY recon_id;


--------------------------------------------------------