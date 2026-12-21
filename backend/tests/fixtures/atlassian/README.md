# Nagrane odpowiedzi Atlassian Cloud (testy kontraktu, iteracja 15)

Kształty odpowiedzi według dokumentacji Atlassian (Jira Cloud REST v3, Confluence Cloud REST v2) — **dane fikcyjne**,
bez połączenia z prawdziwą witryną (Z15-8). Używa ich atrapa `tests/atlassian_fake.py` (`httpx.MockTransport`):
CI nigdy nie łączy się z Atlassian.

| Plik | Endpoint |
|---|---|
| `jira_issues.json` | `GET /rest/api/3/issue/{key}` (zgłoszenia startowe atrapy: opis w ADF, historia zmian, komentarze) |
| `jira_createmeta.json` | `GET /rest/api/3/issue/createmeta/{projectKey}/issuetypes` (witryna po polsku: „Historyjka”) |
| `jira_myself.json` | `GET /rest/api/3/myself` |
| `confluence_spaces.json` | `GET /wiki/api/v2/spaces?keys=…` |
| `confluence_pages.json` | `GET /wiki/api/v2/pages/{id}?body-format=storage` (strony startowe przestrzeni) |
