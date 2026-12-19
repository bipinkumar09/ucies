"""
Automated reminders for legal execution items.
"""

import json
import smtplib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

from .models import LegalExecutionItem, _to_utc
from .service import LegalTrackingService, get_legal_tracking_service


@dataclass
class ReminderConfig:
    """Configuration for reminder scheduler."""

    # Email settings
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    from_email: str = "legal-tracking@ucies.io"
    from_name: str = "UCIES Legal Tracking"

    # Reminder timing (days before due date)
    reminder_intervals: list[int] = None  # e.g., [30, 14, 7, 3, 1, 0]
    overdue_reminder_intervals: list[int] = None  # e.g., [1, 7, 30]

    # Recipients
    default_recipients: list[str] = None  # Default email recipients
    owner_recipients: dict[str, list[str]] = None  # Per-owner recipients

    # Slack/webhook (optional)
    slack_webhook_url: str = ""
    teams_webhook_url: str = ""

    # Storage
    reminders_sent_path: Path = Path("./data/legal/reminders_sent.json")

    def __post_init__(self):
        if self.reminder_intervals is None:
            self.reminder_intervals = [30, 14, 7, 3, 1, 0]
        if self.overdue_reminder_intervals is None:
            self.overdue_reminder_intervals = [1, 7, 30]
        if self.default_recipients is None:
            self.default_recipients = []
        if self.owner_recipients is None:
            self.owner_recipients = {}


class ReminderScheduler:
    """
    Schedules and sends reminders for legal execution items.

    Can run as a standalone service or be called periodically (cron, scheduler).
    """

    def __init__(
        self,
        config: ReminderConfig | None = None,
        legal_service: LegalTrackingService | None = None,
    ):
        self.config = config or ReminderConfig()
        self.legal_service = legal_service or get_legal_tracking_service()
        self.config.reminders_sent_path.parent.mkdir(parents=True, exist_ok=True)

        # Load sent reminders tracking
        self._sent_reminders: dict[str, dict[str, Any]] = {}
        self._load_sent_reminders()

    def _load_sent_reminders(self) -> None:
        """Load record of sent reminders."""
        if self.config.reminders_sent_path.exists():
            with Path(self.config.reminders_sent_path).open() as f:
                self._sent_reminders = json.load(f)

    def _save_sent_reminders(self) -> None:
        """Save record of sent reminders."""
        with Path(self.config.reminders_sent_path).open("w") as f:
            json.dump(self._sent_reminders, f, indent=2, default=str)

    def _get_reminder_key(self, item_id: str, reminder_type: str, days_offset: int) -> str:
        """Generate unique key for a reminder."""
        return f"{item_id}:{reminder_type}:{days_offset}"

    def _has_been_sent(self, item_id: str, reminder_type: str, days_offset: int) -> bool:
        """Check if reminder was already sent."""
        key = self._get_reminder_key(item_id, reminder_type, days_offset)
        return key in self._sent_reminders

    def _mark_sent(self, item_id: str, reminder_type: str, days_offset: int) -> None:
        """Mark reminder as sent."""
        key = self._get_reminder_key(item_id, reminder_type, days_offset)
        self._sent_reminders[key] = {
            "sent_at": datetime.now(UTC).isoformat(),
            "item_id": item_id,
            "reminder_type": reminder_type,
            "days_offset": days_offset,
        }
        self._save_sent_reminders()

    def _get_recipients(self, item: LegalExecutionItem) -> list[str]:
        """Get email recipients for an item."""
        recipients = set(self.config.default_recipients)

        # Add owner-specific recipients
        if item.owner in self.config.owner_recipients:
            recipients.update(self.config.owner_recipients[item.owner])

        # Add assignee if email-like
        if "@" in item.assignee:
            recipients.add(item.assignee)

        # Add attorney email
        if item.attorney.email:
            recipients.add(item.attorney.email)

        return list(recipients)

    def _send_email(
        self,
        to_emails: list[str],
        subject: str,
        body_html: str,
        body_text: str,
    ) -> bool:
        """Send email via SMTP."""
        if not to_emails or not self.config.smtp_username:
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{self.config.from_name} <{self.config.from_email}>"
            msg["To"] = ", ".join(to_emails)

            msg.attach(MIMEText(body_text, "plain"))
            msg.attach(MIMEText(body_html, "html"))

            with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port) as server:
                if self.config.smtp_use_tls:
                    server.starttls()
                server.login(self.config.smtp_username, self.config.smtp_password)
                server.send_message(msg)

            return True
        except Exception as e:
            return False

    def _send_webhook(self, webhook_url: str, payload: dict[str, Any]) -> bool:
        """Send webhook notification (Slack/Teams)."""
        if not webhook_url:
            return False

        try:
            import urllib.request

            req = urllib.request.Request(
                webhook_url,
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req) as response:
                return response.status == 200
        except Exception as e:
            return False

    def _build_reminder_email(
        self,
        item: LegalExecutionItem,
        reminder_type: str,
        days_offset: int,
    ) -> tuple[str, str, str]:
        """Build email subject, HTML body, and text body for reminder."""

        if reminder_type == "upcoming":
            if days_offset == 0:
                subject = f"⚠️ DUE TODAY: {item.title}"
                urgency = "DUE TODAY"
            else:
                subject = f"⏰ {days_offset} Days Until Deadline: {item.title}"
                urgency = f"{days_offset} DAYS REMAINING"
        elif reminder_type == "overdue":
            days_overdue = abs(days_offset)
            subject = f"🚨 OVERDUE ({days_overdue} days): {item.title}"
            urgency = f"OVERDUE BY {days_overdue} DAYS"
        else:
            subject = f"Legal Item Update: {item.title}"
            urgency = "UPDATE"

        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="background: {"#dc3545" if reminder_type == "overdue" else "#ffc107" if days_offset <= 3 else "#17a2b8"}; color: white; padding: 15px; border-radius: 5px 5px 0 0;">
                    <h2 style="margin: 0;">{urgency}</h2>
                </div>
                <div style="border: 1px solid #ddd; border-top: none; padding: 20px; border-radius: 0 0 5px 5px;">
                    <h3>{item.title}</h3>
                    <p><strong>Type:</strong> {item.execution_type.value.replace("_", " ").title()}</p>
                    <p><strong>Status:</strong> {item.status.value.replace("_", " ").title()}</p>
                    <p><strong>Priority:</strong> {item.priority.value.title()}</p>
                    <p><strong>Owner:</strong> {item.owner}</p>
                    <p><strong>Assignee:</strong> {item.assignee}</p>
                    <p><strong>Next Action:</strong> {item.next_action_description or "None specified"}</p>
                    <p><strong>Due Date:</strong> {item.next_action_date.strftime("%Y-%m-%d") if item.next_action_date else "Not set"}</p>
                    {f"<p><strong>Attorney:</strong> {item.attorney.attorney_name} ({item.attorney.firm_name})</p>" if item.attorney.attorney_name else ""}
                    {f"<p><strong>Filing Target:</strong> {item.target_filing_date.strftime('%Y-%m-%d') if item.target_filing_date else 'Not set'}</p>" if item.target_filing_date else ""}
                    <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                    <p style="color: #666; font-size: 12px;">
                        Item ID: {item.item_id}<br>
                        This is an automated reminder from UCIES Legal Tracking.
                    </p>
                </div>
            </div>
        </body>
        </html>
        """

        text = f"""
{urgency}: {item.title}

Type: {item.execution_type.value.replace("_", " ").title()}
Status: {item.status.value.replace("_", " ").title()}
Priority: {item.priority.value.title()}
Owner: {item.owner}
Assignee: {item.assignee}
Next Action: {item.next_action_description or "None specified"}
Due Date: {item.next_action_date.strftime("%Y-%m-%d") if item.next_action_date else "Not set"}
{f"Attorney: {item.attorney.attorney_name} ({item.attorney.firm_name})" if item.attorney.attorney_name else ""}
{f"Filing Target: {item.target_filing_date.strftime('%Y-%m-%d')}" if item.target_filing_date else ""}

Item ID: {item.item_id}
This is an automated reminder from UCIES Legal Tracking.
        """

        return subject, html, text

    def check_and_send_reminders(self) -> dict[str, Any]:
        """
        Check all items and send due reminders.

        Returns summary of reminders sent.
        """
        results = {
            "checked": 0,
            "upcoming_sent": 0,
            "overdue_sent": 0,
            "errors": 0,
            "details": [],
        }

        items = self.legal_service.list_items(include_completed=False)
        now = datetime.now(UTC)

        for item in items:
            results["checked"] += 1

            if not item.next_action_date:
                continue

            days_until = (_to_utc(item.next_action_date) - now).days

            # Upcoming reminders
            for interval in self.config.reminder_intervals:
                if days_until == interval:
                    if not self._has_been_sent(item.item_id, "upcoming", interval):
                        success = self._send_item_reminder(item, "upcoming", interval)
                        if success:
                            results["upcoming_sent"] += 1
                            results["details"].append(
                                {
                                    "item_id": item.item_id,
                                    "title": item.title,
                                    "type": "upcoming",
                                    "days": interval,
                                }
                            )
                        else:
                            results["errors"] += 1

            # Overdue reminders
            if days_until < 0:
                days_overdue = abs(days_until)
                for interval in self.config.overdue_reminder_intervals:
                    if days_overdue == interval:
                        if not self._has_been_sent(item.item_id, "overdue", -interval):
                            success = self._send_item_reminder(item, "overdue", -interval)
                            if success:
                                results["overdue_sent"] += 1
                                results["details"].append(
                                    {
                                        "item_id": item.item_id,
                                        "title": item.title,
                                        "type": "overdue",
                                        "days_overdue": days_overdue,
                                    }
                                )
                            else:
                                results["errors"] += 1

        return results

    def _send_item_reminder(
        self,
        item: LegalExecutionItem,
        reminder_type: str,
        days_offset: int,
    ) -> bool:
        """Send reminder for a specific item."""
        recipients = self._get_recipients(item)
        if not recipients:
            return False

        subject, html_body, text_body = self._build_reminder_email(item, reminder_type, days_offset)

        # Send email
        email_sent = self._send_email(recipients, subject, html_body, text_body)

        # Send webhook if configured
        webhook_payload = {
            "item_id": item.item_id,
            "title": item.title,
            "type": item.execution_type.value,
            "status": item.status.value,
            "reminder_type": reminder_type,
            "days_offset": days_offset,
            "next_action": item.next_action_description,
            "due_date": item.next_action_date.isoformat() if item.next_action_date else None,
            "owner": item.owner,
            "assignee": item.assignee,
            "url": f"https://github.com/echelonx-ventures/ucies/issues?q=legal-{item.item_id}",
        }
        slack_sent = self._send_webhook(self.config.slack_webhook_url, webhook_payload)
        teams_sent = self._send_webhook(self.config.teams_webhook_url, webhook_payload)

        if email_sent or slack_sent or teams_sent:
            self._mark_sent(item.item_id, reminder_type, days_offset)
            return True

        return False

    def send_manual_reminder(
        self,
        item_id: str,
        custom_message: str = "",
        recipients: list[str] | None = None,
    ) -> bool:
        """Send a manual reminder for an item."""
        item = self.legal_service.get_item(item_id)
        if not item:
            return False

        to_emails = recipients or self._get_recipients(item)
        if not to_emails:
            return False

        subject = f"Manual Reminder: {item.title}"
        html_body = f"""
        <html><body>
        <h3>Manual Reminder: {item.title}</h3>
        <p>{custom_message}</p>
        <hr>
        <p><strong>Item:</strong> {item.title} ({item.execution_type.value})</p>
        <p><strong>Status:</strong> {item.status.value}</p>
        <p><strong>Next Action:</strong> {item.next_action_description or "None"}</p>
        <p><strong>Due:</strong> {item.next_action_date.strftime("%Y-%m-%d") if item.next_action_date else "Not set"}</p>
        </body></html>
        """
        text_body = f"Manual Reminder: {item.title}\n\n{custom_message}\n\nItem: {item.title}\nStatus: {item.status.value}\nNext Action: {item.next_action_description or 'None'}\nDue: {item.next_action_date.strftime('%Y-%m-%d') if item.next_action_date else 'Not set'}"

        return self._send_email(to_emails, subject, html_body, text_body)

    def get_reminder_schedule(self) -> list[dict[str, Any]]:
        """Get upcoming reminder schedule for all items."""
        schedule = []
        items = self.legal_service.list_items(include_completed=False)
        now = datetime.now(UTC)

        for item in items:
            if not item.next_action_date:
                continue

            days_until = (_to_utc(item.next_action_date) - now).days

            # Upcoming
            for interval in self.config.reminder_intervals:
                if days_until >= interval:
                    schedule.append(
                        {
                            "item_id": item.item_id,
                            "title": item.title,
                            "type": "upcoming",
                            "reminder_date": (item.next_action_date - timedelta(days=interval))
                            .date()
                            .isoformat(),
                            "days_before": interval,
                            "due_date": item.next_action_date.date().isoformat(),
                            "already_sent": self._has_been_sent(item.item_id, "upcoming", interval),
                        }
                    )

            # Overdue
            if days_until < 0:
                days_overdue = abs(days_until)
                for interval in self.config.overdue_reminder_intervals:
                    if days_overdue >= interval:
                        reminder_date = item.next_action_date + timedelta(days=interval)
                        schedule.append(
                            {
                                "item_id": item.item_id,
                                "title": item.title,
                                "type": "overdue",
                                "reminder_date": reminder_date.date().isoformat(),
                                "days_overdue": interval,
                                "due_date": item.next_action_date.date().isoformat(),
                                "already_sent": self._has_been_sent(
                                    item.item_id, "overdue", -interval
                                ),
                            }
                        )

        schedule.sort(key=lambda x: x["reminder_date"])
        return schedule


# Global scheduler instance
_reminder_scheduler: ReminderScheduler | None = None


def get_reminder_scheduler() -> ReminderScheduler:
    """Get or create global reminder scheduler instance."""
    global _reminder_scheduler
    if _reminder_scheduler is None:
        _reminder_scheduler = ReminderScheduler()
    return _reminder_scheduler
