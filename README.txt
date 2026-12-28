# CyberEmpath
### Understanding the Human Side of Cybercrime

**CyberEmpath** is an academic research and analytical platform designed to explore how individuals perceive cybercrime victims, evaluate online offences, understand victim suffering, and recommend investigative responses.

The project focuses on the relationship between cultural orientation, empathy, victim perception, and social judgement in hypothetical cybercrime situations.

**Research Title:**

*Cultural Orientation, Empathy, and Cybercrime Victim Perception: A Cross-Cultural Study of Social Judgement and Investigative Response.*

---

## Project Overview

Cybercrime is not only a technological problem. It also involves human emotions, social judgement, victim credibility, and perceptions of responsibility.

CyberEmpath provides a structured research environment for studying these dimensions through six hypothetical cybercrime scenarios and a 42-item questionnaire.

The application transforms questionnaire responses into descriptive statistics, exploratory machine-learning outputs, statistical analyses, and downloadable research reports.

The project has evolved through eight numbered development versions, followed by a separate Cloud Edition.

## Research Framework

### 1. Cybercrime Scenarios

The questionnaire covers six scenarios:

1. Cyberstalking
2. Online Harassment
3. Cyberbullying
4. Online Financial Fraud
5. Identity Theft
6. Non-Consensual Sharing of Private Information

Each scenario contains seven assessment statements.

### 2. Research Domains

The 42 questionnaire items are organized into six research domains.

| Abbreviation | Research Domain |
|---|---|
| PVS | Perceived Victim Suffering |
| VC | Victim Credibility |
| PS | Perceived Seriousness |
| OR | Offender Responsibility |
| IR | Recommended Investigative Response |
| EC | Empathic Concern |

Responses use a seven-point Likert scale ranging from Strongly Disagree (1) to Strongly Agree (7).

---

## Major Features

### 1. Questionnaire Data Processing

- Import structured CSV datasets.
- Support for the Q01–Q42 questionnaire template.
- Support for the expected Google Forms CSV export.
- Automatic validation of questionnaire responses.
- Detection of incomplete and invalid responses.
- Dataset classification as Synthetic Demo, Pilot, or Main Study.
- SHA-256 fingerprint generation for dataset integrity.

### 2. Research Dashboard

The dashboard provides an overview of the active research dataset.

Features include:

- Total response count.
- Domain-wise score analysis.
- Scenario-wise comparisons.
- Demographic analysis.
- Interactive visualizations.
- Dataset history.
- Dataset selection and deletion.

### 3. Statistical Analysis

The statistical engine provides:

- Mean and median calculations.
- Standard deviation.
- Cronbach's alpha reliability estimates.
- Pearson correlation analysis.
- Correlation matrices and heatmaps.
- Response distribution analysis.
- Statistical CSV exports.

### 4. Machine Learning

CyberEmpath includes an exploratory unsupervised machine-learning module.

**K-Means Clustering**
- Groups similar response profiles.
- Evaluates candidate cluster counts.
- Uses standardized domain scores.

**Elbow Method**
- Displays within-cluster inertia.
- Helps examine candidate cluster counts.

**Silhouette Analysis**
- Evaluates the separation of eligible clusters.
- Supports exploratory model selection.

**Principal Component Analysis (PCA)**
- Reduces the six-dimensional domain-score representation.
- Displays explained variance.
- Supports visualization of synthetic response profiles.

**Isolation Forest**
- Identifies statistically unusual response profiles.
- Provides an exploratory anomaly summary.

These algorithms are exploratory research tools, not validated personality classifications or fraud-detection systems.

### 5. Inferential Statistics and Hypothesis Testing – V8

The eighth version introduces an inferential statistics module.

Supported methods include:

- Pearson Correlation
- Spearman Correlation
- Welch Independent-Samples t-Test
- Student Independent-Samples t-Test
- Mann–Whitney U Test
- One-Way ANOVA
- Kruskal–Wallis Test

Additional functionality:

- Null hypothesis specification.
- Test statistics and p-values.
- Holm multiple-comparison adjustment.
- Group descriptive statistics.
- Normality and variance diagnostics.
- Confidence intervals where supported.
- Pairwise post-hoc comparisons.
- Statistical result CSV exports.

All inferential outputs are exploratory. The software does not automatically validate research hypotheses or establish causality.

### 6. Automated Research Reports – V7 and V8

Generate professional research reports in:

- PDF format.
- Editable Microsoft Word (DOCX) format.

Reports can include:

- Executive summary.
- Dataset information.
- Demographic analysis.
- Descriptive statistics.
- Reliability analysis.
- Correlation analysis.
- Machine-learning results.
- Cluster profiles.
- Dataset integrity information.
- Inferential statistics and hypothesis-testing results when available.
- Research limitations and conclusions.

### 7. Dataset Integrity

CyberEmpath uses SHA-256 hashing to generate a fingerprint of the original uploaded CSV.

Researchers can compare the original file against its stored fingerprint to identify changes in the file.

This is an integrity check, not proof of data authenticity.

### 8. Authentication and Data Management

- Researcher authentication.
- Local SQLite persistence.
- PostgreSQL support in Cloud Edition.
- Dataset history management.
- Session management.
- Protected research workspace.

---

## Development Journey: V1–V8 and Cloud Edition

CyberEmpath was developed incrementally, with every version introducing additional research and technical capabilities.

| Version | Major Development |
|---|---|
| V1 | Initial questionnaire processing and scoring foundation |
| V2 | Demographic information and analysis |
| V3 | Public-facing website and participant entry portal |
| V4 | Researcher authentication, database storage and history |
| V5 | Descriptive statistics, reliability and correlation analysis |
| V6 | Machine learning, K-Means, PCA and Isolation Forest |
| V7 | Automated PDF and Word research report generation |
| V8 | Inferential statistics and hypothesis testing |
| Cloud Edition | Hosted application architecture, PostgreSQL integration and cloud privacy controls |

All eight numbered historical versions are preserved in the `versions/` directory.

The Cloud Edition is maintained separately at the repository root.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Frontend | HTML5, CSS3, JavaScript |
| Data Processing | NumPy |
| Machine Learning | Scikit-learn |
| Statistical Analysis | SciPy |
| Data Visualization | Matplotlib |
| PDF Generation | ReportLab |
| Word Reports | python-docx |
| Local Database | SQLite |
| Cloud Database | PostgreSQL |
| Application Server | Gunicorn |
| Cloud Configuration | Render |
| Database Hosting | Neon PostgreSQL |

The machine-learning and statistical calculations use local Python libraries. The application does not require an external AI API.

---

## Repository Structure

```text
CyberEmpath/
│
├── app.py
├── scoring.py
├── statistics_engine.py
├── ml_engine.py
├── inference_engine.py
├── report_engine.py
├── storage.py
│
├── cloud_config.py
├── cloud_privacy.py
├── provenance.py
│
├── static/
├── templates/
│
├── versions/
│   ├── CyberEmpath_1/
│   ├── CyberEmpath_2/
│   ├── CyberEmpath_3/
│   ├── CyberEmpath_4/
│   ├── CyberEmpath_5/
│   ├── CyberEmpath_6/
│   ├── CyberEmpath_7/
│   ├── CyberEmpath_8/
│   └── README.md
│
├── CyberEmpath_SYNTHETIC_140.csv
├── requirements.txt
├── requirements-cloud.txt
├── render.yaml
├── gunicorn.conf.py
├── run-windows.cmd
│
├── test_v7.py
├── test_v8.py
├── test_cloud.py
├── test_neon.py
│
├── TEST_RESULTS.txt
├── TEST_RESULTS_V8.txt
├── TEST_RESULTS_CLOUD.txt
├── DEPLOY_RENDER.txt
│
└── README.md
```

---

## Installation and Local Execution

### Prerequisites

- Windows, Linux or macOS.
- Python 3.12 or compatible supported version.
- Internet connection for initial dependency installation.

### Step 1: Clone the Repository

```bash
git clone https://github.com/ABHAS-RGB/CyberEmpath.git
cd CyberEmpath
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
python app.py
```

Alternatively, Windows users can execute:

```text
run-windows.cmd
```

### Step 5: Open the Application

Visit:

http://127.0.0.1:8501

On the first local launch, create a researcher password when prompted.

---

## Cloud Edition

The repository also contains a cloud-ready Flask application configuration.

Cloud components include:

- Flask application.
- Gunicorn application server.
- PostgreSQL database connectivity.
- Render deployment configuration.
- Environment-based secret management.
- Cloud privacy filtering.
- Researcher authentication.
- HTTPS-aware session configuration.

Cloud installation uses:

```bash
pip install -r requirements-cloud.txt
```

Start command:

```bash
gunicorn -c gunicorn.conf.py app:app
```

Required environment variables:

```text
CYBEREMPATH_CLOUD=1
ALLOW_RESEARCH_DATA=0
DATABASE_URL
SECRET_KEY
RESEARCHER_PASSWORD
```

The default cloud configuration restricts uploads to synthetic testing data. Real research data should not be enabled without appropriate institutional approval and privacy safeguards.

**Deployment note:** The existing Render deployment is maintained through a separate deployment repository. Uploading changes to this archival repository does not automatically change the live deployment.

---

## Testing and Quality Assurance

The project includes automated tests for:

- Data validation.
- Questionnaire scoring.
- Statistical calculations.
- Machine-learning functionality.
- Dataset storage.
- PDF and Word report generation.
- Cloud configuration.
- Privacy transformations.
- Login throttling.

The committed Cloud QA record reports:

- 17 total tests.
- 15 passed.
- 2 skipped.
- 0 failures.

Important limitation: these are offline test results. Live PostgreSQL, Render deployment and browser acceptance testing were not validated by that test run.

---

## Research Limitations and Responsible Use

CyberEmpath is an academic research prototype.

- Synthetic datasets are intended for software testing, not empirical conclusions.
- The questionnaire's validity and measurement invariance have not been established by the application.
- Nationality should not be treated as a direct measure of cultural orientation.
- Machine-learning clusters and anomaly flags are exploratory.
- Statistical significance does not establish causation.
- The application is not a clinical diagnostic, offender-profiling or automated law-enforcement decision system.

Actual participant data must be handled according to institutional ethics approval, informed consent, privacy requirements and approved retention procedures.

Do not upload private databases, credentials, real participant CSV files or sensitive research exports to this public repository.

---

## Academic Context

Developed as an academic project at **K.R. Mangalam University**.

The project demonstrates the application of software development, data analytics, machine learning, statistical methods and research-report automation to a cybercrime-related behavioural research problem.

---

## Repository

**GitHub:**  
https://github.com/ABHAS-RGB/CyberEmpath

The repository preserves the historical development of CyberEmpath and its separate Cloud Edition for future reference and continued development.

---

*CyberEmpath — Exploring the human side of cybercrime.*
