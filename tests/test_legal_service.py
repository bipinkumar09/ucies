"""Tests for legal execution tracking service."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from ucies.legal.models import (
    LegalExecutionPriority,
    LegalExecutionStatus,
    LegalExecutionType,
)
from ucies.legal.service import LegalTrackingConfig, LegalTrackingService


@pytest.fixture
def temp_storage(tmp_path: Path) -> Path:
    """Create temporary storage directory."""
    storage = tmp_path / "legal_test"
    storage.mkdir(parents=True, exist_ok=True)
    return storage


@pytest.fixture
def service(temp_storage: Path) -> LegalTrackingService:
    """Create legal tracking service with temp storage."""
    config = LegalTrackingConfig(storage_path=temp_storage, auto_create_defaults=False)
    return LegalTrackingService(config)


class TestLegalTrackingServiceInit:
    """Test service initialization."""

    def test_init_creates_storage(self, tmp_path: Path):
        """Service should create storage directory."""
        storage = tmp_path / "legal_init"
        config = LegalTrackingConfig(storage_path=storage)
        service = LegalTrackingService(config)
        assert storage.exists()

    def test_init_with_auto_create_defaults(self, tmp_path: Path):
        """Service should create default items when auto_create_defaults=True."""
        storage = tmp_path / "legal_defaults"
        config = LegalTrackingConfig(storage_path=storage, auto_create_defaults=True)
        service = LegalTrackingService(config)

        items = service.list_items()
        assert len(items) > 0

    def test_init_without_defaults(self, temp_storage: Path):
        """Service should not create defaults when auto_create_defaults=False."""
        service = LegalTrackingService(
            LegalTrackingConfig(storage_path=temp_storage, auto_create_defaults=False)
        )
        items = service.list_items()
        assert len(items) == 0


class TestLegalTrackingServiceCreateItem:
    """Test item creation."""

    def test_create_item_basic(self, service: LegalTrackingService):
        """Should create basic legal item."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Test Patent Provisional",
            description="A test provisional patent filing",
            priority=LegalExecutionPriority.HIGH,
        )

        assert item is not None
        assert item.execution_type == LegalExecutionType.PATENT_PROVISIONAL
        assert item.title == "Test Patent Provisional"
        assert item.priority == LegalExecutionPriority.HIGH
        assert item.status == LegalExecutionStatus.PLANNING

    def test_create_item_with_owner(self, service: LegalTrackingService):
        """Should create item with owner."""
        item = service.create_item(
            execution_type=LegalExecutionType.TRADEMARK_US,
            title="Test Trademark",
            description="US trademark filing",
            owner="legal-team@example.com",
        )

        assert item.owner == "legal-team@example.com"

    def test_create_item_with_tags(self, service: LegalTrackingService):
        """Should create item with tags."""
        item = service.create_item(
            execution_type=LegalExecutionType.COPYRIGHT_REGISTRATION,
            title="Copyright Test",
            description="Copyright registration",
            tags=["urgent", "q1"],
        )

        assert "urgent" in item.tags
        assert "q1" in item.tags

    def test_create_item_with_cost(self, service: LegalTrackingService):
        """Should create item with estimated cost."""
        item = service.create_item(
            execution_type=LegalExecutionType.EXPORT_LICENSE,
            title="Export License",
            description="Export license application",
            estimated_cost=5000.0,
        )

        assert item.estimated_cost == 5000.0


class TestLegalTrackingServiceGetItem:
    """Test item retrieval."""

    def test_get_item_existing(self, service: LegalTrackingService):
        """Should retrieve existing item."""
        created = service.create_item(
            execution_type=LegalExecutionType.PATENT_NON_PROVISIONAL,
            title="Test",
            description="Test description",
        )

        retrieved = service.get_item(created.item_id)

        assert retrieved is not None
        assert retrieved.item_id == created.item_id
        assert retrieved.title == "Test"

    def test_get_item_nonexistent(self, service: LegalTrackingService):
        """Should return None for nonexistent item."""
        retrieved = service.get_item("NONEXISTENT-ID")
        assert retrieved is None

    def test_get_item_by_type(self, service: LegalTrackingService):
        """Should retrieve item by type."""
        service.create_item(
            execution_type=LegalExecutionType.PATENT_EP,
            title="EP Patent Test",
            description="European patent filing",
        )

        item = service.get_item_by_type(LegalExecutionType.PATENT_EP)

        assert item is not None
        assert item.execution_type == LegalExecutionType.PATENT_EP


class TestLegalTrackingServiceListItems:
    """Test item listing."""

    def test_list_items_empty(self, service: LegalTrackingService):
        """Should return empty list when no items."""
        items = service.list_items()
        assert items == []

    def test_list_items_with_items(self, service: LegalTrackingService):
        """Should list all items."""
        service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Item 1",
            description="First",
        )
        service.create_item(
            execution_type=LegalExecutionType.TRADEMARK_US,
            title="Item 2",
            description="Second",
        )

        items = service.list_items()

        assert len(items) == 2

    def test_list_items_filter_by_status(self, service: LegalTrackingService):
        """Should filter items by status."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Item 1",
            description="First",
        )
        service.update_status(
            item.item_id,
            status=LegalExecutionStatus.DRAFTING,
        )
        service.create_item(
            execution_type=LegalExecutionType.TRADEMARK_US,
            title="Item 2",
            description="Second",
        )

        items = service.list_items(status=LegalExecutionStatus.DRAFTING)

        assert len(items) == 1
        assert items[0].status == LegalExecutionStatus.DRAFTING

    def test_list_items_filter_by_priority(self, service: LegalTrackingService):
        """Should filter items by priority."""
        service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="High Priority",
            description="Urgent",
            priority=LegalExecutionPriority.HIGH,
        )
        service.create_item(
            execution_type=LegalExecutionType.TRADEMARK_US,
            title="Low Priority",
            description="Not urgent",
            priority=LegalExecutionPriority.LOW,
        )

        items = service.list_items(priority=LegalExecutionPriority.HIGH)

        assert len(items) == 1
        assert items[0].priority == LegalExecutionPriority.HIGH

    def test_list_items_exclude_completed(self, service: LegalTrackingService):
        """Should exclude completed items when include_completed=False."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Completed",
            description="Done",
        )
        service.update_status(item.item_id, status=LegalExecutionStatus.REGISTERED)

        all_items = service.list_items(include_completed=True)
        active_items = service.list_items(include_completed=False)

        assert len(all_items) == 1
        assert len(active_items) == 0


class TestLegalTrackingServiceUpdateItem:
    """Test item updates."""

    def test_update_status(self, service: LegalTrackingService):
        """Should update item status."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Test",
            description="Test",
        )

        updated = service.update_status(
            item.item_id,
            status=LegalExecutionStatus.ATTORNEY_ENGAGED,
        )

        assert updated.status == LegalExecutionStatus.ATTORNEY_ENGAGED

    def test_update_item_fields(self, service: LegalTrackingService):
        """Should update item fields."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Original",
            description="Original desc",
        )

        updated = service.update_item(
            item.item_id,
            title="Updated",
            priority=LegalExecutionPriority.CRITICAL,
        )

        assert updated.title == "Updated"
        assert updated.priority == LegalExecutionPriority.CRITICAL

    def test_update_nonexistent_raises(self, service: LegalTrackingService):
        """Should raise error when updating nonexistent item."""
        with pytest.raises(ValueError):
            service.update_status(
                item_id="NONEXISTENT",
                status=LegalExecutionStatus.ATTORNEY_ENGAGED,
            )

    def test_set_next_action(self, service: LegalTrackingService):
        """Should set next action."""
        item = service.create_item(
            execution_type=LegalExecutionType.TRADEMARK_US,
            title="Test",
            description="Test",
        )
        due = datetime.now(UTC) + timedelta(days=7)

        updated = service.set_next_action(
            item.item_id,
            description="Review trademark classification",
            due_date=due,
        )

        assert updated.next_action_description == "Review trademark classification"
        assert updated.next_action_date is not None


class TestLegalTrackingServiceDeleteItem:
    """Test item deletion (marks as abandoned)."""

    def test_delete_item(self, service: LegalTrackingService):
        """Should mark item as abandoned."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Test",
            description="Test",
        )

        result = service.delete_item(item.item_id)

        assert result is True
        retrieved = service.get_item(item.item_id)
        assert retrieved is not None
        assert retrieved.status == LegalExecutionStatus.ABANDONED

    def test_delete_nonexistent(self, service: LegalTrackingService):
        """Should return False for nonexistent item."""
        result = service.delete_item("NONEXISTENT")
        assert result is False


class TestLegalTrackingServiceAdditions:
    """Test adding invoices and documents."""

    def test_add_invoice(self, service: LegalTrackingService):
        """Should add invoice to item."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_EP,
            title="Test",
            description="Test",
        )
        now = datetime.now(UTC)

        updated = service.add_invoice(
            item.item_id,
            amount=1500.00,
            date=now,
            description="Attorney fees",
            invoice_number="INV-001",
        )

        assert len(updated.invoices) == 1

    def test_add_document(self, service: LegalTrackingService):
        """Should add document path to item."""
        item = service.create_item(
            execution_type=LegalExecutionType.TRADEMARK_EU,
            title="Test",
            description="Test",
        )

        updated = service.add_document(item.item_id, "/path/to/document.pdf")

        assert "/path/to/document.pdf" in updated.document_paths


class TestLegalTrackingServiceDashboard:
    """Test dashboard data."""

    def test_dashboard_empty(self, service: LegalTrackingService):
        """Should return dashboard with zero counts when no items."""
        dashboard = service.get_dashboard_data()

        assert dashboard["summary"]["total_items"] == 0
        assert dashboard["summary"]["active_items"] == 0

    def test_dashboard_with_items(self, service: LegalTrackingService):
        """Should return dashboard with items."""
        service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Item 1",
            description="First",
            priority=LegalExecutionPriority.HIGH,
        )
        service.create_item(
            execution_type=LegalExecutionType.TRADEMARK_US,
            title="Item 2",
            description="Second",
            priority=LegalExecutionPriority.LOW,
        )

        dashboard = service.get_dashboard_data()

        assert dashboard["summary"]["total_items"] == 2
        assert "status_breakdown" in dashboard
        assert "priority_breakdown" in dashboard
        assert "type_breakdown" in dashboard


class TestLegalTrackingServiceExport:
    """Test export functionality."""

    def test_export_json(self, service: LegalTrackingService):
        """Should export items as JSON."""
        service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Test",
            description="Test",
        )

        exported = service.export_items(format="json")

        assert exported is not None
        assert len(exported) > 0
        assert "execution_type" in exported

    def test_export_csv(self, service: LegalTrackingService):
        """Should export items as CSV."""
        service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Test",
            description="Test",
        )

        exported = service.export_items(format="csv")

        assert exported is not None
        assert "item_id" in exported or "title" in exported

    def test_export_invalid_format(self, service: LegalTrackingService):
        """Should raise error for invalid export format."""
        with pytest.raises(ValueError):
            service.export_items(format="xml")


class TestLegalTrackingServiceTimeline:
    """Test timeline functionality."""

    def test_timeline_empty(self, service: LegalTrackingService):
        """Should return empty timeline for nonexistent item."""
        timeline = service.get_item_timeline("NONEXISTENT")
        assert timeline == []

    def test_timeline_with_item(self, service: LegalTrackingService):
        """Should return timeline for existing item."""
        item = service.create_item(
            execution_type=LegalExecutionType.PATENT_PROVISIONAL,
            title="Test",
            description="Test",
        )

        timeline = service.get_item_timeline(item.item_id)

        assert isinstance(timeline, list)
