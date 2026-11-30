from rest_framework.permissions import BasePermission
from .models import AgentGuichet


def get_active_agent(user):
    if not user or not user.is_authenticated:
        return None
    return AgentGuichet.objects.select_related('compagnie').filter(
        user=user,
        actif=True,
        compagnie__is_active=True,
    ).first()


def get_admin_company(user):
    """Return the company managed by ``user``, if any."""
    if not user or not user.is_authenticated:
        return None

    company = user.admin_companies.filter(is_active=True).first()
    if company is not None:
        return company

    from transport.models import Company

    return Company.objects.filter(admin_user=user, is_active=True).first()


class IsAgentGuichet(BasePermission):
    def has_permission(self, request, view):
        return get_active_agent(request.user) is not None


class IsAdminCompagnie(BasePermission):
    def has_permission(self, request, view):
        return get_admin_company(request.user) is not None


class IsAdminCompagnieOrAgentGuichet(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return (
            get_active_agent(user) is not None
            or get_admin_company(user) is not None
        )
