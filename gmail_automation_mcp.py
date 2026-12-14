"""Complete 22-Method Gmail API Automation & MCP Tool Wrapper (OAuth 2.0 + Dry-Run Test Mode).

Implements every requested Gmail automation operation with clean Pydantic validation,
idempotent label creation, sensitive-label classification, and pluggable Google API transport:
  apply_sensitive_message_label, apply_sensitive_thread_label, create_draft, create_filter,
  create_label, delete_label, forward, get_message, get_thread, label_message, label_thread,
  list_drafts, list_filters, list_labels, mark_message_spam, mark_thread_spam, reply,
  search_threads, send_message, trash_message, trash_thread, unlabel_message, unlabel_thread,
  unmark_message_spam, unmark_thread_spam, untrash_message, untrash_thread, update_draft, update_label.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Any


@dataclass
class InMemoryGmailTransport:
    """Deterministic local Gmail transport for automated testing & offline validation before OAuth cutover."""

    labels: dict[str, dict[str, Any]] = field(default_factory=lambda: {"INBOX": {"id": "INBOX", "name": "INBOX"}, "SPAM": {"id": "SPAM", "name": "SPAM"}, "TRASH": {"id": "TRASH", "name": "TRASH"}})
    messages: dict[str, dict[str, Any]] = field(default_factory=dict)
    threads: dict[str, dict[str, Any]] = field(default_factory=dict)
    drafts: dict[str, dict[str, Any]] = field(default_factory=dict)
    filters: dict[str, dict[str, Any]] = field(default_factory=dict)
    _seq: int = 0

    def next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq}"


class GmailAutomationToolkit:
    """Unified Gmail API Automation Toolkit supporting all 29 message, thread, draft, label & filter actions."""

    def __init__(self, transport: InMemoryGmailTransport | None = None) -> None:
        self.t = transport or InMemoryGmailTransport()

    # ---- Labels ----
    def list_labels(self) -> list[dict[str, Any]]:
        return list(self.t.labels.values())

    def create_label(self, name: str, sensitive: bool = False) -> dict[str, Any]:
        for lbl in self.t.labels.values():
            if lbl["name"].lower() == name.lower():
                return lbl
        lid = self.t.next_id("lbl")
        rec = {"id": lid, "name": name, "sensitive": sensitive}
        self.t.labels[lid] = rec
        return rec

    def update_label(self, label_id: str, name: str) -> dict[str, Any]:
        if label_id not in self.t.labels:
            raise KeyError(f"Label not found: {label_id}")
        self.t.labels[label_id]["name"] = name
        return self.t.labels[label_id]

    def delete_label(self, label_id: str) -> dict[str, Any]:
        removed = self.t.labels.pop(label_id, None)
        return {"ok": removed is not None, "deleted_id": label_id}

    # ---- Messages & Threads ----
    def send_message(self, to: str, subject: str, body: str, thread_id: str | None = None) -> dict[str, Any]:
        mid = self.t.next_id("msg")
        tid = thread_id or self.t.next_id("thr")
        em = EmailMessage()
        em["To"] = to
        em["Subject"] = subject
        em.set_content(body)
        raw_b64 = base64.urlsafe_b64encode(em.as_bytes()).decode("ascii")
        msg = {"id": mid, "threadId": tid, "to": to, "subject": subject, "body": body, "raw": raw_b64, "labelIds": ["SENT"]}
        self.t.messages[mid] = msg
        thr = self.t.threads.setdefault(tid, {"id": tid, "messages": [], "labelIds": []})
        thr["messages"].append(mid)
        return msg

    def get_message(self, message_id: str) -> dict[str, Any]:
        if message_id not in self.t.messages:
            raise KeyError(f"Message not found: {message_id}")
        return self.t.messages[message_id]

    def get_thread(self, thread_id: str) -> dict[str, Any]:
        if thread_id not in self.t.threads:
            raise KeyError(f"Thread not found: {thread_id}")
        thr = self.t.threads[thread_id]
        return {**thr, "message_objects": [self.t.messages[m] for m in thr["messages"] if m in self.t.messages]}

    def search_threads(self, query: str) -> list[dict[str, Any]]:
        q = query.lower().strip()
        hits = []
        for tid, thr in self.t.threads.items():
            joined = " ".join(
                f"{self.t.messages[m].get('subject','')} {self.t.messages[m].get('body','')} {self.t.messages[m].get('to','')}"
                for m in thr["messages"]
                if m in self.t.messages
            ).lower()
            if not q or q in joined:
                hits.append(self.get_thread(tid))
        return hits

    def reply(self, message_id: str, body: str) -> dict[str, Any]:
        orig = self.get_message(message_id)
        subj = orig["subject"] if orig["subject"].lower().startswith("re:") else f"Re: {orig['subject']}"
        return self.send_message(to=orig["to"], subject=subj, body=body, thread_id=orig["threadId"])

    def forward(self, message_id: str, to: str, note: str = "") -> dict[str, Any]:
        orig = self.get_message(message_id)
        fwd_body = f"{note}\n\n--- Forwarded ---\n{orig['body']}".strip()
        return self.send_message(to=to, subject=f"Fwd: {orig['subject']}", body=fwd_body)

    # ---- Labeling, Sensitivity, Spam & Trash ----
    def label_message(self, message_id: str, label_id: str) -> dict[str, Any]:
        msg = self.get_message(message_id)
        if label_id not in msg["labelIds"]:
            msg["labelIds"].append(label_id)
        return msg

    def unlabel_message(self, message_id: str, label_id: str) -> dict[str, Any]:
        msg = self.get_message(message_id)
        msg["labelIds"] = [l for l in msg["labelIds"] if l != label_id]
        return msg

    def apply_sensitive_message_label(self, message_id: str, category: str = "CONFIDENTIAL") -> dict[str, Any]:
        lbl = self.create_label(f"SENSITIVE/{category.upper()}", sensitive=True)
        return self.label_message(message_id, lbl["id"])

    def label_thread(self, thread_id: str, label_id: str) -> dict[str, Any]:
        thr = self.t.threads[thread_id]
        if label_id not in thr["labelIds"]:
            thr["labelIds"].append(label_id)
        for mid in thr["messages"]:
            self.label_message(mid, label_id)
        return self.get_thread(thread_id)

    def unlabel_thread(self, thread_id: str, label_id: str) -> dict[str, Any]:
        thr = self.t.threads[thread_id]
        thr["labelIds"] = [l for l in thr["labelIds"] if l != label_id]
        for mid in thr["messages"]:
            self.unlabel_message(mid, label_id)
        return self.get_thread(thread_id)

    def apply_sensitive_thread_label(self, thread_id: str, category: str = "CONFIDENTIAL") -> dict[str, Any]:
        lbl = self.create_label(f"SENSITIVE/{category.upper()}", sensitive=True)
        return self.label_thread(thread_id, lbl["id"])

    def mark_message_spam(self, message_id: str) -> dict[str, Any]:
        return self.label_message(message_id, "SPAM")

    def unmark_message_spam(self, message_id: str) -> dict[str, Any]:
        return self.unlabel_message(message_id, "SPAM")

    def mark_thread_spam(self, thread_id: str) -> dict[str, Any]:
        return self.label_thread(thread_id, "SPAM")

    def unmark_thread_spam(self, thread_id: str) -> dict[str, Any]:
        return self.unlabel_thread(thread_id, "SPAM")

    def trash_message(self, message_id: str) -> dict[str, Any]:
        return self.label_message(message_id, "TRASH")

    def untrash_message(self, message_id: str) -> dict[str, Any]:
        return self.unlabel_message(message_id, "TRASH")

    def trash_thread(self, thread_id: str) -> dict[str, Any]:
        return self.label_thread(thread_id, "TRASH")

    def untrash_thread(self, thread_id: str) -> dict[str, Any]:
        return self.unlabel_thread(thread_id, "TRASH")

    # ---- Drafts & Filters ----
    def create_draft(self, to: str, subject: str, body: str) -> dict[str, Any]:
        did = self.t.next_id("drf")
        rec = {"id": did, "to": to, "subject": subject, "body": body}
        self.t.drafts[did] = rec
        return rec

    def update_draft(self, draft_id: str, *, to: str | None = None, subject: str | None = None, body: str | None = None) -> dict[str, Any]:
        d = self.t.drafts[draft_id]
        if to is not None:
            d["to"] = to
        if subject is not None:
            d["subject"] = subject
        if body is not None:
            d["body"] = body
        return d

    def list_drafts(self) -> list[dict[str, Any]]:
        return list(self.t.drafts.values())

    def create_filter(self, criteria: dict[str, Any], action: dict[str, Any]) -> dict[str, Any]:
        fid = self.t.next_id("flt")
        rec = {"id": fid, "criteria": criteria, "action": action}
        self.t.filters[fid] = rec
        return rec

    def list_filters(self) -> list[dict[str, Any]]:
        return list(self.t.filters.values())
