# Gmail API Automation & MCP Toolset (All 29 Operations)

Clean, typed Python engine covering **all 29 Gmail message, thread, draft, label, sensitivity-label, spam, trash, and filter automation operations** — architected with a swappable transport layer (`InMemoryGmailTransport` for instant deterministic `pytest` runs, bindable directly to Google Workspace OAuth 2.0 / Service Account credentials or exposed as an MCP / FastAPI server).

## Architecture

```mermaid
flowchart LR
    Agent["OpenAI / Claude / n8n / CLI"] --> Toolkit["GmailAutomationToolkit (29 Typed Methods)"]
    Toolkit --> Transport["Transport Seam"]
    Transport --> Prod["Google Workspace Gmail API v1 (OAuth 2.0)"]
    Transport --> Test["InMemoryGmailTransport (Deterministic pytest)"]
```

## Full 29-Operation Coverage Matrix (7/7 `pytest` Verified)

| Group | Included Operations |
|---|---|
| **Labels (4)** | `list_labels`, `create_label`, `update_label`, `delete_label` |
| **Messages & Threading (6)** | `send_message`, `get_message`, `get_thread`, `search_threads`, `reply`, `forward` |
| **Labeling & Sensitivity (6)** | `label_message`, `unlabel_message`, `apply_sensitive_message_label`, `label_thread`, `unlabel_thread`, `apply_sensitive_thread_label` |
| **Spam & Trash (8)** | `mark_message_spam`, `unmark_message_spam`, `mark_thread_spam`, `unmark_thread_spam`, `trash_message`, `untrash_message`, `trash_thread`, `untrash_thread` |
| **Drafts & Filters (5)** | `create_draft`, `update_draft`, `list_drafts`, `create_filter`, `list_filters` |

## Quickstart & Automated Verification

```bash
pip install pytest
pytest test_gmail_tools.py -v
```

---

## Commercial Starter Kit & Fast Custom Deployment (24h Turnaround)

- **Live Portfolio & Interactive Demo:** https://huyclone123005-tech.github.io/
- **All-in-One Commercial Starter Kit ($25 USD, Agency License, 28/28 `pytest` PASSED):**  
  https://huyclone.gumroad.com/l/sixskt
- **Hire Dinh Huy for Google Workspace / OAuth 2.0 / MCP Deployment:**  
  - Freelancer: https://www.freelancer.com/u/hykalzik  
  - Direct Email / PayPal: `huyfa0952@gmail.com`  
  - EVM (Base / Polygon / Arbitrum / ETH): `0x8C2c97795aaBbf63839d5C155b2C754db46D2ff6`
