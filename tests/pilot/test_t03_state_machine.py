"""T3: Knowledge state machine (LAW-014, LAW-015, LAW-016).

Tests legal transitions are recorded with owner + timestamp,
illegal transitions are rejected, and superseded items remain retrievable.
"""

import pytest

from ucies.enforce import enforce_knowledge
from ucies.models import LEGAL_TRANSITIONS, VALID_KNOWLEDGE_STATES, KnowledgeClaim


class TestT3KnowledgeStateMachine:
    """T3 - Knowledge state machine tests."""

    def test_legal_transition_sequence(self):
        """T3: legal transitions must be recorded with owner + timestamp."""
        claim = KnowledgeClaim(
            id="KNO-T3-001",
            state="NEWLY_ACQUIRED",
            scope="test_scope",
            owner="test_owner",
            evidence_ids=[],
        )

        # Legal transition 1: NEWLY_ACQUIRED -> UNDER_ASSESSMENT
        claim.transition("UNDER_ASSESSMENT", "owner1", "contract-001")
        assert claim.state == "UNDER_ASSESSMENT"
        assert len(claim.state_history) == 1
        assert claim.state_history[0].from_state == "NEWLY_ACQUIRED"
        assert claim.state_history[0].to_state == "UNDER_ASSESSMENT"
        assert claim.state_history[0].owner == "owner1"
        assert claim.state_history[0].contract_id == "contract-001"

        # Legal transition 2: UNDER_ASSESSMENT -> VERIFIED
        claim.transition("VERIFIED", "owner1", "contract-001")
        assert claim.state == "VERIFIED"
        assert len(claim.state_history) == 2

        # Legal transition 3: VERIFIED -> ACCEPTED_WITHIN_SCOPE
        claim.transition("ACCEPTED_WITHIN_SCOPE", "owner1", "contract-001")
        assert claim.state == "ACCEPTED_WITHIN_SCOPE"
        assert len(claim.state_history) == 3

        # Legal transition 4: ACCEPTED_WITHIN_SCOPE -> DEPRECATED
        claim.transition("DEPRECATED", "owner1", "contract-001")
        assert claim.state == "DEPRECATED"
        assert len(claim.state_history) == 4

        # Legal transition 5: DEPRECATED -> SUPERSEDED
        claim.transition("SUPERSEDED", "owner1", "contract-001")
        assert claim.state == "SUPERSEDED"
        assert len(claim.state_history) == 5

        # Verify full lineage is retrievable
        history = claim.state_history
        states = [h.from_state for h in history] + [history[-1].to_state]
        expected = [
            "NEWLY_ACQUIRED",
            "UNDER_ASSESSMENT",
            "VERIFIED",
            "ACCEPTED_WITHIN_SCOPE",
            "DEPRECATED",
            "SUPERSEDED",
        ]
        assert states == expected

    def test_illegal_transition_rejected(self):
        """T3: illegal transitions must be rejected."""
        claim = KnowledgeClaim(
            id="KNO-T3-002",
            state="VERIFIED",
            scope="test_scope",
            owner="test_owner",
        )

        # Illegal: VERIFIED -> NEWLY_ACQUIRED (not in LEGAL_TRANSITIONS)
        with pytest.raises(ValueError, match="Illegal transition"):
            claim.transition("NEWLY_ACQUIRED", "owner1", "contract-001")

        # State should remain unchanged
        assert claim.state == "VERIFIED"
        assert len(claim.state_history) == 0

    def test_all_illegal_transitions_rejected(self):
        """T3: all illegal transitions from each state must be rejected."""
        for from_state, allowed in LEGAL_TRANSITIONS.items():
            for to_state in VALID_KNOWLEDGE_STATES:
                if to_state not in allowed:
                    claim = KnowledgeClaim(
                        id=f"KNO-T3-{from_state}-{to_state}",
                        state=from_state,
                        scope="test",
                        owner="test_owner",
                    )
                    with pytest.raises(ValueError, match="Illegal transition"):
                        claim.transition(to_state, "owner1", "contract-001")

    def test_superseded_item_retrievable(self):
        """T3: superseded items must remain retrievable via lineage."""
        claim = KnowledgeClaim(
            id="KNO-T3-003",
            state="VERIFIED",
            scope="test_scope",
            owner="test_owner",
        )

        claim.transition("ACCEPTED_WITHIN_SCOPE", "owner1", "contract-001")
        claim.transition("DEPRECATED", "owner1", "contract-001")
        claim.transition("SUPERSEDED", "owner1", "contract-001")

        # Superseded item must be retrievable
        assert claim.state == "SUPERSEDED"
        assert len(claim.state_history) == 3

        # Full history preserved
        d = claim.to_dict()
        assert d["state"] == "SUPERSEDED"
        assert len(d["state_history"]) == 3
        assert d["state_history"][-1]["to_state"] == "SUPERSEDED"

    def test_superseded_can_be_retracted(self):
        """T3: SUPERSEDED -> RETRACTED is legal."""
        claim = KnowledgeClaim(
            id="KNO-T3-004",
            state="SUPERSEDED",
            scope="test_scope",
            owner="test_owner",
        )

        claim.transition("RETRACTED", "owner1", "contract-001")
        assert claim.state == "RETRACTED"
        assert len(claim.state_history) == 1

    def test_expired_can_be_retracted(self):
        """T3: EXPIRED -> RETRACTED is legal."""
        claim = KnowledgeClaim(
            id="KNO-T3-005",
            state="EXPIRED",
            scope="test_scope",
            owner="test_owner",
        )

        claim.transition("RETRACTED", "owner1", "contract-001")
        assert claim.state == "RETRACTED"

    def test_terminal_states_no_outgoing(self):
        """T3: RETRACTED and WITHDRAWN must have no outgoing transitions."""
        for terminal_state in ["RETRACTED", "WITHDRAWN"]:
            claim = KnowledgeClaim(
                id=f"KNO-T3-{terminal_state}",
                state=terminal_state,
                scope="test",
                owner="test_owner",
            )

            for to_state in VALID_KNOWLEDGE_STATES:
                if to_state != terminal_state:
                    with pytest.raises(ValueError, match="Illegal transition"):
                        claim.transition(to_state, "owner1", "contract-001")

    def test_disputed_can_return_to_assessment(self):
        """T3: DISPUTED -> UNDER_ASSESSMENT must be allowed."""
        claim = KnowledgeClaim(
            id="KNO-T3-006",
            state="NEWLY_ACQUIRED",
            scope="test",
            owner="test_owner",
        )

        claim.transition("UNDER_ASSESSMENT", "owner1", "contract-001")
        claim.transition("DISPUTED", "owner1", "contract-001")
        claim.transition("UNDER_ASSESSMENT", "owner1", "contract-001")

        assert claim.state == "UNDER_ASSESSMENT"
        assert len(claim.state_history) == 3

    def test_enforcement_includes_state_machine(self):
        """T3: enforce_knowledge must validate state machine."""
        claim = KnowledgeClaim(
            id="KNO-T3-007",
            state="NEWLY_ACQUIRED",
            scope="test_scope",
            owner="test_owner",
        )

        results = enforce_knowledge(claim)

        # Should include state machine validation
        state_results = [r for r in results if r.law_id in {"LAW-014", "LAW-015", "LAW-016"}]
        assert len(state_results) > 0, "State machine laws must be enforced"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
