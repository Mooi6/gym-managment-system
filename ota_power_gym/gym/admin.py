from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import (
    AuditLog,
    Member,
    MessageTemplate,
    PendingNotification,
    Payment,
    Plan,
    Subscription,
    User,
)


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (
        ('Role', {'fields': ('role',)}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ('Role', {'fields': ('role',)}),
    )
    list_display = ('username', 'email', 'role', 'is_staff', 'is_superuser')
    list_filter = ('role', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email')
    ordering = ('username',)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'join_date', 'status', 'created_by', 'updated_by')
    search_fields = ('full_name', 'phone')


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('plan_name', 'duration_days', 'price')
    search_fields = ('plan_name',)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        'member',
        'plan',
        'start_date',
        'end_date',
        'price',
        'paid_amount',
        'remaining_amount',
        'status',
        'payment_status',
    )
    list_filter = ('status', 'payment_status', 'plan')
    search_fields = ('member__full_name', 'member__phone')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('member', 'subscription', 'amount', 'payment_method', 'reference_number', 'date')
    list_filter = ('date', 'payment_method')
    search_fields = ('member__full_name', 'member__phone', 'notes', 'reference_number')


@admin.register(MessageTemplate)
class MessageTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'template_type', 'is_active')
    list_filter = ('template_type', 'is_active')
    search_fields = ('name', 'content')


@admin.register(PendingNotification)
class PendingNotificationAdmin(admin.ModelAdmin):
    list_display = ('member', 'trigger_type', 'status', 'scheduled_for', 'sent_at')
    list_filter = ('trigger_type', 'status')
    search_fields = ('member__full_name', 'message_text')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'target_model', 'target_id', 'user', 'created_at')
    list_filter = ('action', 'target_model')
    search_fields = ('target_display', 'notes')
    readonly_fields = ('action', 'target_model', 'target_id', 'target_display', 'user', 'notes', 'created_at')

    def has_view_permission(self, request, obj=None):
        """Only superusers and admin role users can view audit logs"""
        return request.user.is_superuser or request.user.role == 'ADMIN'

    def has_add_permission(self, request):
        """No one can manually add audit logs"""
        return False

    def has_change_permission(self, request, obj=None):
        """No one can change audit logs"""
        return False

    def has_delete_permission(self, request, obj=None):
        """Only superusers and admin role users can delete audit logs"""
        return request.user.is_superuser or request.user.role == 'ADMIN'
