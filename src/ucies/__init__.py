"""UCIES Core Package

All core enforcement logic lives here.

Core symbols are always importable. License and DPA subpackages are lazy-loaded
so that ``import ucies`` does not fail when optional extras are not installed.
"""

from ucies.caca_gates import (
    GATE_CHECKERS,
    GateEnforcementResult,
    check_all_gates,
    check_gate,
)
from ucies.dpa import (
    DataSubjectRequest,
    DataSubjectRequestStatus,
    DataSubjectRequestType,
    DPAAcceptance,
    DPAOnboardingFlow,
    DPAService,
    DPAServiceConfig,
    DPAStatus,
    get_dpa_service,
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
from ucies.license import (
    GenerationOptions,
    LicenseFeatures,
    LicenseGenerator,
    LicenseKey,
    LicenseStatus,
    LicenseTier,
    LicenseValidator,
    generate_license_key,
    validate_license_key,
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
    # DPA
    "DPAAcceptance",
    "DPAOnboardingFlow",
    "DPAService",
    "DPAServiceConfig",
    "DPAStatus",
    "DataSubjectRequest",
    "DataSubjectRequestStatus",
    "DataSubjectRequestType",
    # Stores
    "DecisionMemoryStore",
    "DomainMemoryStore",
    "EvidenceMemoryStore",
    "EvidenceRecord",
    "EvolutionProposal",
    "EvolutionProposalStatus",
    "GateEnforcementResult",
    "GenerationOptions",
    # Interface
    "GovernedInterface",
    "InterfaceResult",
    "KnowledgeClaim",
    "KnowledgeMemoryStore",
    "LicenseFeatures",
    "LicenseGenerator",
    # License
    "LicenseKey",
    "LicenseStatus",
    "LicenseTier",
    "LicenseValidator",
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
    "generate_license_key",
    "get_constitutional_halt",
    "get_dpa_service",
    "get_governed_interface",
    "get_store_registry",
    "request_review_lift",
    "set_constitutional_halt",
    "set_governed_interface",
    "set_store_registry",
    "validate_license_key",
]
