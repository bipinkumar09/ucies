"""
Legal execution tracking service for UCIES Ω∞.

Manages legal items, persists to storage, integrates with MEM-D audit trail.
"""

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from .models import (
    DEFAULT_LEGAL_ITEMS,
    AttorneyInfo,
    DatetimeEncoder,
    FilingInfo,
    LegalExecutionItem,
    LegalExecutionPriority,
    LegalExecutionStatus,
    LegalExecutionType,
    _to_utc,
)


@dataclass
class LegalTrackingConfig:
    """Configuration for legal tracking service."""

    storage_path: Path = Path("./data/legal")
    auto_create_defaults: bool = True


class LegalTrackingService:
    """
    Service for managing legal execution items.

    Integrates with UCIES MEM-D for audit trail of status changes.
    """

    def __init__(self, config: LegalTrackingConfig | None = None):
        self.config = config or LegalTrackingConfig()
        self.config.storage_path.mkdir(parents=True, exist_ok=True)

        self._items: dict[str, LegalExecutionItem] = {}
        self._load_data()

        if self.config.auto_create_defaults and not self._items:
            self._create_defaults()

    def _load_data(self) -> None:
        """Load existing legal items from storage."""
        items_dir = self.config.storage_path / "items"
        if items_dir.exists():
            for file in items_dir.glob("*.json"):
                with Path(file).open() as f:
                    data = json.load(f)
                    item = self._deserialize_item(data)
                    self._items[item.item_id] = item

    def _save_item(self, item: LegalExecutionItem) -> None:
        """Save legal item to storage."""
        items_dir = self.config.storage_path / "items"
        items_dir.mkdir(parents=True, exist_ok=True)

        file_path = items_dir / f"{item.item_id}.json"
        with Path(file_path).open("w") as f:
            json.dump(asdict(item), f, cls=DatetimeEncoder, indent=2)

        self._items[item.item_id] = item

        # Also store status change in MEM-D for audit trail
        self._store_status_in_mem_d(item)

    def _store_status_in_mem_d(self, item: LegalExecutionItem) -> None:
        """Store legal item status change in MEM-D (Decision Memory) for audit trail."""
        try:
            from ucies.interface import recommendation_create
            from ucies.models import AuthorityLevel, CallerIdentity

            caller = CallerIdentity(
                identity=f"legal-tracking-{item.owner}",
                authority=AuthorityLevel.A4,
                interface="legal-tracking",
            )

            recommendation_create(
                caller=caller,
                title=f"Legal Execution: {item.title}",
                description=f"{item.execution_type.value}: {item.description}\nStatus: {item.status.value}\nNext Action: {item.next_action_description or 'None'} (Due: {item.next_action_date.isoformat() if item.next_action_date else 'N/A'})",
                rationale=f"Tracking legal execution item {item.item_id} for UCIES Ω∞ IP protection",
                metadata={
                    "type": "legal_execution",
                    "item_id": item.item_id,
                    "execution_type": item.execution_type.value,
                    "status": item.status.value,
                    "priority": item.priority.value,
                    "owner": item.owner,
                    "assignee": item.assignee,
                    "target_filing_date": item.target_filing_date.isoformat()
                    if item.target_filing_date
                    else None,
                    "actual_filing_date": item.actual_filing_date.isoformat()
                    if item.actual_filing_date
                    else None,
                },
            )
        except ImportError:
            pass
        except Exception as e:
            print(f"Warning: Failed to store legal item in MEM-D: {e}")

    def _deserialize_item(self, data: dict[str, Any]) -> LegalExecutionItem:
        """Deserialize LegalExecutionItem with proper datetime/enum parsing."""
        # Parse datetime fields
        datetime_fields = [
            "created_at",
            "updated_at",
            "target_filing_date",
            "actual_filing_date",
            "estimated_completion",
            "actual_completion",
            "next_action_date",
            "response_deadline",
            "budget_approval_date",
        ]
        for field_name in datetime_fields:
            if data.get(field_name) and isinstance(data[field_name], str):
                data[field_name] = _to_utc(datetime.fromisoformat(data[field_name]))

        # Parse invoice dates
        if "invoices" in data:
            for invoice in data["invoices"]:
                if "date" in invoice and isinstance(invoice["date"], str):
                    invoice["date"] = datetime.fromisoformat(invoice["date"])

        # Parse enums
        if "execution_type" in data:
            data["execution_type"] = LegalExecutionType(data["execution_type"])
        if "status" in data:
            data["status"] = LegalExecutionStatus(data["status"])
        if "priority" in data:
            data["priority"] = LegalExecutionPriority(data["priority"])

        # Parse nested objects
        if "attorney" in data and isinstance(data["attorney"], dict):
            attorney_data = data["attorney"]
            if attorney_data.get("engagement_letter_date"):
                if isinstance(attorney_data["engagement_letter_date"], str):
                    attorney_data["engagement_letter_date"] = datetime.fromisoformat(
                        attorney_data["engagement_letter_date"]
                    )
            data["attorney"] = AttorneyInfo(**attorney_data)

        if "filing" in data and isinstance(data["filing"], dict):
            filing_data = data["filing"]
            for field_name in ["filing_date", "publication_date", "grant_date"]:
                if filing_data.get(field_name):
                    if isinstance(filing_data[field_name], str):
                        filing_data[field_name] = datetime.fromisoformat(filing_data[field_name])
            if "maintenance_fees_due" in filing_data:
                filing_data["maintenance_fees_due"] = [
                    datetime.fromisoformat(d) if isinstance(d, str) else d
                    for d in filing_data["maintenance_fees_due"]
                ]
            data["filing"] = FilingInfo(**filing_data)

        return LegalExecutionItem(**data)

    def _create_defaults(self) -> None:
        """Create default legal execution items for UCIES Ω∞."""
        for item in DEFAULT_LEGAL_ITEMS:
            self._items[item.item_id] = item
            self._save_item(item)

    # =========================================================================
    # CRUD Operations
    # =========================================================================

    def create_item(
        self,
        execution_type: LegalExecutionType,
        title: str,
        description: str,
        priority: LegalExecutionPriority = LegalExecutionPriority.MEDIUM,
        owner: str = "",
        assignee: str = "",
        target_filing_date: datetime | None = None,
        estimated_cost: float = 0.0,
        tags: list[str] | None = None,
        created_by: str = "system",
    ) -> LegalExecutionItem:
        """Create a new legal execution item."""
        item = LegalExecutionItem(
            execution_type=execution_type,
            title=title,
            description=description,
            priority=priority,
            owner=owner,
            assignee=assignee,
            target_filing_date=target_filing_date,
            estimated_cost=estimated_cost,
            tags=tags or [],
            created_by=created_by,
        )
        self._save_item(item)
        return item

    def get_item(self, item_id: str) -> LegalExecutionItem | None:
        """Get legal item by ID."""
        return self._items.get(item_id)

    def get_item_by_type(self, execution_type: LegalExecutionType) -> LegalExecutionItem | None:
        """Get first item of a specific type."""
        for item in self._items.values():
            if item.execution_type == execution_type:
                return item
        return None

    def list_items(
        self,
        status: LegalExecutionStatus | None = None,
        execution_type: LegalExecutionType | None = None,
        priority: LegalExecutionPriority | None = None,
        owner: str | None = None,
        assignee: str | None = None,
        include_completed: bool = True,
    ) -> list[LegalExecutionItem]:
        """List legal items with optional filters."""
        items = list(self._items.values())

        if status:
            items = [i for i in items if i.status == status]
        if execution_type:
            items = [i for i in items if i.execution_type == execution_type]
        if priority:
            items = [i for i in items if i.priority == priority]
        if owner:
            items = [i for i in items if i.owner == owner]
        if assignee:
            items = [i for i in items if i.assignee == assignee]
        if not include_completed:
            completed_statuses = {
                LegalExecutionStatus.REGISTERED,
                LegalExecutionStatus.ABANDONED,
                LegalExecutionStatus.REJECTED,
            }
            items = [i for i in items if i.status not in completed_statuses]

        return sorted(
            items,
            key=lambda i: (
                i.priority.value,
                _to_utc(i.next_action_date) if i.next_action_date else datetime.max,
            ),
        )

    def update_item(
        self,
        item_id: str,
        modified_by: str = "",
        **kwargs,
    ) -> LegalExecutionItem:
        """Update legal item fields."""
        item = self._items.get(item_id)
        if not item:
            raise ValueError(f"Legal item {item_id} not found")

        # Track status change
        old_status = item.status

        for key, value in kwargs.items():
            if hasattr(item, key):
                setattr(item, key, value)

        item.updated_at = datetime.now(UTC)
        if modified_by:
            item.last_modified_by = modified_by

        self._save_item(item)

        # Log status change
        if "status" in kwargs and old_status != item.status:
            self._log_status_change(item, old_status, item.status, modified_by)

        return item

    def update_status(
        self,
        item_id: str,
        status: LegalExecutionStatus,
        modified_by: str = "",
    ) -> LegalExecutionItem:
        """Update item status."""
        return self.update_item(item_id, modified_by=modified_by, status=status)

    def set_next_action(
        self,
        item_id: str,
        description: str,
        due_date: datetime,
        modified_by: str = "",
    ) -> LegalExecutionItem:
        """Set next action for item."""
        item = self._items.get(item_id)
        if not item:
            raise ValueError(f"Legal item {item_id} not found")

        item.set_next_action(description, due_date, modified_by)
        self._save_item(item)
        return item

    def add_invoice(
        self,
        item_id: str,
        amount: float,
        date: datetime,
        description: str,
        invoice_number: str = "",
    ) -> LegalExecutionItem:
        """Add invoice to item."""
        item = self._items.get(item_id)
        if not item:
            raise ValueError(f"Legal item {item_id} not found")

        item.add_invoice(amount, date, description, invoice_number)
        self._save_item(item)
        return item

    def add_document(
        self,
        item_id: str,
        document_path: str,
    ) -> LegalExecutionItem:
        """Add document path to item."""
        item = self._items.get(item_id)
        if not item:
            raise ValueError(f"Legal item {item_id} not found")

        if document_path not in item.document_paths:
            item.document_paths.append(document_path)
            item.updated_at = datetime.now(UTC)
            self._save_item(item)
        return item

    def delete_item(self, item_id: str) -> bool:
        """Delete legal item."""
        if item_id in self._items:
            item = self._items[item_id]
            # Mark as abandoned instead of deleting for audit trail
            item.status = LegalExecutionStatus.ABANDONED
            item.updated_at = datetime.now(UTC)
            self._save_item(item)
            return True
        return False

    # =========================================================================
    # Dashboard / Reporting
    # =========================================================================

    def get_dashboard_data(self) -> dict[str, Any]:
        """Get data for legal execution dashboard."""
        items = list(self._items.values())

        # Status counts
        status_counts = {}
        for status in LegalExecutionStatus:
            status_counts[status.value] = sum(1 for i in items if i.status == status)

        # Priority counts
        priority_counts = {}
        for priority in LegalExecutionPriority:
            priority_counts[priority.value] = sum(1 for i in items if i.priority == priority)

        # Type counts
        type_counts = {}
        for exec_type in LegalExecutionType:
            type_counts[exec_type.value] = sum(1 for i in items if i.execution_type == exec_type)

        # Overdue items
        overdue = [i for i in items if i.is_overdue()]

        # Upcoming deadlines (next 30 days)
        upcoming = []
        for i in items:
            days = i.days_until_next_action()
            if days is not None and 0 <= days <= 30:
                upcoming.append(
                    {
                        "item_id": i.item_id,
                        "title": i.title,
                        "type": i.execution_type.value,
                        "days_until": days,
                        "next_action": i.next_action_description,
                        "due_date": i.next_action_date.isoformat() if i.next_action_date else None,
                    }
                )
        upcoming.sort(key=lambda x: x["days_until"])

        # Financial summary
        total_estimated = sum(i.estimated_cost for i in items)
        total_actual = sum(i.actual_cost for i in items)

        # Timeline
        timeline = []
        for item in items:
            for event in item.get_timeline_summary():
                timeline.append(
                    {
                        "item_id": item.item_id,
                        "title": item.title,
                        "type": item.execution_type.value,
                        **event,
                    }
                )
        timeline.sort(key=lambda x: x["date"])

        return {
            "summary": {
                "total_items": len(items),
                "active_items": len(
                    [
                        i
                        for i in items
                        if i.status
                        not in (
                            LegalExecutionStatus.REGISTERED,
                            LegalExecutionStatus.ABANDONED,
                            LegalExecutionStatus.REJECTED,
                        )
                    ]
                ),
                "overdue_count": len(overdue),
                "upcoming_deadlines": len(upcoming),
                "total_estimated_cost": total_estimated,
                "total_actual_cost": total_actual,
            },
            "status_breakdown": status_counts,
            "priority_breakdown": priority_counts,
            "type_breakdown": type_counts,
            "overdue_items": [
                {
                    "item_id": i.item_id,
                    "title": i.title,
                    "type": i.execution_type.value,
                    "days_overdue": abs(i.days_until_next_action() or 0),
                    "next_action": i.next_action_description,
                }
                for i in overdue
            ],
            "upcoming_deadlines": upcoming,
            "timeline": timeline,
        }

    def get_item_timeline(self, item_id: str) -> list[dict[str, Any]]:
        """Get timeline events for a specific item."""
        item = self._items.get(item_id)
        if not item:
            return []
        return item.get_timeline_summary()

    def export_items(self, format: str = "json") -> str:
        """Export all items for reporting."""
        items_data = [asdict(item) for item in self._items.values()]

        if format == "json":
            return json.dumps(items_data, cls=DatetimeEncoder, indent=2)
        elif format == "csv":
            import csv
            import io

            output = io.StringIO()
            if items_data:
                writer = csv.DictWriter(output, fieldnames=items_data[0].keys())
                writer.writeheader()
                for row in items_data:
                    # Convert complex objects to strings
                    flat_row = {}
                    for k, v in row.items():
                        if isinstance(v, (dict, list)):
                            flat_row[k] = json.dumps(v, cls=DatetimeEncoder)
                        elif isinstance(v, datetime):
                            flat_row[k] = v.isoformat()
                        elif isinstance(v, Enum):
                            flat_row[k] = v.value
                        else:
                            flat_row[k] = v
                    writer.writerow(flat_row)
            return output.getvalue()
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _log_status_change(
        self,
        item: LegalExecutionItem,
        old_status: LegalExecutionStatus,
        new_status: LegalExecutionStatus,
        modified_by: str,
    ) -> None:
        """Log status change for audit trail."""
        log_dir = self.config.storage_path / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        log_entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "item_id": item.item_id,
            "title": item.title,
            "old_status": old_status.value,
            "new_status": new_status.value,
            "modified_by": modified_by,
        }

        log_file = log_dir / f"status_changes_{datetime.now(UTC).strftime('%Y%m')}.jsonl"
        with Path(log_file).open("a") as f:
            f.write(json.dumps(log_entry) + "\n")


# Global service instance
_legal_service: LegalTrackingService | None = None


def get_legal_tracking_service() -> LegalTrackingService:
    """Get or create global legal tracking service instance."""
    global _legal_service
    if _legal_service is None:
        _legal_service = LegalTrackingService()
    return _legal_service
