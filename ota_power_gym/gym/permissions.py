from django.contrib.auth.mixins import UserPassesTestMixin
from django.shortcuts import redirect

from .models import User


class RoleRequiredMixin(UserPassesTestMixin):
    allowed_roles = []

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_superuser or user.role in self.allowed_roles)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('login')
        return redirect('member_list')


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = [User.Role.ADMIN]


class StaffRequiredMixin(RoleRequiredMixin):
    allowed_roles = [User.Role.ADMIN, User.Role.STAFF]


class MemberAccessRequiredMixin(RoleRequiredMixin):
    allowed_roles = [User.Role.ADMIN, User.Role.STAFF, User.Role.RECEPTION]
