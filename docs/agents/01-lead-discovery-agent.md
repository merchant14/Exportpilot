# Lead Discovery Agent

**Project:** ExportPilot AI  
**Module:** Lead Generation  
**Agent:** Lead Discovery Agent  
**Version:** 1.0  
**Status:** Initial Development

---

## 1. Overview

The Lead Discovery Agent is responsible for discovering potential customers for businesses based on their products or services, target industries, geographical locations and customer requirements.

It uses AI-powered research and multiple permitted data sources to identify relevant businesses and collect publicly available business information.

The agent is designed to serve different types of B2B businesses, including manufacturers, wholesalers, distributors, agencies, service providers and other business entities.

### Primary Objective

Help businesses find relevant potential clients in their selected cities without spending hours on manual internet research.

---

## 2. Problem Statement

Businesses often struggle with finding new customers because:

- Manual client research takes considerable time.
- Potential customers are spread across multiple platforms.
- Finding businesses in specific cities is difficult.
- Contact information is scattered across websites and directories.
- Businesses struggle to identify relevant decision-makers.
- Existing lead-generation processes often produce irrelevant or duplicate leads.

The Lead Discovery Agent aims to reduce this manual work through automated research and structured lead collection.

---

## 3. Agent Responsibilities

The agent must:

1. Understand the business's products or services.
2. Understand the ideal customer profile.
3. Identify relevant target industries.
4. Search for businesses in selected geographical locations.
5. Collect company information from permitted sources.
6. Identify publicly available business contact information.
7. Research potential customer relevance.
8. Classify and qualify discovered leads.
9. Detect duplicate companies.
10. Save leads into the database.
11. Maintain source references and research timestamps.
12. Return structured lead results to the dashboard.

---

## 4. Input Requirements

The agent receives a structured request from the business user.

### 4.1 Business Information

| Field | Description |
|---|---|
| Business name | Name of the user's business |
| Products/services | What the business sells |
| Business description | Overview of the business |
| Target customer | Type of customer being targeted |
| Industry | Relevant customer industry |

### 4.2 Lead Search Requirements

| Field | Description |
|---|---|
| Target country | Country where clients should be found |
| Target cities | Specific cities to search |
| Target industries | Industries of potential customers |
| Buyer/customer type | Retailer, distributor, manufacturer, etc. |
| Keywords | Additional search terms |
| Maximum results | Maximum number of leads to discover |

### 4.3 Example Request

```json
{
  "business_name": "ABC Agricultural Equipment",
  "products_or_services": [
    "Milking Machines",
    "Chaff Cutters"
  ],
  "target_country": "India",
  "target_cities": [
    "Pune",
    "Nashik",
    "Mumbai"
  ],
  "target_industries": [
    "Dairy Farming",
    "Agricultural Equipment"
  ],
  "customer_types": [
    "Distributors",
    "Dealers",
    "Retailers"
  ],
  "keywords": [
    "dairy equipment dealer",
    "agricultural machinery supplier"
  ],
  "max_results": 100
}
```

---

## 5. Agent Workflow

The agent follows a controlled research pipeline.

### Step 1: Understand Search Requirements

- Validate the user's search request.
- Identify relevant customer categories.
- Understand geographical and industry requirements.

### Step 2: Search Query Generation

Use an LLM to generate diverse search queries based on:

- Products and services.
- Target industries.
- City and country.
- Customer types.
- Local business terminology.

### Step 3: Lead Discovery

Search permitted sources, including:

- Web search engines.
- Google Maps and authorised business-data integrations.
- Public company websites.
- Business directories.
- LinkedIn and other social platforms through permitted access.
- Licensed business intelligence providers.

Search results are candidate leads, not automatically verified customers.

### Step 4: Company Research

For every discovered company:

- Visit its publicly accessible website.
- Extract company name and description.
- Identify products and services.
- Identify location and business category.
- Find available business contact information.
- Capture the original source URLs.

### Step 5: Lead Qualification

Evaluate whether the discovered company matches the user's target customer profile.

Consider:

- Industry relevance.
- Product or service relevance.
- Geographical relevance.
- Customer type.
- Evidence supporting the potential business relationship.

Assign a qualification status:

- Qualified
- Potential
- Needs Review
- Rejected

The system must explain why a lead received its classification.

### Step 6: Deduplication

Before saving a company:

- Check its website/domain.
- Compare company names.
- Compare available addresses.
- Identify existing records.
- Avoid creating duplicate company records.

### Step 7: Database Storage

Save relevant information using the company and contact database models.

Maintain:

- Company information.
- Contact information.
- Source URLs.
- Qualification results.
- Discovery timestamps.
- Research timestamps.

### Step 8: Return Results

Return structured results to the application dashboard.

The user should be able to view, search, filter and export discovered leads.

---

## 6. Lead Data Structure

### 6.1 Company Information

| Field | Description |
|---|---|
| Company ID | Unique database identifier |
| Company name | Business name |
| Website | Official website |
| Country | Business country |
| City | Business city |
| Address | Available business address |
| Industry | Company industry |
| Business category | Type of business |
| Products/services | What the company offers |
| Description | Company overview |
| Qualification status | Lead classification |
| Qualification reason | Reason for classification |
| Source URLs | Evidence sources |
| Discovered at | Initial discovery timestamp |
| Last researched at | Latest research timestamp |

### 6.2 Contact Information

| Field | Description |
|---|---|
| Contact ID | Unique identifier |
| Company ID | Associated company |
| Full name | Public business contact name |
| Designation | Job title |
| Department | Department |
| Business email | Public business email |
| Phone number | Public business phone |
| LinkedIn URL | Public professional profile |
| Decision maker | Whether the role is relevant to purchasing |
| Verification status | Verified, unverified or invalid |
| Source URL | Where the information was found |

Do not fabricate missing contact details. Missing fields should remain empty.

---

## 7. Technical Architecture

### Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Agent orchestration | LangGraph |
| LLM integration | LangChain |
| LLM provider | OpenAI |
| Backend API | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Web search | Tavily or authorised search providers |
| Website extraction | Firecrawl |
| Data validation | Pydantic |

### Proposed Agent Nodes

1. `validate_search_request`
2. `generate_search_queries`
3. `discover_leads`
4. `research_companies`
5. `qualify_leads`
6. `deduplicate_leads`
7. `save_leads`
8. `generate_discovery_report`

---

## 8. LangGraph Execution Flow

```mermaid
flowchart TD
    A[Receive Search Request] --> B[Validate Requirements]
    B --> C[Generate Search Queries]
    C --> D[Discover Potential Companies]
    D --> E[Research Company Information]
    E --> F[Qualify Leads]
    F --> G[Deduplicate Companies]
    G --> H[Save Leads to PostgreSQL]
    H --> I[Generate Discovery Report]
    I --> J[Return Results to Dashboard]
```

The workflow should support retries, error handling, partial results and controlled execution.

Parallel searches and company research can be introduced where appropriate, with explicit state reducers and concurrency limits.

---

## 9. Important Business Rules

1. The agent must discover leads according to the customer's search requirements.
2. The system must not restrict discovery to export-related companies.
3. The system must support different industries and business categories.
4. City-level searches must be supported.
5. Only permitted public or licensed data sources may be used.
6. Do not bypass authentication, CAPTCHA, paywalls or technical access restrictions.
7. Do not invent company or contact information.
8. Maintain evidence for important qualification claims.
9. A discovered company must not automatically be treated as a confirmed customer.
10. Do not mark an email or phone number verified without an appropriate verification process.
11. Duplicate records should be avoided.
12. Discovery should support repeat searches without unnecessarily recreating existing leads.
13. Respect applicable privacy, data protection and platform terms.

---

## 10. Error Handling

The agent should handle:

- Search provider failures.
- Website access failures.
- Missing company information.
- Invalid search results.
- LLM output validation errors.
- Database insertion errors.
- Duplicate companies.
- API timeouts.
- Rate limits.

Failures for individual companies should not necessarily terminate the entire discovery job.

Store useful error information for debugging and job reporting without exposing API keys or sensitive information.

---

## 11. Output Requirements

The agent should return:

```json
{
  "job_id": "unique-job-id",
  "status": "completed",
  "total_discovered": 100,
  "total_researched": 85,
  "qualified": 45,
  "potential": 25,
  "needs_review": 10,
  "rejected": 5,
  "duplicates": 15,
  "errors": [],
  "results": []
}
```

Counts and classifications must reflect actual processed records. The example values above are illustrative.

---

## 12. Future Enhancements

- Scheduled recurring lead discovery.
- More search-provider integrations.
- Better company entity resolution.
- Lead scoring and prioritisation.
- Industry-specific research strategies.
- Lead freshness monitoring.
- Discovery history and comparison.
- User feedback to improve lead relevance.
- Integration with the Outreach Agent.

---

## 13. Definition of Done

The first version of the Lead Discovery Agent will be considered complete when:

- Users can submit structured lead-search requirements.
- The agent generates relevant queries.
- It discovers companies in selected cities.
- It researches publicly available company information.
- It qualifies companies using evidence.
- It detects duplicate companies.
- It stores records in PostgreSQL.
- It returns accurate discovery statistics.
- It handles partial failures without losing successful results.
- The workflow can be tested independently and through the API.

**Document Owner:** ExportPilot AI Development  
**Module:** Lead Discovery  
**Status:** Initial Specification