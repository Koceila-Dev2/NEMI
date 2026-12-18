"""No external calls. Use the same approve and transition functions as the dashboard."""

import hashlib
import hmac
import json
import os
import time
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from dsr import decisions, slack_review
from dsr.models import DeletionRequest, SlackReview, Status
from organizations.models import Membership, Organization


@override_settings(N8N_SERVICE_TOKEN="fixture")
class TestSlackReview(TransactionTestCase):
    def setUp(self):
        org = Organization.objects.create(name="Demo", slug="demo-shop")
        self.user = get_user_model().objects.create_user(username="officer")
        self.member = Membership.objects.create(user=self.user, organization=org, role="dpo")
        self.row = DeletionRequest.objects.create(
            organization=org,
            channel="email",
            external_id="xyz",
            received_at=timezone.now(),
            sender_email="sensitive@example.org",
            raw_text="secret message",
            status=Status.PENDING_VALIDATION,
            ai_type="erasure",
            ai_confidence=0.96,
            occurrences=[{"system": "supabase", "object": "customers", "found": 1, "error": None}],
        )
        self.pk = self.row.pk
        env = {
            "ORG": "demo-shop",
            "DPO_ID": str(self.user.pk),
            "USER": "UTEST",
            "TEAM": "T1",
            "APP": "A1",
            "ORIGIN": "https://demo.example.org",
            "SIGNING_SECRET": "test",
            "BOT_TOKEN": "fixture",
        }
        self.enterContext(patch.dict(os.environ, {"NEMI_SLACK_" + k: v for k, v in env.items()}))
        self.config = slack_review.config()
        self.api = self.enterContext(
            patch("dsr.slack_review.slack", return_value={"channel": "D1", "ts": "123.45"})
        )
        self.execute = self.enterContext(patch("dsr.webhooks.execute_deletion"))
        self.path = f"/api/internal/requests/{self.pk}/slack/"
        self.assertEqual(self.client.post(self.path).status_code, 401)
        for _ in range(2):
            self.assertEqual(
                self.client.post(self.path, HTTP_AUTHORIZATION="Bearer fixture").status_code, 200
            )
        self.sync()

    def sync(self):
        slack_review.sync(self.pk, self.config)

    def press(self, user="UTEST", team="T1", ts="123.45", key=b"test", age=0):
        payload = {
            "type": "block_actions",
            "actions": [
                {"type": "button", "action_id": slack_review.ACTION, "value": str(self.pk)}
            ],
            "team": {"id": team},
            "user": {"id": user},
            "channel": {"id": "D1"},
            "api_app_id": "A1",
            "container": {"message_ts": ts},
        }
        body = urlencode({"payload": json.dumps(payload)})
        stamp = str(int(time.time()) - age)
        sig = hmac.new(key, f"v0:{stamp}:{body}".encode(), hashlib.sha256).hexdigest()
        return self.client.post(
            "/slack/actions/",
            body,
            content_type="application/x-www-form-urlencoded",
            HTTP_X_SLACK_SIGNATURE="v0=" + sig,
            HTTP_X_SLACK_REQUEST_TIMESTAMP=stamp,
        ).status_code

    def assert_completed(self):
        self.row.refresh_from_db()
        self.assertEqual(self.row.status, Status.APPROVED)
        self.assertEqual(self.row.decided_by_id, self.user.pk)
        self.execute.assert_called_once()
        method, payload, _ = self.api.call_args.args
        self.assertEqual(
            (method, payload["ts"], len(payload["blocks"])), ("chat.update", "123.45", 1)
        )
        self.assertNotIn("sensitive", json.dumps(payload))
        self.assertNotIn("secret message", json.dumps(payload))

    def test_slack_first(self):
        self.assertEqual(self.api.call_count, 1)
        self.assertIn("confirm", self.api.call_args.args[1]["blocks"][1]["elements"][0])
        self.assertEqual(self.press(), 200)
        self.assertEqual(self.press(), 200)
        self.sync()
        self.assertFalse(decisions.approve(self.row, self.user).changed)
        self.assertEqual(self.press(), 200)
        self.sync()
        self.assert_completed()
        self.assertIsNotNone(SlackReview.objects.get(pk=self.pk).approved_at)

    def test_site_first(self):
        self.press()
        decisions.approve(self.row, self.user)
        self.sync()
        self.assert_completed()
        self.assertIsNone(SlackReview.objects.get(pk=self.pk).approved_at)

    def test_untrusted_or_expired(self):
        for kwargs in (
            {"user": "UOTHER"},
            {"team": "T2"},
            {"ts": "99.99"},
            {"age": 400},
            {"key": b"invalid"},
        ):
            self.assertEqual(self.press(**kwargs), 403)
        self.press()
        SlackReview.objects.update(queued_at=timezone.now() - timedelta(minutes=2))
        self.sync()
        self.execute.assert_not_called()

    def test_revoked_after_click(self):
        self.press()
        self.member.delete()
        self.sync()
        self.execute.assert_not_called()
        self.assertEqual(self.press(), 403)

    def test_review_only(self):
        self.row.status = Status.NEEDS_REVIEW
        self.row.save()
        self.sync()
        self.assertEqual(len(self.api.call_args.args[1]["blocks"]), 1)
        self.press()
        self.sync()
        self.execute.assert_not_called()

    def test_retry_after_slack_outage(self):
        decisions.approve(self.row, self.user)
        self.api.side_effect = OSError()
        with self.assertRaises(OSError):
            self.sync()
        self.api.side_effect = None
        self.sync()
        self.assert_completed()

    def test_refusal_removes_actions(self):
        with patch("dsr.webhooks.send_refusal"):
            decisions.reject(self.row, self.user, "test")
        self.sync()
        self.press()
        self.sync()
        self.assertEqual(len(self.api.call_args.args[1]["blocks"]), 1)
        self.execute.assert_not_called()

    def test_address_mismatch_requires_human_review_even_after_confirmation(self):
        self.row.ai_reason = "Different address: ownership check required"
        self.row.ai_confidence = 0
        self.row.status = Status.NEEDS_REVIEW
        self.row.save()
        self.sync()
        payload = self.api.call_args.args[1]
        self.assertIn("Human review required", payload["text"])
        self.assertIn("sender", payload["blocks"][0]["text"]["text"])
        self.assertNotIn("Approve erasure", json.dumps(payload))
        decisions.confirm(self.row, self.user)
        self.row.refresh_from_db()
        self.assertFalse(slack_review.eligible(self.row))
        self.press()
        self.sync()
        self.execute.assert_not_called()
        self.assertIn("Human review required", self.api.call_args.args[1]["text"])

    def test_card_keeps_private_content_out_of_slack(self):
        self.row.ai_reason = self.row.ai_summary = "secret message <@U123>"
        self.row.first_name = "PrivateName"
        self.row.decision_reason = "sensitive"
        for state in Status:
            self.row.status = state
            payload = slack_review.message(self.row, self.config)
            rendered = json.dumps(payload)
            for value in ("secret message", "PrivateName", "sensitive", "<@U123>", "@example"):
                self.assertNotIn(value, rendered)
            self.assertIn(f"/requests/{self.pk}/", rendered)
            self.assertEqual("Approve erasure" in rendered, state == Status.PENDING_VALIDATION)

    def test_only_eligible_requests_have_a_decision_button(self):
        self.assertIn("1 matching record", self.api.call_args.args[1]["text"])
        self.row.status = Status.NEEDS_REVIEW
        self.row.ai_injection_suspected = True
        payload = slack_review.message(self.row, self.config)
        self.assertIn("instructions", payload["text"])
        self.assertEqual(len(payload["blocks"]), 1)

    def test_address_guard_remains_effective_if_confidence_changes(self):
        self.row.ai_reason = "Different address: ownership check required"
        self.assertFalse(slack_review.eligible(self.row))
        payload = slack_review.message(self.row, self.config)
        self.assertNotIn("Approve erasure", json.dumps(payload))
        self.assertIn("Address mismatch", payload["text"])
