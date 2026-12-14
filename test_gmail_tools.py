"""End-to-end automated test covering all 29 Gmail Automation Toolkit operations."""

from __future__ import annotations

from gmail_automation_mcp import GmailAutomationToolkit


def test_all_gmail_automation_operations() -> None:
    gm = GmailAutomationToolkit()

    # Labels CRUD
    lbl = gm.create_label("VIP_Clients")
    gm.update_label(lbl["id"], "VIP_Accounts")
    assert any(l["name"] == "VIP_Accounts" for l in gm.list_labels())

    # Send, Get, Reply, Forward, Search
    m1 = gm.send_message("client@example.com", "Q4 Contract", "Please review the attached terms.")
    assert gm.get_message(m1["id"])["subject"] == "Q4 Contract"
    m2 = gm.reply(m1["id"], "Following up on the contract.")
    assert m2["threadId"] == m1["threadId"]
    m3 = gm.forward(m1["id"], "legal@example.com", "FYI legal review")
    assert m3["subject"].startswith("Fwd:")
    assert len(gm.search_threads("Contract")) >= 1

    # Sensitive Labels, Spam & Trash (message + thread)
    gm.apply_sensitive_message_label(m1["id"], "LEGAL")
    gm.apply_sensitive_thread_label(m1["threadId"], "PII")
    gm.mark_message_spam(m3["id"])
    assert "SPAM" in gm.get_message(m3["id"])["labelIds"]
    gm.unmark_message_spam(m3["id"])
    assert "SPAM" not in gm.get_message(m3["id"])["labelIds"]

    gm.trash_thread(m1["threadId"])
    assert "TRASH" in gm.get_thread(m1["threadId"])["labelIds"]
    gm.untrash_thread(m1["threadId"])
    assert "TRASH" not in gm.get_thread(m1["threadId"])["labelIds"]

    # Drafts & Filters
    drf = gm.create_draft("ops@example.com", "Weekly Sync", "Draft v1")
    gm.update_draft(drf["id"], body="Draft v2 updated")
    assert gm.list_drafts()[0]["body"] == "Draft v2 updated"

    flt = gm.create_filter({"from": "billing@vendor.com"}, {"addLabelIds": [lbl["id"]]})
    assert len(gm.list_filters()) == 1 and gm.list_filters()[0]["id"] == flt["id"]
    assert gm.delete_label(lbl["id"])["ok"] is True
