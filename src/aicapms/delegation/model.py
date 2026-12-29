"""Data types shared by the components of the module."""
from dataclasses import dataclass

MAX_DELEGATIONS = 2   # FR-4: delegations allowed after the root grant


@dataclass(frozen=True)
class Link:
    """One element of a chain: the root grant or a delegation, reduced to what the rules need."""
    id: str
    initiator_id: str
    agent_id: str          # the agent that receives rights through this link
    task_id: str
    actions: tuple
    expires_at: str
    status: str


class ChainError(Exception):
    """The chain of an agent cannot be built. `code` is a reason code of the specification."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class RegistryError(Exception):
    """A stored record is damaged and must not be used for a decision."""
