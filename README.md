DecisionOS
From Business Data to Intelligent Business Decisions
Ask. Analyse. Predict. Act. Improve.

DecisionOS is an AI-powered business decision and automation platform
designed to transform raw business data into actionable insights and
controlled business operations.

It brings together AI-powered data analysis, inventory intelligence,
logistics optimization, and persistent decision memory in one unified
platform.
Instead of simply showing businesses what is happening, DecisionOS
helps them understand why it is happening, what is likely to happen
next, and what action they should take.

Table of Contents
1. Overview
2. Problem Statement
3. Our Solution
4. Features
5. System Architecture
6. Multi-Agent Architecture
7. Decision Memory System
8. Technology Stack
9. Project Structure
10. Data and Database Architecture
11. Application Workflow
12. Installation and Setup
13. Environment Configuration
14. Running the Application
15. API Documentation
16. Security and Reliability
17. Testing
18. Deployment
19. Future Scope
20. Contributing
21. License
1. Overview
Businesses generate large amounts of operational data every day through
sales, inventory, warehouses, suppliers, customer orders, and logistics
operations. However, this data is often scattered across different
systems. Business owners and managers must manually analyse reports,
identify problems, forecast demand, and decide what action to take.

DecisionOS aims to simplify this process through an integrated
AI-powered decision intelligence system.
Vision
Build a unified intelligence layer that connects business data, AI
reasoning, operational workflows, and feedback-driven learning.
What DecisionOS does
- Understands business questions written in natural language.
- Analyses actual business database records.
- Generates insights, reports, and visualizations.
- Predicts inventory shortages and demand patterns.
- Recommends inventory replenishment.
- Optimizes logistics and delivery routes.
- Creates purchase order drafts for approval.
- Remembers previous decisions and user feedback.
- Improves future recommendations using relevant historical context.
2. Problem Statement
Modern businesses face several interconnected operational challenges.
  Problem                             Business impact
  Scattered business data             Difficult to get a unified
operational view

  Manual data analysis                Slow decision-making

  Unpredictable inventory demand      Stockouts and excess inventory

  Inefficient logistics               Higher delivery costs and delays

  Repeated decision-making            Previous experiences are not
effectively reused
Disconnected tools                  No unified workflow from insight to
action
Traditional analytics tools primarily help businesses understand
historical performance. Operational systems manage transactions, while
general-purpose AI assistants may lack access to business-specific
context and controlled execution.

The missing layer is an integrated system that connects analysis,
prediction, operational action, and continuous feedback.
3. Our Solution
DecisionOS combines specialized AI agents with a centralized business
data layer and a persistent decision memory system.
Three core intelligence layers
1. AI Business Analyst --- lets users ask questions about their
   business in natural language. The system interprets the question,
   retrieves relevant business data, performs analysis, and generates a
   response with supporting visualizations.
2. Inventory and Logistics Intelligence --- monitors inventory
   levels, forecasts demand, identifies stockout risks, recommends
   reorder quantities, and optimizes delivery routes.
3. Persistent Decision Memory --- stores relevant business
   preferences, previous recommendations, decisions, and feedback, then
   retrieves past experiences when generating future recommendations.
4. Features
AI Business Analyst
- Natural-language business queries.
- Database-aware analysis.
- Controlled natural-language-to-SQL generation.
- Dynamic charts and visualizations.
- Revenue and sales analysis.
- Product and warehouse performance analysis.
- Evidence-backed responses using actual database records.
Smart Inventory Management
- Product and category management.
- Multi-warehouse inventory tracking.
- Stock movement history.
- Low-stock detection.
- Demand forecasting.
- Stockout risk prediction.
- Recommended reorder quantities.
- Supplier information management.
Intelligent Logistics
- Warehouse and delivery location management.
- Delivery route planning and optimization.
- Distance and estimated travel-time analysis.
- Multi-stop route planning.
- Operational constraint handling.
Purchase Order Automation
- AI-generated purchase order drafts.
- Supplier selection support.
- Recommended order quantities.
- Approval workflow.
- Purchase order history.
- Audit trail of actions.
Safety principle: External or business-critical actions require
appropriate authorization and human approval.

Decision Memory Center
- Business preference memory.
- Historical decision records.
- Recommendation history.
- User feedback collection.
- Context retrieval.
- Feedback-aware recommendations.
Business Dashboard
- Revenue overview and sales trends.
- Inventory health and stockout alerts.
- Pending approvals.
- Operational insights.
- Recent agent activities.
Data Management
- CSV and Excel data import.
- Product, warehouse, and supplier management.
- Data validation.
- Organization-level data isolation.
- Database-backed reporting.
5. System Architecture
DecisionOS is deployed as a browser-based Next.js application, a
FastAPI service, and a PostgreSQL database. The frontend calls the API
over HTTPS; server-side API keys and database credentials are never
needed by the browser.
```mermaid
flowchart LR
    subgraph Browser["Browser and Vercel"]
        User["Business user"]
        UI["Next.js App Router"]
        Auth["AuthProvider"]
        Token[("JWT in localStorage")]
        Client["apiFetch"]
        User --> UI
        UI --> Auth
        Auth <--> Token
        UI --> Client
        Token --> Client
    end

    subgraph Render["Render FastAPI service"]
        Middleware["CORS, security headers, rate limiting"]
        App["FastAPI / Uvicorn"]
        Identity["JWT validation, role and organization membership"]
        Routers["Auth, dashboard, analyst, inventory, data, forecast,<br/>logistics, orders, memory APIs"]
        Services["SQLAlchemy sessions and domain services"]
        Graph["LangGraph workflow"]
        SafeSQL["Read-only SQL validation and execution"]
        Client -->|"HTTPS JSON + Bearer token"| Middleware
        Middleware --> App --> Routers
        Routers --> Identity
        Routers --> Services
        Routers --> Graph
        Graph -->|"Analyst node"| SafeSQL
    end

    subgraph Neon["Neon PostgreSQL"]
        BusinessData[("Users, organizations,<br/>inventory and operations")]
        AgentData[("Agent runs, conversations,<br/>preferences and memories")]
    end
    Identity --> BusinessData
    Services --> BusinessData
    SafeSQL --> BusinessData
    Graph --> AgentData
    Services --> AgentData

    subgraph Providers["Optional external providers"]
        LLM["Gemini or OpenAI"]
        Maps["OSRM or Google Maps"]
    end
    Graph -->|"Server-side provider key"| LLM
    Services --> Maps
```
The LangGraph workflow currently executes Analyst and Inventory nodes.
Logistics optimization and purchase-order approval are separate
authenticated API workflows. Decision memories and their feature-hashed
embeddings are persisted in organization-scoped PostgreSQL records;
the current retrieval implementation scores them in application code
rather than querying a separate vector database.

Registration and sign-in return a bearer token. The frontend stores it
in browser `localStorage` and sends it in the `Authorization` header on
subsequent protected API requests. The backend verifies the token,
active user, organization membership, and role before returning
organization-scoped data.

Deployment request path:
```mermaid
sequenceDiagram
    actor User
    participant Web as Next.js on Vercel
    participant API as FastAPI on Render
    participant Auth as JWT and RBAC dependencies
    participant DB as Neon PostgreSQL
    participant Agent as Agent or domain service
    participant LLM as Gemini or OpenAI

    User->>Web: Register or sign in
    Web->>API: POST /api/auth/register or /api/auth/login
    API->>DB: Create workspace/user or verify password
    DB-->>API: Persisted account and organization
    API-->>Web: JWT and user profile
    Web->>Web: Store JWT in localStorage
    User->>Web: Request dashboard or business action
    Web->>API: HTTPS request with Bearer JWT
    API->>Auth: Validate user, organization, and role
    Auth->>DB: Load active user and membership
    DB-->>Auth: Identity and role context
    API->>Agent: Run authorized feature workflow
    opt LLM-backed analysis
        Agent->>LLM: Send prompt using server-side API key
        LLM-->>Agent: Analysis result
    end
    Agent->>DB: Read/write organization-scoped records
    DB-->>Agent: Business data and persisted state
    Agent-->>API: Result, evidence, and workflow status
    API-->>Web: JSON response
    Web-->>User: Render result or approval request
```
Architecture principles
- Modular and maintainable services.
- Separation of business logic and AI reasoning.
- Centralized authentication and authorization.
- Database-backed insights.
- Controlled agent tool execution.
- Human approval for sensitive actions.
- Persistent memory with feedback.
- Organization-level data isolation.
6. Multi-Agent Architecture
DecisionOS uses specialized agents rather than relying on one
general-purpose agent for every task.
The implemented LangGraph is in `backend/app/agents/graph.py`. It
classifies requests, retrieves organization-scoped memory and
preferences, and routes graph execution to the Analyst or Inventory
node. Logistics optimization and purchase-order approval are handled by
their dedicated API routers rather than graph nodes.
6.1 AI Business Analyst
Responsibility: Understand and analyse business data.

Workflow:
1. Receive a natural-language question.
2. Identify the required business entities and metrics.
3. Generate a structured analysis plan.
4. Generate a safe, read-only database query.
5. Validate and execute the query.
6. Analyse the retrieved results.
7. Generate an explanation and visualization.
Business question
      |
      v
Understand business intent
      |
      v
Generate analysis plan
      |
      v
Generate safe, read-only SQL
      |
      v
Validate query
      |
      v
Execute against business database
      |
      v
Analyse actual results
      |
      v
Return explanation and visualization
6.2 Inventory Intelligence Agent
Responsibility: Predict inventory problems and recommend
replenishment.

Core capabilities:
- Analyse historical sales.
- Calculate demand trends.
- Monitor current inventory.
- Estimate stockout risk.
- Recommend reorder quantities.
- Consider supplier lead times and safety stock.
Example decision flow:
Product + Warehouse data
          |
          v
Current stock + Expected demand
          |
          v
Inventory risk analysis
          |
          v
Stockout risk detection
          |
          v
Reorder recommendation
          |
          v
Purchase order draft
          |
          v
Manager approval
Recommendations must be based on available business data and clearly
communicate uncertainty where historical data is insufficient.
6.3 Logistics Optimization Workflow
Responsibility: Improve delivery and warehouse operations.

Core capabilities:
- Analyse delivery locations.
- Calculate route distances.
- Optimize delivery sequences.
- Consider vehicle and capacity constraints.
- Estimate travel time.
- Generate optimized route plans.
Route optimization can use Google OR-Tools with a suitable routing or
mapping provider.
6.4 Decision Memory Service
Responsibility: Preserve relevant historical context and feedback.

Core capabilities:
- Store business preferences.
- Retrieve similar historical decisions.
- Store recommendation outcomes.
- Record user feedback.
- Supply relevant context to other agents.
- Support feedback-aware future recommendations.
6.5 Agent coordination
```mermaid
flowchart TD
    REQUEST["Authenticated analyst query"] --> ORCH["LangGraph orchestrator"]
    ORCH --> MEMORY["Retrieve organization-scoped memories and preferences"]
    MEMORY --> ROUTE{"Selected graph node"}
    ROUTE -->|analyst| ANALYST["Analyst node"]
    ROUTE -->|inventory| INVENTORY["Inventory node"]
    ANALYST --> RESULT["Build response and execution trace"]
    INVENTORY --> RESULT
    RESULT --> STORE["Persist run, logs, and applicable memory"]
    STORE --> RESPONSE["Return result to frontend"]

    LOGISTICS["Logistics API workflow"] --> ROUTE_RESULT["Return route plan"]
    APPROVAL["Purchase-order API"] --> HUMAN["Authorized human approver"]
    HUMAN --> APPROVAL_RESULT["Record approval decision"]
```
7. Decision Memory System
One of the central differentiators of DecisionOS is its feedback-driven
decision memory. Traditional analysis often treats each request
independently. DecisionOS is designed to retain useful business context
and retrieve it when relevant.
Memory categories
  Memory type                         Purpose
  Business Preference Memory          Stores business-specific
preferences and constraints

  Episodic Memory                     Stores previous decisions and their
outcomes

  Recommendation Memory               Stores recommendations generated by
agents

  Feedback Memory                     Stores user feedback on previous
recommendations
Contextual Memory                   Retrieves relevant historical
context for new requests
Feedback learning loop
1. First run: The system analyses historical demand and recommends
   replenishing 100 units of a product.
2. User feedback: The manager explains that the recommendation is
   too high because the product has seasonal demand and the upcoming
   period is expected to be slower.
3. Memory update: The system stores the feedback as a
   business-specific preference or decision context.
4. Second run: When a similar recommendation is requested, the
   system retrieves the relevant context and considers the seasonal
   constraint.
```mermaid
flowchart TD
    A["New Business Request"] --> B["Analyse Current Data"]
    B --> C["Retrieve Relevant Memory"]
    C --> D["Generate Recommendation"]
    D --> E["User Reviews Recommendation"]
    E --> F["Feedback / Decision Outcome"]
    F --> G["Update Decision Memory"]
    G --> H["Future Similar Request"]
    H --> C
```
Important: Memory does not automatically retrain the underlying AI
model. It improves contextual recommendations by storing and retrieving
relevant information. Recommendations should still be validated against
current business data.
8. Technology Stack
  Layer                Technology                   Purpose
  Frontend             Next.js, React, TypeScript   User interface
Styling              Tailwind CSS, shadcn/ui      UI components and styling
Icons                Lucide                       Interface icons
Charts               Recharts                     Data visualization
API Backend          Python, FastAPI              Backend services
Validation           Pydantic                     Request and response validation
ORM                  SQLAlchemy                   Database operations
Database             PostgreSQL                   Business data storage
Memory Retrieval     NumPy + feature hashing      Organization-scoped similarity ranking
AI Orchestration     LangGraph                    Agent workflow orchestration
AI Framework         LangChain                    LLM integration and tools
LLM Provider         Gemini / OpenAI              Reasoning and generation
Data Analysis        Pandas, NumPy                Business data processing
Forecasting          Scikit-learn, Statsmodels    Demand forecasting
Route Optimization   Google OR-Tools              Route optimization
Mapping              OSRM / Google Maps           Route and location services
Cache (optional)     Redis                        Caching and temporary state
Testing              Pytest, Playwright           Automated testing
Deployment           Docker, Render, Vercel       Application deployment
Database Hosting     Neon                         Managed PostgreSQL

The memory service currently stores feature-hashed embeddings in the
relational `agent_memories` table and calculates cosine similarity in
application code. The repository includes pgvector support, but this
memory retrieval path does not currently query a separate pgvector
index.
9. Project Structure
The following is the current high-level repository layout. Feature
routes, schemas, models, and services are separated by responsibility.
```text
DecisionOS/
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── analyst.py, auth.py, dashboard.py
│   │   │   ├── data_sources.py, forecast.py, inventory.py
│   │   │   └── logistics.py, memory.py, orders.py
│   │   ├── agents/
│   │   │   ├── graph.py
│   │   │   └── llm_provider.py
│   │   ├── core/
│   │   │   ├── config.py, database.py
│   │   │   ├── middleware.py, security.py
│   │   ├── models/
│   │   │   ├── core.py, business.py
│   │   │   └── operations.py, agents.py
│   │   ├── schemas/
│   │   │   ├── agents.py, auth.py
│   │   │   └── business.py, operations.py
│   │   └── services/
│   │       ├── analytics_service.py, forecasting_service.py
│   │       ├── import_service.py, logistics_service.py
│   │       ├── memory_service.py, seed_service.py
│   │       └── sql_security.py
│   ├── tests/
│   ├── alembic.ini
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   └── lib/
│   │       ├── api.ts
│   │       └── auth.tsx
│   ├── next.config.ts
│   ├── package.json
│   └── package-lock.json
├── render.yaml
├── docker-compose.yml
└── README.md
```
10. Data and Database Architecture
The implemented persistence layer uses PostgreSQL for business records,
agent execution data, preferences, and decision memories. Decision
memory embeddings are stored as JSON and ranked in application code;
they are organization-scoped alongside the other records.
Logical data domains
  Domain                              Example information
  Organizations                       Organization and tenant-level
records

  Users and access                    User identity, roles, and
permissions

  Products                            Product and category information

  Warehouses                          Warehouse details and locations

  Inventory                           Stock levels and stock movement
history

  Sales and orders                    Business transactions used for
analysis

  Suppliers                           Supplier information and lead times

  Purchase orders                     Drafts, approvals, and order
history

  Logistics                           Delivery locations and route plans
Decision memory                     Preferences, recommendations,
decisions, and feedback
These are logical domains. The SQLAlchemy model classes are grouped in
`backend/app/models/core.py`, `business.py`, `operations.py`, and
`agents.py`; the Alembic revisions in `backend/alembic/versions/` define
the database schema.
Data isolation
Business records must be scoped to the appropriate organization.
Authorization and tenant scoping should be enforced by backend services,
not trusted to frontend filtering alone.
Memory retrieval
The current memory service computes deterministic token/trigram
feature-hashed embeddings and cosine similarity in Python. It filters
memory records by organization before ranking results. The configured
pgvector extension is not the active query path for this service.
11. Application Workflow
A typical DecisionOS interaction follows this flow:
1. A user signs in and accesses the business workspace.
2. The frontend sends a request to the FastAPI backend.
3. Authentication, authorization, and organization context are
   validated.
4. The feature router calls its domain service; Analyst queries enter
   the LangGraph workflow.
5. The graph retrieves relevant organization-scoped memory and routes
   to its Analyst or Inventory node.
6. The service or graph reads the required business data.
7. The workflow produces an analysis, forecast, route, or recommendation.
8. The backend returns the result, evidence, and any visualization
   data.
9. If an operation requires approval, it is presented for authorized
   human review.
10. The decision and user feedback can be stored for future context.
12. Installation and Setup
Prerequisites
- Git
- Node.js 20.9 or newer and npm
- Python 3.11 or newer
- PostgreSQL for development or a Neon development database
- An LLM API key for LLM-backed Analyst workflows
- Optional: mapping provider credentials and Docker
Clone the repository
git clone <YOUR_REPOSITORY_URL>
cd DecisionOS
Frontend setup
cd frontend
npm ci
Create `frontend/.env.local` and set `NEXT_PUBLIC_API_URL` to the local
backend origin, for example `http://localhost:8000`.
Backend setup
Open a second terminal:
cd backend

# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate

pip install ".[dev]"
Create `backend/.env` with the backend variables described in
Environment Configuration. Keep real credentials out of Git.
Database setup
1. Create a PostgreSQL database.
2. Configure its connection in the backend environment.
3. From `backend`, run `alembic upgrade head` against the development
   database.
4. Use only approved development seed data, if the project provides it.
Do not run destructive database reset or seed commands against a
production database.
13. Environment Configuration
Keep secrets in local environment files or your deployment platform's
secret manager. Never commit real credentials.

Backend variables (`backend/.env`, Render environment):
  Variable              Requiredness             Purpose
  DATABASE_URL          Required                 PostgreSQL connection URL;
                                                 production requires TLS
  SECRET_KEY            Required                 Unique JWT signing secret
  FRONTEND_URL          Required                 Exact HTTPS browser origin
                                                 allowed by CORS
  ENVIRONMENT           Required in production   Set to `production`
  AI_PROVIDER           Optional                 `gemini` or `openai`
  GOOGLE_API_KEY        Optional                 Enables Gemini workflows
  OPENAI_API_KEY        Optional                 Enables OpenAI workflows
  PGVECTOR_ENABLED      Optional                 Extension readiness setting
  GOOGLE_MAPS_API_KEY   Optional                 Google Maps integration
  REDIS_URL             Optional                 Redis connection
  LANGSMITH_API_KEY     Optional                 LangSmith tracing

Frontend variables (`frontend/.env.local`, Vercel environment):
  Variable                  Requiredness      Exposure       Purpose
  NEXT_PUBLIC_API_URL       Required          Public         Backend origin;
                                                            no trailing slash
  NEXT_PUBLIC_APP_URL       Optional          Public         Playwright app
                                                            origin when used

`NEXT_PUBLIC_` values are embedded in the browser bundle. Never put
database URLs, JWT signing keys, or provider API keys in frontend
variables.
Environment-file checklist
- [ ] Identify the exact variables read by frontend configuration.
- [ ] Identify the exact variables read by backend configuration.
- [ ] Create local .env files from the repository's example files,
  if present.
- [ ] Add local environment files to .gitignore.
- [ ] Configure production secrets in the hosting provider.
- [ ] Rotate any credential that has been exposed.
Do not copy placeholder values into production and do not expose
server-only credentials through frontend-prefixed variables.
14. Running the Application
Start the backend from `backend`, with its virtual environment
activated:
`python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

Start the frontend from `frontend`:
`npm run dev`

Open `http://localhost:3000`. FastAPI provides interactive API docs at
`http://localhost:8000/docs` and the OpenAPI schema at
`http://localhost:8000/openapi.json`.
15. API Documentation
The intended API is organized around feature domains. Exact paths, HTTP
methods, payloads, and response schemas must be taken from the
implemented FastAPI routers.

  API domain        Responsibility
  Authentication    Sign-in and identity-related operations
Dashboard         Business overview and operational metrics
Analyst           Natural-language business analysis
Inventory         Products, stock, movements, and inventory insights
Logistics         Locations, delivery planning, and route optimization
Purchase orders   Drafts, approvals, and purchase order history
Memory            Decision history, preferences, and feedback
Agents            Agent activity and workflow-related operations

For each implemented endpoint, document:
- HTTP method and route.
- Authentication and required role.
- Request parameters and body schema.
- Response schema and example.
- Validation and error responses.
- Whether the endpoint is read-only or performs a state-changing
  action.
16. Security and Reliability
DecisionOS is designed around controlled access to business data and
controlled execution of operational actions.
Security principles
- Enforce authentication and role-based access control.
- Apply organization-level data isolation to every relevant query.
- Validate request payloads and imported files.
- Keep database credentials and provider API keys server-side.
- Use parameterized database access and validate generated SQL.
- Restrict AI-generated analytical queries to read-only operations.
- Apply least-privilege permissions to agent tools.
- Require explicit authorization and human approval for sensitive
  actions.
- Maintain an audit trail for approvals and operational changes.
- Avoid logging passwords, tokens, API keys, or sensitive business
  data.
AI and operational safeguards
- Treat model output as untrusted until validated.
- Validate SQL before execution and enforce query limits.
- Do not let natural-language instructions bypass authorization.
- Verify recommendations against current business records.
- Communicate uncertainty when data is incomplete or insufficient.
- Separate recommendations and drafts from committed business actions.
- Record approval status and action outcomes.
Reliability
- Handle provider timeouts and unavailable dependencies.
- Validate imported data before writing it to business records.
- Use transactions for related database changes.
- Make state-changing operations safe against accidental duplicate
  execution where applicable.
- Monitor errors, latency, and agent/tool execution.
- Back up production data and test restoration procedures.
17. Testing
The backend uses Pytest. The frontend provides TypeScript, ESLint, and
Playwright end-to-end checks; this repository does not configure Vitest
or an `npm test` script.
Recommended test coverage
  Area                                What to verify
  Authentication and RBAC             Valid/invalid access and role
restrictions

  Tenant isolation                    One organization cannot access
another organization's records

  Data imports                        Valid files, invalid rows,
duplicates, and large files

  Analyst                             Query validation, read-only
enforcement, and result correctness

  Inventory                           Stock calculations, low-stock
detection, and reorder
recommendations

  Forecasting                         Input validation, insufficient
history, and forecast output

  Logistics                           Constraints, route feasibility, and
route result validation

  Purchase orders                     Draft creation, approval
permissions, and audit history

  Decision memory                     Storage, retrieval, relevance, and
feedback association

  Frontend                            Critical user flows and
error/loading states
Integrations                        Provider failures, timeouts, and
retry behavior
Example commands
Backend (from `backend`, with development dependencies installed):
`python -m pytest`

Frontend (from `frontend`):
`npm run typecheck`
`npm run lint`
`npm run build`
`npm run test:e2e` (when the Playwright browser setup is available)
Before a release, run the repository's linting, type checks, unit tests,
integration tests, and end-to-end tests. Do not describe a feature as
tested unless the corresponding test has actually passed.
18. Deployment
The deployment configuration targets native Python on Render and Next.js
on Vercel. The Render blueprint is `render.yaml`; configure Vercel with
`frontend` as its project root.

Render settings:
- Runtime: Python (selected by `render.yaml`).
- Root directory: `backend`.
- Build command: `pip install .`.
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Health check: `/health`.
- Set `DATABASE_URL`, `SECRET_KEY`, and `FRONTEND_URL` in the Render
  environment. Add `GOOGLE_API_KEY` to enable Gemini-backed workflows.
- Set `FRONTEND_URL` to the exact HTTPS Vercel origin.

Vercel settings:
- Project root: `frontend`.
- Framework: Next.js.
- Set `NEXT_PUBLIC_API_URL` to the public Render origin (no trailing
  slash). `NEXT_PUBLIC_APP_URL` may be set to the public Vercel URL for
  the Playwright configuration.

Docker is optional for the selected Render + Vercel deployment. If
building the frontend image, pass the public backend origin at build time:
`docker build -f frontend/Dockerfile --build-arg NEXT_PUBLIC_API_URL=https://your-render-service.onrender.com frontend`.
The image uses the standard Next.js server and honors `PORT`. The
frontend build stage creates an empty `public` directory only when the
repository has no public assets. Local Docker Compose runs migrations
through its one-shot `migrate` service against its local PostgreSQL
container; the backend image itself never migrates on startup.

Database migrations are deliberately not run by the Render start command.
Review the migration plan, test it on a Neon development branch, back up
production, and obtain explicit approval before running
`alembic upgrade head` against the production database. After approval,
run it once from the Render Shell in the `backend` directory. Application
startup checks the database but does not mutate its schema.

Deployment checklist
- [ ] Configure production environment variables and secrets.
- [ ] Configure the production database connection.
- [ ] Enable required database extensions.
- [ ] Apply reviewed database migrations.
- [ ] Configure allowed frontend origins and CORS.
- [ ] Configure HTTPS and secure cookie/token settings as applicable.
- [ ] Verify authentication and organization-level isolation.
- [ ] Verify LLM and mapping provider connectivity.
- [ ] Verify approval workflows for business-critical actions.
- [ ] Configure logs, monitoring, and error reporting.
- [ ] Configure database backups and recovery procedures.
- [ ] Run smoke tests against the deployed application.
Use separate development, staging, and production environments. Never
test destructive migrations or reset procedures on production data.
19. Future Scope
Potential extensions consistent with the DecisionOS architecture
include:
- More forecasting methods and evaluation of forecast accuracy.
- Deeper supplier and procurement intelligence.
- More advanced logistics constraints and fleet planning.
- Additional integrations with business systems.
- More detailed decision outcome analysis.
- Richer audit, monitoring, and approval controls.
These are possible directions, not claims that the capabilities are
already implemented.
20. Contributing
Contributions should preserve the modular architecture and existing
project conventions.
1. Review the existing implementation before changing its structure.
2. Create a focused branch for the change.
3. Keep business logic separate from AI reasoning and UI code.
4. Add or update tests for changed behavior.
5. Validate authorization and organization-level data isolation.
6. Document new configuration requirements and API behavior.
7. Open a pull request with a clear description and test results.
21. License
No license was specified in the supplied project documentation. Add a
LICENSE file and update this section once the project owner has
selected a license. Until then, do not assume that the repository is
open source or grant reuse rights.
Project Status and Documentation Accuracy
This README describes the DecisionOS architecture and intended
capabilities based on the supplied project specification. It is not an
independent verification that every listed feature, module, endpoint, or
integration is implemented.

Before publishing this README as implementation documentation, reconcile
the following with the repository:
- Actual directory and file structure.
- Installed frontend and backend dependencies.
- Real environment-variable names.
- Database schema and migration tooling.
- Implemented API routes and payloads.
- Available test commands and test results.
- Current deployment URLs and provider configuration.
DecisionOS --- From business data to intelligent business decisions.
