"""Who may see which claims.

Every query for claims, sources or search passages must use `visible_claims`, so the
database never returns a record the user may not see.

| Role       | Regions        | Restricted claims | Audit log and outcomes | Accounts |
|------------|----------------|-------------------|------------------------|----------|
| adjuster   | assigned only  | no                | no                     | no       |
| supervisor | assigned only  | yes               | yes                    | no       |
| admin      | all            | yes               | yes                    | yes      |
"""

from dataclasses import dataclass

from sqlalchemy import ColumnElement, and_, true

from app.models import Claim, User
from app.schemas.auth import Role
from app.schemas.claims import Region, Sensitivity


@dataclass(frozen=True)
class AccessScope:
    actor: str
    role: Role
    regions: frozenset[str]

    @classmethod
    def for_user(cls, user: User) -> "AccessScope":
        role = Role(user.role)
        regions = Region if role is Role.ADMIN else user.regions
        return cls(actor=user.email, role=role, regions=frozenset(str(r) for r in regions))

    @property
    def can_see_restricted(self) -> bool:
        return self.role in (Role.SUPERVISOR, Role.ADMIN)

    @property
    def can_see_personal_data(self) -> bool:
        return self.role in (Role.SUPERVISOR, Role.ADMIN)

    @property
    def can_read_audit_log(self) -> bool:
        return self.role in (Role.SUPERVISOR, Role.ADMIN)

    @property
    def can_record_outcomes(self) -> bool:
        """Outcomes are what later claims are compared with, so a supervisor signs them off."""
        return self.role in (Role.SUPERVISOR, Role.ADMIN)

    @property
    def can_administer(self) -> bool:
        return self.role is Role.ADMIN

    def allows(self, region: str, sensitivity: str) -> bool:
        return region in self.regions and (
            self.can_see_restricted or sensitivity != Sensitivity.RESTRICTED
        )


def visible_claims(scope: AccessScope) -> ColumnElement[bool]:
    return and_(
        Claim.region.in_(sorted(scope.regions)),
        true() if scope.can_see_restricted else Claim.sensitivity != Sensitivity.RESTRICTED,
    )
