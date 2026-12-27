<a id="top"></a>

<h1 align="center">Jan_Setu &nbsp;·&nbsp; जन सेतु</h1>

<p align="center">
  A multilingual civic app for citizens in India.<br>
  Explore government schemes, report neighbourhood issues, practise applications and check claims.
</p>

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> &nbsp;·&nbsp;
  <a href="#citizen-guide"><strong>Citizen guide</strong></a> &nbsp;·&nbsp;
  <a href="#technology-stack"><strong>Technology stack</strong></a> &nbsp;·&nbsp;
  <a href="#project-commands"><strong>Project commands</strong></a>
</p>

![Jan Setu homepage showing the four citizen services and a link to the public dashboard](docs/images/jan-setu-home.webp)

> [!IMPORTANT]
> **Jan Setu runs as a local demo.** Civic reports are saved in your local database. Policy explanations and claim checks use sample data. No complaints, applications or payments reach a government office.

## Quick start

If Jan Setu is already running, open [the homepage](http://localhost:3000) and select **Explore services**. All four tools work without an account.

To run your own copy, install Docker with Docker Compose, Make, Python 3 and curl. Start Docker, then run the following command in the project folder.

```sh
make dev
```

The first run creates `.env` from [`.env.example`](.env.example) if needed and builds the services. **No API keys are required.** Once startup finishes, visit [localhost:3000](http://localhost:3000).

**Choose your language** with the globe menu. The homepage and PolicyLens offer English, हिन्दी, বাংলা, தமிழ், తెలుగు and मराठी. Some forms remain in English.

**Create a local account** by selecting **Sign in → Create an account**. Use a test email and a unique password.

## Citizen guide

### 📄 PolicyLens · Understand a government scheme

1. Open [PolicyLens](http://localhost:3000/policylens) and choose a language. Paste a notice or upload a PDF, image or text file. A URL alone is saved as a reference.
2. Select **Analyse Document** to explore the sample scholarship, its benefits and the documents required.
3. Enter fictional details and select **Check Eligibility**, or type a question and select **Ask**.

> [!TIP]
> For the sample scholarship, enter `300000` for annual income in rupees, `20` for age and `OBC` for category. Change the income to `900000` and check again to see which rule changes the result.

### 📍 FixMyCity · Report a neighbourhood issue

1. Open [FixMyCity](http://localhost:3000/report), choose a category and describe the problem. You can attach a JPG or PNG up to 10 MB.
2. Enter coordinates or select **Use My Location** if you are at the site and want to share its location.
3. Select **Submit report → Track ticket**. To check progress later, open the [public dashboard](http://localhost:3000/dashboard) and select the ticket ID.

**Protect your privacy.** People who can access the app can see report locations and descriptions. Use a fictional location for practice and keep personal details out of reports.

### 🤖 ServiceBot · Practise an application

1. Open [ServiceBot](http://localhost:3000/services) and choose a scholarship, driving licence renewal or farm subsidy.
2. Use **fictional details only**. Never enter real Aadhaar or bank account numbers.
3. Read the consent statement, tick the box and select **Start ServiceBot**.
4. Review the details. Select **Confirm demo** for a simulated reference number or **Cancel** to stop.

### 🛡️ TruthShield · Check a claim or image

Open [TruthShield](http://localhost:3000/verify) and choose an input.

| Input | What to do |
| --- | --- |
| **Text or claim** | Paste a headline or message and select **Verify Claim**. |
| **Image** | Upload a JPG or PNG up to 10 MB and select **Analyse Media**. |

Read the evidence and limitations alongside the result. Check the original source before sharing a claim or relying on a verdict.

## Technology stack

| Layer | Technologies | How Jan Setu uses them |
| --- | --- | --- |
| [Web interface](apps/web) | Next.js 16, React 19, TypeScript, Tailwind CSS, Lucide | Displays forms, language controls and the public dashboard on desktop and mobile. |
| [API](apps/api) | Python 3.11, FastAPI, Pydantic, Uvicorn | Validates requests and connects the four tools to their processing logic. |
| [Data](apps/api/models.py) | PostgreSQL 16, SQLAlchemy, asyncpg, Alembic | Stores accounts, reports and ticket history, and manages database changes. |
| [Policy and evidence tools](packages/platform) | Python, document retrieval, OCR and language model adapters | Splits documents into passages and retrieves evidence. The default demo uses sample responses. |
| [Service automation](packages/servicebot) | YAML, Python, Flask | Defines application steps in YAML. A Python agent pauses for review, and Flask serves a [mock portal](apps/mock_portal). |
| [Background jobs](apps/workers) | Celery, Redis | Queues tasks for optional workers and keeps track of application progress. |
| [Local infrastructure](docker-compose.yml) | Docker Compose, MinIO | Starts the app and its dependencies, including a local object storage service. |
| [Testing](tests) | pytest, HTTPX, Ruff, ESLint, TypeScript | Tests API journeys and checks Python and web code for errors. |

### How a report reaches the dashboard

```mermaid
flowchart LR
    A[FixMyCity form] --> B[FastAPI]
    B --> C[Check duplicates and priority]
    C --> D[(PostgreSQL)]
    D --> E[Public dashboard]
    D --> F[Officer queue]
```

The [reporting pipeline](packages/fixmycity/pipeline.py) compares nearby reports, calculates severity and selects the responsible authority. The dashboard and officer queue read the same saved tickets, so status changes appear in both views.

## Project commands

| Command | Purpose |
| --- | --- |
| `make dev` | Build and start the website, API and mock portal. |
| `make logs` | Follow the service logs while troubleshooting. |
| `make test` | Run the automated suite with temporary PostgreSQL and Redis data. |
| `make down` | Stop the app and keep saved data. |

[API documentation](http://localhost:8000/api/docs) · [Health check](http://localhost:8000/health) · [Mock portal](http://localhost:5050) · [Back to top](#top)
