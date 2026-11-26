"""Composable fail-closed policies, evaluated for every request, not UI-only."""
from sqlalchemy import select
from app.models import AccessGroup, GroupMember, Passkey, StrongAuthSettings

POLICIES = {'optional', 'any', 'totp', 'passkey', 'both'}


def effective_policy(db, user):
    global_config = db.get(StrongAuthSettings, 1)
    group_modes=list(db.scalars(select(AccessGroup.strong_auth_policy).join(
        GroupMember, GroupMember.group_id == AccessGroup.id).where(
        GroupMember.user_id == user.id, AccessGroup.active.is_(True),
        AccessGroup.strong_auth_policy.is_not(None))))
    # NULL inherits; explicit optional overrides a lower level. Multiple active
    # groups at the same priority combine requirements, never choose arbitrarily.
    modes=[user.strong_auth_policy] if user.strong_auth_policy is not None else (group_modes or [global_config.global_policy if global_config else 'optional'])
    if user.role == 'admin' or user.mfa_required or user.mfa_reenroll_required:
        modes.append('any')
    selected = set(modes)
    if not selected.issubset(POLICIES):
        return 'both'  # fail closed for corrupt/unrecognized database values
    if 'both' in selected or {'totp', 'passkey'}.issubset(selected):
        return 'both'
    if 'passkey' in selected:
        return 'passkey'
    if 'totp' in selected:
        return 'totp'
    if 'any' in selected:
        return 'any'
    return 'optional'


def fulfilled(policy, methods):
    methods = set(methods or ())
    return (policy == 'optional' or
            policy == 'any' and bool(methods & {'totp', 'passkey'}) or
            policy == 'totp' and 'totp' in methods or
            policy == 'passkey' and 'passkey' in methods or
            policy == 'both' and {'totp', 'passkey'}.issubset(methods))


def enrolled(db, user):
    methods = set()
    if user.totp_secret_encrypted:
        methods.add('totp')
    if db.scalar(select(Passkey.id).where(Passkey.user_id == user.id)):
        methods.add('passkey')
    return methods


def remaining(policy, methods, available):
    methods = set(methods)
    available = set(available)
    if policy == 'both':
        return sorted({'totp', 'passkey'} & (available - methods))
    if policy in ('totp', 'passkey'):
        return [policy] if policy in available and policy not in methods else []
    if policy == 'any' and not fulfilled(policy, methods):
        return sorted(available - methods)
    return []


def admin_policy_viable(db, proposed=None, global_override=None, group_override=None, user_override=None):
    """Preflight used before a policy update: never leave zero enrolled strong admins."""
    from app.models import User
    admins = list(db.scalars(select(User).where(User.role == 'admin', User.active.is_(True))))
    # Policies are evaluated after SQLAlchemy has staged changes. With autoflush disabled
    # the caller can check effective policy after assigning new values in memory.
    return any(fulfilled(effective_policy(db, admin), enrolled(db, admin)) for admin in admins)
