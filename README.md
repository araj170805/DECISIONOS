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
DecisionOS follows a modular architecture. The frontend communicates
with a backend API, which coordinates specialized AI agents and business
services.
```mermaid
flowchart TD
    U["Business User"] --> FE["Next.js Frontend"]
    FE --> API["FastAPI Backend"]
    API --> AUTH["Authentication & RBAC"]
    API --> ORCH["AI Agent Orchestrator"]

    ORCH --> ANALYST["AI Analyst Agent"]
    ORCH --> INVENTORY["Inventory Agent"]
    ORCH --> LOGISTICS["Logistics Agent"]
    ORCH --> MEMORY["Decision Memory Agent"]

    ANALYST --> DATA["Business Data Services"]
    INVENTORY --> DATA
    LOGISTICS --> DATA
    MEMORY --> DATA

    DATA --> DB[("PostgreSQL Database")]
    MEMORY --> VECTOR[("pgvector Memory Store")]

    ORCH --> APPROVAL["Approval & Action Engine"]
    APPROVAL --> PO["Purchase Order Service"]
    APPROVAL --> ROUTE["Logistics Execution Service"]

    PO --> DB
    ROUTE --> DB

    API --> RESPONSE["Insights, Charts & Recommendations"]
    RESPONSE --> FE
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
6.3 Logistics Optimization Agent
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
6.4 Decision Memory Agent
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
    USER["User Request"] --> ROUTER["Intent Router"]

    ROUTER --> A["Analyst Agent"]
    ROUTER --> I["Inventory Agent"]
    ROUTER --> L["Logistics Agent"]

    A --> M["Decision Memory"]
    I --> M
    L --> M

    M --> CONTEXT["Relevant Historical Context"]
    CONTEXT --> REASON["Recommendation & Reasoning"]

    REASON --> APPROVAL{"Approval Required?"}
    APPROVAL -->|Yes| HUMAN["Human Review"]
    APPROVAL -->|No| SAFE["Authorized Read-Only Response"]

    HUMAN --> ACTION["Approved Action"]
    SAFE --> RESULT["Return Result"]
    ACTION --> RESULT

    RESULT --> FEEDBACK["Collect Feedback"]
    FEEDBACK --> M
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
Vector Search        pgvector                     Semantic memory retrieval
AI Orchestration     LangGraph                    Agent workflow orchestration
AI Framework         LangChain                    LLM integration and tools
LLM Provider         Gemini / OpenAI              Reasoning and generation
Data Analysis        Pandas, NumPy                Business data processing
Forecasting          Scikit-learn, Statsmodels    Demand forecasting
Route Optimization   Google OR-Tools              Route optimization
Mapping              OSRM / Google Maps           Route and location services
Cache (optional)     Redis                        Caching and temporary state
Testing              Pytest, Playwright, Vitest   Automated testing
Deployment           Docker, Render, Vercel       Application deployment
Database Hosting     Neon                         Managed PostgreSQL

The stack above describes the intended architecture. Actual providers
and packages must match the implementation and dependencies in the
repository.
9. Project Structure
The following is the intended modular structure. Treat it as an
architectural reference and adapt it to the actual repository. Do not
create duplicate folders or move working files just to match this
example.
DecisionOS/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/
│   │   │   ├── dashboard/
│   │   │   ├── analyst/
│   │   │   ├── inventory/
│   │   │   ├── logistics/
│   │   │   ├── purchase-orders/
│   │   │   ├── memory/
│   │   │   ├── agents/
│   │   │   ├── settings/
│   │   │   └── login/
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   ├── dashboard/
│   │   │   ├── charts/
│   │   │   ├── inventory/
│   │   │   └── shared/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── lib/
│   │   ├── types/
│   │   └── styles/
│   ├── tests/
│   ├── package.json
│   └── .env.example
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── auth.py
│   │   │   │   ├── dashboard.py
│   │   │   │   ├── analyst.py
│   │   │   │   ├── inventory.py
│   │   │   │   ├── logistics.py
│   │   │   │   ├── purchase_orders.py
│   │   │   │   ├── memory.py
│   │   │   │   └── agents.py
│   │   │   └── dependencies.py
│   │   ├── agents/
│   │   │   ├── orchestrator.py
│   │   │   ├── analyst_agent.py
│   │   │   ├── inventory_agent.py
│   │   │   ├── logistics_agent.py
│   │   │   └── memory_agent.py
│   │   └── services/
│   │       ├── analytics_service.py
│   │       ├── inventory_service.py
│   │       ├── forecasting_service.py
│   │       ├── logistics_service.py
│   │       ├── approval_service.py
│   │       └── memory_service.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── docs/
├── docker-compose.yml
└── README.md
10. Data and Database Architecture
The intended persistence layer uses PostgreSQL for structured business
data and pgvector for semantic retrieval of decision memories.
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
These are logical domains, not a claim that the repository already
contains tables with these exact names. The actual schema should be
documented from the implemented database migrations/models.
Data isolation
Business records must be scoped to the appropriate organization.
Authorization and tenant scoping should be enforced by backend services,
not trusted to frontend filtering alone.
Vector memory
pgvector is intended to support semantic retrieval of relevant
historical context. Structured decision records should remain available
in the relational data layer.
11. Application Workflow
A typical DecisionOS interaction follows this flow:
1. A user signs in and accesses the business workspace.
2. The frontend sends a request to the FastAPI backend.
3. Authentication, authorization, and organization context are
   validated.
4. The orchestrator identifies the relevant agent or workflow.
5. The agent retrieves the required business data.
6. Relevant decision memory is retrieved where appropriate.
7. The agent produces an analysis, prediction, or recommendation.
8. The backend returns the result, evidence, and any visualization
   data.
9. If an operation requires approval, it is presented for authorized
   human review.
10. The decision and user feedback can be stored for future context.
12. Installation and Setup
Repository-specific note: The supplied project specification
describes the intended architecture, but does not define verified
package scripts, dependency versions, migration commands, or exact
environment-variable names. The commands below are a conventional
starting point. Confirm them against the actual package.json, Python
dependency file, and backend configuration before using them.

Prerequisites
- Git
- Node.js and npm
- Python 3.10 or a version supported by the backend dependencies
- PostgreSQL database with pgvector available if vector memory is
  enabled
- API credentials for the selected LLM provider
- Optional: Redis, mapping provider credentials, and Docker
Clone the repository
git clone <YOUR_REPOSITORY_URL>
cd DecisionOS
Frontend setup
cd frontend
npm install
Create the frontend environment file using the variables required by the
actual frontend configuration. See Environment
Configuration.
Backend setup
Open a second terminal:
cd backend

# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
Create the backend environment file using the variables required by the
actual backend configuration.
Database setup
1. Create a PostgreSQL database.
2. Enable the pgvector extension if semantic memory is enabled.
3. Configure the database connection in the backend environment.
4. Run the migration command defined by the repository's migration
   setup.
5. Use only approved development seed data, if the project provides it.
Do not run destructive database reset or seed commands against a
production database.
13. Environment Configuration
Keep secrets in local environment files or your deployment platform's
secret manager. Never commit real credentials.

The following are configuration categories to verify in the codebase,
not guaranteed variable names:
  Configuration                       Purpose
  Database connection                 PostgreSQL connection string

  LLM provider                        Provider selection and API
credential

  Authentication                      Secret/key and token configuration
used by the auth implementation

  Frontend API URL                    Public backend API base URL

  Mapping provider                    Mapping or routing API
configuration, if used

  Redis                               Cache connection, if enabled
CORS                                Allowed frontend origins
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
The following commands are common defaults. Use the scripts and entry
points actually defined in the repository.
Start the backend
From the backend directory, with the virtual environment activated:
uvicorn app.main:app --reload
Start the frontend
From the frontend directory:
npm run dev
Open the local frontend URL printed by the Next.js development server.
API schema
FastAPI commonly exposes interactive API documentation at /docs and an
OpenAPI schema at /openapi.json when these routes are enabled. Confirm
the configured backend URL and documentation settings in the
application.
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
The intended testing stack includes Pytest, Playwright, and Vitest. The
actual test commands depend on the scripts and configuration present in
the repository.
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
# Backend - if pytest is configured
pytest

# Frontend - use the scripts defined in package.json
npm test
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
