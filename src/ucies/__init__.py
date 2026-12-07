"""UCIES Core Package

All core enforcement logic lives here.
"""

from ucies.caca_gates import (
    GATE_CHECKERS,
    GateEnforcementResult,
    check_all_gates,
    check_gate,
)
from ucies.enforce import (
    ConstitutionalHalt,
    ConstitutionalHaltError,
    enforce_constitutional_halt,
    get_constitutional_halt,
    request_review_lift,
    set_constitutional_halt,
)
from ucies.interface import (
    GovernedInterface,
    InterfaceResult,
    get_governed_interface,
    set_governed_interface,
)
from ucies.models import (
    LEGAL_TRANSITIONS,
    VALID_EPISTEMIC_STATUSES,
    VALID_KNOWLEDGE_STATES,
    AcquiredItem,
    AuditRecord,
    EvidenceRecord,
    EvolutionProposal,
    EvolutionProposalStatus,
    KnowledgeClaim,
    MemoryClass,
    Recommendation,
    RecommendationStatus,
    RecommendationType,
)
from ucies.stores import (
    DecisionMemoryStore,
    DomainMemoryStore,
    EvidenceMemoryStore,
    KnowledgeMemoryStore,
    ModelMemoryStore,
    ProcessMemoryStore,
    StoreConflictError,
    StoreError,
    StoreIntegrityError,
    StoreNotFoundError,
    StoreRegistry,
    WorkingMemoryStore,
    get_store_registry,
    set_store_registry,
)

__all__ = [
    "GATE_CHECKERS",
    "LEGAL_TRANSITIONS",
    "VALID_EPISTEMIC_STATUSES",
    "VALID_KNOWLEDGE_STATES",
    # Models
    "AcquiredItem",
    "AuditRecord",
    # Constitutional Halt
    "ConstitutionalHalt",
    "ConstitutionalHaltError",
    # Stores
    "DecisionMemoryStore",
    "DomainMemoryStore",
    "EvidenceMemoryStore",
    "EvidenceRecord",
    "EvolutionProposal",
    "EvolutionProposalStatus",
    "GateEnforcementResult",
    # Interface
    "GovernedInterface",
    "InterfaceResult",
    "KnowledgeClaim",
    "KnowledgeMemoryStore",
    "MemoryClass",
    "ModelMemoryStore",
    "ProcessMemoryStore",
    "Recommendation",
    "RecommendationStatus",
    "RecommendationType",
    "StoreConflictError",
    "StoreError",
    "StoreIntegrityError",
    "StoreNotFoundError",
    "StoreRegistry",
    "WorkingMemoryStore",
    "check_all_gates",
    "check_gate",
    "enforce_constitutional_halt",
    "get_constitutional_halt",
    "get_governed_interface",
    "get_store_registry",
    "request_review_lift",
    "set_constitutional_halt",
    "set_governed_interface",
    "set_store_registry",
]
