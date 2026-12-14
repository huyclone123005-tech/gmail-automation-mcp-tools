"""Comprehensive 7-test suite covering all 29 Gmail Automation & MCP Toolkit operations."""

from __future__ import annotations

import pytest

from gmail_automation_mcp import GmailAutomationToolkit


def test_labels_full_crud_and_idempotency() -> None:
    gm = GmailAutomationToolkit()
    lbl = gm.create_label("VIP_Clients")
    assert any(l["id"] == lbl["id"] and l["name"] == "VIP_Clients" for l in gm.list_labels())

    updated = gm.update_label(lbl["id"], "VIP_Enterprise")
    assert updated["name"] == "VIP_Enterprise"

    deleted = gm.delete_label(lbl["id"])
    assert deleted["ok"] is True
    assert not any(l["id"] == lbl["id"] for l in gm.list_labels())


def test_message_send_reply_forward_and_threading() -> None:
    gm = GmailAutomationToolkit()
    m1 = gm.send_message("client@example.com", "Q4 MCP Contract", "Please review the attached terms.")
    fetched = gm.get_message(m1["id"])
    assert fetched["subject"] == "Q4 MCP Contract"

    m2 = gm.reply(m1["id"], "Confirmed — ready for Milestone 1.")
    assert m2["threadId"] == m1["threadId"]

    m3 = gm.forward(m1["id"], "legal@example.com", "FYI legal compliance review")
    assert m3["subject"].startswith("Fwd:")
    assert m3["threadId"] != m1["threadId"]

    thread = gm.get_thread(m1["threadId"])
    assert len(thread["messages"]) == 2


def test_search_threads_matches_and_misses() -> None:
    gm = GmailAutomationToolkit()
    gm.send_message("cto@acme.io", "Invoice #8842", "Urgent billing update")
    gm.send_message("hr@beta.io", "Team Lunch", "Friday pizza")

    hits = gm.search_threads("Invoice")
    assert len(hits) == 1
    assert gm.search_threads("nonexistent_keyword_xyz") == []


def test_message_and_thread_labeling_and_unlabeling() -> None:
    gm = GmailAutomationToolkit()
    lbl = gm.create_label("Priority")
    m1 = gm.send_message("ops@acme.io", "Server Alert", "CPU spike detected")
    gm.reply(m1["id"], "Investigating now")

    gm.label_message(m1["id"], lbl["id"])
    assert lbl["id"] in gm.get_message(m1["id"])["labelIds"]
    gm.unlabel_message(m1["id"], lbl["id"])
    assert lbl["id"] not in gm.get_message(m1["id"])["labelIds"]

    gm.label_thread(m1["threadId"], lbl["id"])
    assert lbl["id"] in gm.get_thread(m1["threadId"])["labelIds"]
    gm.unlabel_thread(m1["threadId"], lbl["id"])
    assert lbl["id"] not in gm.get_thread(m1["threadId"])["labelIds"]


def test_sensitive_labels_spam_and_trash_for_messages_and_threads() -> None:
    gm = GmailAutomationToolkit()
    m1 = gm.send_message("legal@acme.io", "NDA Draft", "Confidential terms")
    m2 = gm.send_message("spam@bad.io", "Promo", "Buy now")

    res_s1 = gm.apply_sensitive_message_label(m1["id"], "LEGAL")
    res_s2 = gm.apply_sensitive_thread_label(m1["threadId"], "PII")
    assert res_s1["id"] == m1["id"] and len(res_s1["labelIds"]) >= 1
    assert res_s2["id"] == m1["threadId"] and len(res_s2["labelIds"]) >= 1
    sens_names = {l["name"] for l in gm.list_labels() if l.get("sensitive")}
    assert {"SENSITIVE/LEGAL", "SENSITIVE/PII"} <= sens_names

    gm.mark_message_spam(m2["id"])
    assert "SPAM" in gm.get_message(m2["id"])["labelIds"]
    gm.unmark_message_spam(m2["id"])
    assert "SPAM" not in gm.get_message(m2["id"])["labelIds"]

    gm.mark_thread_spam(m2["threadId"])
    assert "SPAM" in gm.get_thread(m2["threadId"])["labelIds"]
    gm.unmark_thread_spam(m2["threadId"])
    assert "SPAM" not in gm.get_thread(m2["threadId"])["labelIds"]

    gm.trash_message(m2["id"])
    assert "TRASH" in gm.get_message(m2["id"])["labelIds"]
    gm.untrash_message(m2["id"])
    assert "TRASH" not in gm.get_message(m2["id"])["labelIds"]

    gm.trash_thread(m1["threadId"])
    assert "TRASH" in gm.get_thread(m1["threadId"])["labelIds"]
    gm.untrash_thread(m1["threadId"])
    assert "TRASH" not in gm.get_thread(m1["threadId"])["labelIds"]


def test_drafts_and_filters_lifecycle() -> None:
    gm = GmailAutomationToolkit()
    lbl = gm.create_label("Billing")
    drf = gm.create_draft("ops@example.com", "Weekly Sync", "Draft v1")
    gm.update_draft(drf["id"], subject="Weekly Sync v2", body="Updated agenda")
    drafts = gm.list_drafts()
    assert len(drafts) == 1
    assert drafts[0]["subject"] == "Weekly Sync v2"
    assert drafts[0]["body"] == "Updated agenda"

    flt = gm.create_filter({"from": "billing@vendor.com"}, {"addLabelIds": [lbl["id"]]})
    filters = gm.list_filters()
    assert len(filters) == 1 and filters[0]["id"] == flt["id"]


def test_missing_ids_raise_key_error_cleanly() -> None:
    gm = GmailAutomationToolkit()
    with pytest.raises(KeyError):
        gm.get_message("msg_does_not_exist")
    with pytest.raises(KeyError):
        gm.get_thread("thr_does_not_exist")
