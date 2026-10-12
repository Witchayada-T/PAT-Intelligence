# Where AI connects

No AI account needs to be connected now. The application and Python news collector run independently. No live AI request is made on page load, during collection, or during stored-news searches.

```mermaid
flowchart LR
    Sources[Permitted news feeds and pages] --> Python[Python collection and screening]
    Python --> DB[(Local SQLite evidence)]
    DB --> Search[News search: no AI calls]
    DB --> Backend[Go API / Python analysis]
    Question[User explicitly asks for analysis] --> Backend
    Backend --> AI[Local backend AI adapter]
    AI --> Draft[Draft answer / summary / impact report]
    Draft --> Review[Administrator review]
    Review --> Approved[Approved shared briefing]
```

The backend adapter is the connection point. The local browser, news publishers and GitHub never need a model API key. Users on the same Windows installation call the same local backend; its selected API project is billed for explicit analysis requests.

| Stage | AI required? | Current implementation |
|---|---|---|
| News collection / feed parsing / deduplication | No | Python + SQLite |
| Industry keyword screening / stored-news search | No | Python rules / SQL |
| Store metadata and citations | No | Versioned SQLite records |
| Thai summary and PAT impact draft | Yes for automatic generation | OpenAI Responses adapter |
| Economic report draft / PAT assistant answer | Yes for automatic generation | Same OpenAI adapter |
| Admin review / approval / display / document import | No | Backend roles + history |
| Manual ChatGPT packet export/import | No app API call | User operates their own ChatGPT separately |

## Choose later: OpenAI or Claude

**OpenAI:** implemented in `collector/analysis.py` → `request_payload()`, calling `https://api.openai.com/v1/responses`. Article assessment (`generate()`), economic report (`collector/economy.py::make_report()`) and assistant (`collector/assistant.py::ask()`) use this adapter. Later, configure `PAT_GPT_API_KEY` privately on the Windows account that runs PAT Intelligence and optionally `PAT_GPT_MODEL`, then restart the application. API billing is separate from ChatGPT subscriptions. No connection is configured by this update.

**Claude:** not implemented yet. Add an Anthropic Messages adapter at the same backend boundary, map structured responses and provider token usage into the existing schema/usage ledger, and test refusals, citations, errors, account permissions and caps before enabling it. Store the future Anthropic credential in the private Windows environment. Claude web subscriptions likewise do not supply API access automatically. Do not set an Anthropic key in `PAT_GPT_API_KEY`; it will not work with the OpenAI endpoint.

The built-in instructions require citations, core news facts, explicit assumptions and missing-data requests; they do not permit invented PAT financial estimates. The administrator controls additional focus/master instructions. Users simply enter questions and select evidence. Responses remain drafts until reviewed. A configurable per-account and shared daily attempt cap, plus actual token usage, applies to all automatic analysis calls. Caps are not a dollar-spending guarantee.

Read the [shareable OpenAI setup PDF](PAT-OpenAI-Registration-and-Connection-Guide.pdf) when a provider is selected. Exposed keys must be revoked; never connect using a key pasted into chat.
