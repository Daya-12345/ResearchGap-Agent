# ResearchGap Agent

### An Evidence-Grounded AI System for Literature Synthesis and Research Gap Identification

![Python](https://img.shields.io/badge/Python-3.11-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688) ![React](https://img.shields.io/badge/React-TypeScript-61DAFB) ![RAG](https://img.shields.io/badge/AI-RAG-7357B5) ![Ollama](https://img.shields.io/badge/LLM-Qwen2.5%207B-333333) ![FAISS](https://img.shields.io/badge/Vector_Search-FAISS-blue)

ResearchGap Agent is a local-first, full-stack AI research assistant that transforms a collection of scientific PDFs into structured paper analyses, searchable evidence, cross-paper research insights, and potential research gaps. It combines Retrieval-Augmented Generation (RAG), semantic embeddings, FAISS vector retrieval, and a locally hosted language model with programmatic evidence validation and transparent grounding metrics.

> **Research assistance, not automatic novelty verification:** Identified gaps are hypotheses grounded in the uploaded collection. Researchers must independently verify scientific validity and novelty against broader literature.

## Table of Contents

- [Problem and objectives](#problem-and-objectives)
- [Key features](#key-features)
- [Architecture](#architecture)
- [AI pipeline](#ai-pipeline)
- [Evidence grounding](#evidence-grounding)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Installation and setup](#installation-and-setup)
- [Usage](#usage)
- [REST API](#rest-api)
- [Screenshots](#screenshots)
- [Limitations and future work](#limitations-and-future-work)
- [Author and acknowledgements](#author-and-acknowledgements)

## Problem and objectives

Manual literature reviews require researchers to read numerous publications, compare methods and datasets, identify recurring limitations, and trace conclusions back to original sources. Conventional summarization alone cannot establish whether a suggested research gap is supported by the literature. Unconstrained LLM generation can also produce unsupported interpretations.

ResearchGap Agent addresses this by integrating document ingestion, structured information extraction, semantic retrieval, multi-paper synthesis, evidence validation, and report generation within a single research workspace. Its objectives are to reduce preliminary review effort, improve organization, and make generated research insights inspectable.

## Key features

| Feature                               | Description                                                                                                   |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Authentication and project management | Account creation, login, password changes and project-specific workspaces.                                    |
| PDF ingestion                         | Upload and manage multiple research papers; extract and preprocess textual content.                           |
| Structured paper analysis             | Extract objectives, problems, methods, datasets, algorithms, findings, limitations and future work.           |
| Domain-aware understanding            | Identify domain, subdomain, task, application area, methods and keywords.                                     |
| Batch analysis                        | Analyze eligible papers within a project.                                                                     |
| Semantic search                       | Retrieve conceptually related passages from the project-specific FAISS index.                                 |
| Two-stage gap detection               | Generate candidate gaps, retrieve evidence and perform deeper synthesis.                                      |
| Evidence traceability                 | Associate gaps with source papers, supporting snippets and explanations.                                      |
| Grounding evaluation                  | Compute evidence coverage, citation support, retrieval relevance and cross-paper support.                     |
| Research planning                     | Suggest research directions and validation approaches.                                                        |
| Operation monitoring                  | Track progress, execution timings and cancellation of long-running operations.                                |
| Report generation                     | Compile individual analyses and cross-paper findings into downloadable Markdown and PDF reports.              |
| Local inference                       | Use Qwen2.5 7B through Ollama without requiring a paid cloud inference API for the documented local workflow. |

## Architecture

```mermaid
flowchart TD
    U[Researcher] --> F[React and TypeScript frontend]
    F <-->|REST API / JWT| B[FastAPI backend]
    B <--> DB[(SQLite / SQLAlchemy)]
    B --> P[PDF extraction and text processing]
    P --> E[Sentence Transformers embeddings]
    E --> V[(Project-specific FAISS index)]
    B --> A[Analysis and gap synthesis services]
    A <--> V
    A <--> L[Ollama / Qwen2.5 7B]
    A --> G[Evidence validation and grounding metrics]
    G --> DB
    B --> R[Markdown and PDF report service]
    B --> O[Operation tracking and cancellation]
```

The frontend handles interaction and visualization. FastAPI coordinates document processing, model calls, retrieval and persistence. SQLite stores structured application records; FAISS stores searchable vectors. Ollama serves the language model locally. The diagram above is a simplified representation of the documented architecture.

![Detailed system architecture](docs/screenshots/architecture.png)

## AI pipeline

### 1. Document ingestion and indexing

- Extract text from uploaded PDFs using PyMuPDF.
- Clean extracted text, including whitespace and hyphenation handling.
- Split text into overlapping passages (documented defaults: 1,000 characters with 200-character overlap).
- Preserve source-paper identifiers and available chunk metadata.
- Generate 384-dimensional embeddings using `all-MiniLM-L6-v2`.
- L2-normalize vectors and index them using FAISS `IndexFlatIP` for cosine-similarity retrieval.

### 2. Structured individual-paper analysis

Qwen2.5 7B produces structured information from each paper, including research problem, objectives, methodology, datasets, algorithms/models, key findings, limitations, future work and domain-specific context. These records support comparison across studies. Pydantic schemas support structured data validation.

### 3. Semantic search

A natural-language query is embedded using the same embedding model. FAISS retrieves relevant passages from the selected project's collection, allowing users to inspect source text rather than relying solely on generated summaries.

### 4. Two-stage evidence-grounded research-gap detection

```mermaid
flowchart TD
    A[Structured paper analyses] --> B[Stage 1: Candidate gap proposal]
    B --> C[Semantic evidence retrieval]
    C --> D[Stage 2: Deep synthesis with retrieved context]
    D --> E[Validate source IDs and evidence snippets]
    E --> F[Compute grounding metrics]
    F --> G[Persist gap dossiers and evidence traces]
    G --> H[Research directions and validation approaches]
    H --> I[Comprehensive report]
```

Stage 1 uses individual-paper analyses to propose potential gaps. Stage 2 retrieves relevant passages for each candidate and supplies them to the LLM for deeper cross-paper synthesis. The system validates proposed evidence, calculates grounding indicators and presents gap dossiers with supporting passages, explanations and suggested research directions.

### 5. Report generation

The report service consolidates stored analyses and research-gap findings, uses the configured LLM where required for synthesis, assembles Markdown, and renders a styled PDF. Operation tracking exposes progress and timing information during computationally expensive stages.

## Evidence grounding

The evidence validation implementation checks that a cited paper exists and that the normalized snippet, or its first 50 characters, matches a retrieved chunk from that paper. Evidence failing these checks is excluded. This is textual traceability, not semantic entailment verification.

| Metric                   | Formula          | Interpretation                                                 |
| ------------------------ | ---------------- | -------------------------------------------------------------- |
| Evidence Coverage (EC)   | `min(1, Nv / 2)` | Whether at least two validated evidence items are available.   |
| Citation Support (CS)    | `Nv / Nr`        | Proportion of proposed evidence items passing validation.      |
| Retrieval Relevance (RR) | `sum(si) / N`    | Average similarity of matched evidence chunks.                 |
| Cross-Paper Support (CP) | `min(1, Np / 2)` | Whether validated evidence spans at least two distinct papers. |

`Nv` = validated evidence count; `Nr` = raw evidence count; `Np` = distinct supporting papers; `si` = retrieval similarity; `N` = number of matched chunks. Empty evidence sets are handled by the implementation.

**Evidence Grounding Score:**

$$GS = 0.30EC + 0.30CS + 0.20RR + 0.20CP$$

The score is displayed on a 0–100 scale. A lexical conflict indicator additionally flags potential disagreement based on terms such as _contradict_, _conflict_ and _inconsistent_. It is not a semantic contradiction detector.

A high grounding score does not guarantee factual correctness, scientific novelty, or logical support for the generated claim.

## Technology stack

| Layer               | Technologies                                                                 |
| ------------------- | ---------------------------------------------------------------------------- |
| Frontend            | React, TypeScript, Vite, Tailwind CSS, Lucide React, React Router DOM, Axios |
| Backend             | Python 3.11, FastAPI, Uvicorn, Pydantic, HTTPX                               |
| Database            | SQLite, SQLAlchemy                                                           |
| Document processing | PyMuPDF, custom regex-based text processing                                  |
| Embeddings          | Sentence Transformers, all-MiniLM-L6-v2                                      |
| Vector search       | FAISS, IndexFlatIP, L2 normalization                                         |
| Generative AI       | Ollama, Qwen2.5 7B, RAG, structured prompting                                |
| Authentication      | JWT Bearer tokens                                                            |
| Reporting           | Markdown and PDF rendering                                                   |
| Testing             | Pytest, TypeScript compilation, Vite build, Oxlint                           |

## Repository structure

Selected paths documented in Appendix A; this is not an exhaustive inventory of the source repository. The `docs/screenshots` directory is a suggested addition.

```text
researchgap-agent/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models/paper.py
│   │   ├── schemas/paper.py
│   │   ├── routes/papers.py
│   │   └── services/
│   │       ├── pdf_extractor.py
│   │       ├── text_processor.py
│   │       ├── embedding_service.py
│   │       ├── vector_store.py
│   │       ├── llm_service.py
│   │       ├── research_gap_service.py
│   │       ├── metrics_service.py
│   │       ├── operation_service.py
│   │       └── report_service.py
│   ├── tests/
│   ├── create_tables.py
│   └── requirements.txt
├── frontend/
│   ├── src/pages/ResearchGapsWorkspaceView.tsx
│   └── package.json
├── docs/screenshots/
└── README.md
```

## Installation and setup

### Prerequisites

- Python 3.11 and Node.js 20 (use a release compatible with the project's Vite dependency), npm and Git.
- Ollama installed and running.
- 8 GB RAM minimum; 16 GB or more recommended; approximately 10–15 GB free disk space.
- Optional CUDA-compatible GPU with 6 GB or more VRAM for faster inference.
- A collection of text-based research PDFs.

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/researchgap-agent.git
cd researchgap-agent
```

### 2. Prepare the local model

Install Ollama from [ollama.com](https://ollama.com/), then run:

```bash
ollama pull qwen2.5:7b
ollama list
```

If the Ollama service is not already running, start it with `ollama serve` in a separate terminal. Its default endpoint is `http://localhost:11434`. The embedding model may require an initial download.

### 3. Configure and start the backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

For Linux/macOS, activate the environment using `source venv/bin/activate` instead.

Create `backend/.env` with the documented local configuration:

```dotenv
DATABASE_URL=sqlite:///./test.db
BACKEND_PORT=8000
FRONTEND_URL=http://localhost:5173
LLM_PROVIDER=ollama
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_BASE_URL=http://localhost:11434
```

Optional provider keys documented in the report are `GROQ_API_KEY`, `OPENAI_API_KEY` and `GEMINI_API_KEY`. Do not commit real keys. Check the actual source configuration for any additional required authentication settings.

```bash
python create_tables.py
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend: `http://localhost:8000` · Health: `http://localhost:8000/health` · FastAPI interactive docs (if enabled): `http://localhost:8000/docs`.

### 4. Start the frontend

From the repository root in a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Keep the backend and Ollama running. To compile the frontend for production, run `npm run build`.

These instructions are based on the report's Appendix A, with a loopback-only backend binding for local development. Verify them against the actual repository before publishing.

## Usage

1. Sign up or log in.
2. Create a research project for a selected topic.
3. Upload relevant PDF papers and allow ingestion/indexing to complete.
4. Analyze individual papers or run batch analysis.
5. Inspect structured results and domain-specific context.
6. Use semantic search to retrieve relevant passages.
7. Run research-gap detection and inspect the resulting gap dossiers.
8. Review evidence snippets, grounding metrics and proposed research directions.
9. Generate and download the comprehensive report in Markdown or PDF.

Example semantic query: `What limitations are reported in real-world validation of digital twins?` Use papers relevant to the query; the system searches the uploaded collection, not the entire web.

## REST API

Representative endpoints documented in Table 3.7. Paths below are relative to the backend API base; verify any router prefix against the source or OpenAPI schema.

| Method       | Endpoint                                                         | Purpose                              |
| ------------ | ---------------------------------------------------------------- | ------------------------------------ |
| GET          | `/health`                                                        | Health check                         |
| POST         | `/auth/signup`                                                   | Create account                       |
| POST         | `/auth/login`                                                    | Authenticate                         |
| POST         | `/auth/change-password`                                          | Change password                      |
| GET / POST   | `/projects`                                                      | List / create projects               |
| GET / PATCH  | `/projects/{project_id}`                                         | Retrieve / update project            |
| POST         | `/projects/{project_id}/papers`                                  | Upload PDF                           |
| GET / DELETE | `/papers/{paper_id}`                                             | Retrieve / delete paper              |
| POST         | `/papers/{paper_id}/analyze`                                     | Start paper analysis                 |
| GET          | `/papers/{paper_id}/analysis`                                    | Retrieve analysis                    |
| POST         | `/projects/{project_id}/analyze-all`                             | Batch analysis                       |
| POST         | `/projects/{project_id}/search`                                  | Semantic search                      |
| POST         | `/projects/{project_id}/research-gaps/detect`                    | Detect gaps                          |
| GET          | `/projects/{project_id}/research-gaps`                           | List gaps                            |
| GET          | `/projects/{project_id}/research-gaps/{gap_id}`                  | Gap details                          |
| POST         | `/operations/start`                                              | Register operation                   |
| GET          | `/operations/{operation_id}`                                     | Operation status                     |
| POST         | `/operations/{operation_id}/cancel`                              | Request cancellation                 |
| GET / POST   | `/projects/{project_id}/reports`                                 | List / generate reports              |
| GET          | `/projects/{project_id}/reports/{report_id}`                     | Report status                        |
| GET          | `/projects/{project_id}/reports/{report_id}/download?format=pdf` | Download PDF (use `md` for Markdown) |

## Screenshots

### Login

![Login](docs/screenshots/login.png)

### Projects dashboard

![Projects dashboard](docs/screenshots/projects-dashboard.png)

![Project overview](docs/screenshots/project-overview.png)

### PDF upload and paper management

![PDF upload and paper management](docs/screenshots/paper-upload.png)

### Structured paper analysis

![Structured paper analysis](docs/screenshots/paper-analysis.png)

![ ](docs/screenshots/spa-1.png)

![ ](docs/screenshots/spa-2.png)

![ ](docs/screenshots/spa-3.png)

### Domain-aware context

![Domain-aware context](docs/screenshots/domain-context.png)

### Batch analysis progress

![Batch analysis progress](docs/screenshots/batch-progress.png)

![ ](<docs/screenshots/batch-progress(1).png>)

### Semantic search

![Semantic search](docs/screenshots/semantic-search.png)

### Research-gap detection

![Research-gap detection](docs/screenshots/gap-detection.png)

### Identified research gaps

![Identified research gaps](docs/screenshots/research-gaps.png)

![ ](<docs/screenshots/research-gaps(1).png>)

### Supporting evidence and traceability

![Supporting evidence and traceability](docs/screenshots/evidence-trace.png)

### Evidence grounding metrics

![Evidence grounding metrics](docs/screenshots/grounding-metrics.png)

### Comprehensive research report

![Comprehensive research report](docs/screenshots/research-report.png)

![ ](<docs/screenshots/research-report(1).png>)

### Evaluation environment

Windows 11, Intel Core i7-13620H, 16 GB DDR5 RAM, NVIDIA RTX 3050 laptop GPU (6 GB), Qwen2.5 7B Q4_K_M with a 16,384-token configured context window, and FAISS CPU index.

### Functional testing

| Check                            | Reported result                                             |
| -------------------------------- | ----------------------------------------------------------- |
| Backend Pytest                   | 167 passed across 17 modules, 0 failures, 1 warning; 7.51 s |
| Frontend TypeScript / Vite build | 0 reported type errors; build completed in 29.20 s          |
| Frontend lint                    | 0 fatal errors; 16 warnings                                 |

Run backend tests from the repository root with the backend environment activated: `pytest backend/tests`. From `frontend/`, run `npm run build` and `npm run lint`.

### Retrieval and processing benchmarks

| Operation                            |          Measured latency |
| ------------------------------------ | ------------------------: |
| PDF extraction (30 pages)            |                    0.18 s |
| Embedding model cold initialization  |                   21.17 s |
| Single-chunk cold embedding          |                     47 ms |
| Single-chunk warm embedding (5 runs) | 15.75 ms reported average |
| FAISS addition (10 vectors)          |                   1.82 ms |
| FAISS top-5 search (100 vectors)     |                  < 0.5 ms |

### End-to-end evaluation

The system uses user-provided PDFs rather than a fixed training dataset. Two sample corpora were used for evaluation.

| Metric                          | Clinical AI | Smart Manufacturing |
| ------------------------------- | ----------: | ------------------: |
| Papers                          |           3 |                   5 |
| Batch analysis                  |    705.64 s |            630.96 s |
| Gap detection                   |    405.46 s |            460.17 s |
| Report compilation              |    225.43 s |            175.01 s |
| Total reported pipeline latency |  1,336.53 s |          1,266.14 s |
| Synthesized gaps                |           3 |                   5 |
| Validated evidence snippets     |           9 |                  14 |
| Grounding score range           |  84.0–84.7% |          87.3–89.9% |

### Research-gap grounding results

| Example synthesized gap                              | Grounding score |
| ---------------------------------------------------- | --------------: |
| Data Privacy and Algorithmic Bias in Healthcare      |           84.7% |
| Standardization in Healthcare AI R&D                 |           84.2% |
| Long-term Effects of AI on Clinical Outcomes         |           84.0% |
| Lack of Real-World Validation in Digital Twins       |           89.9% |
| Inadequate Datasets for Industrial AI Training       |           88.8% |
| Cross-Domain ML Integration in PLM                   |           88.4% |
| Reinforcement Learning for Predictive Maintenance    |           87.8% |
| Cybersecurity Protocols for Industrial Digital Twins |           87.3% |

Across the eight evaluated gaps, 23 evidence snippets passed textual validation and all gaps recorded citation support and evidence coverage of 1.0. Cross-paper support was 0.5 for the clinical gaps and 1.0 for the manufacturing gaps. These results characterize the evaluated collections only; they are not an accuracy benchmark or proof that the gaps are novel.

## Limitations and future work

- Results depend on the completeness, relevance and quality of uploaded papers; the system does not establish global novelty.
- Text extraction may be incomplete for scanned PDFs, complex layouts, tables and figures; OCR is not part of the documented extraction pipeline.
- Local LLM synthesis can take several minutes and depends on hardware, model and context size.
- General-purpose embeddings may underperform on specialized scientific terminology.
- Text matching and lexical conflict detection do not establish semantic entailment or reliably detect all contradictions.
- The evaluation uses two small corpora and does not establish generalization across all research domains.

Potential extensions include OCR and layout-aware extraction, domain-specific embedding models, semantic evidence verification, stronger contradiction detection, larger expert-reviewed evaluation datasets, and optimized inference and retrieval for larger collections. These are future directions, not implemented features.

## Responsible use and repository hygiene

The documented system is a local-first research prototype, not a production security certification. Use papers you have permission to process and distribute. Do not publish private research documents, account data, tokens, API keys, local databases, generated reports containing private information, or model weights. Review `.gitignore` before committing, including `.env`, virtual environments, `node_modules`, local SQLite files, uploads and generated vector indexes. Keep only sanitized sample assets where appropriate.

## Author and acknowledgements

**Dhayanidhi J P**
**email:** jpdhayanidhi@gmail.com

### Documentation and references

- _ResearchGap Agent: An Evidence-Grounded AI System for Literature Synthesis and Research Gap Identification_, final project report, November 2026 (architecture: Chapter 4; demonstrations: Chapter 6; evaluation: Chapter 7; implementation: Appendix A).
- [FastAPI](https://fastapi.tiangolo.com/), [Ollama](https://ollama.com/), [Qwen2.5 7B](https://ollama.com/library/qwen2.5:7b), [Sentence Transformers](https://www.sbert.net/), [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [FAISS](https://github.com/facebookresearch/faiss), [PyMuPDF](https://pymupdf.readthedocs.io/), [React](https://react.dev/).
