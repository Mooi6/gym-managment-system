from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        STAFF = 'staff', 'Staff'
        RECEPTION = 'reception', 'Reception'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.RECEPTION, db_index=True)

    @property
    def is_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def is_staff_role(self):
        return self.is_admin or self.role == self.Role.STAFF

    @property
    def is_reception(self):
        return self.role == self.Role.RECEPTION


class Member(TimeStampedModel):
    class AccountStatus(models.TextChoices):
        ACTIVE = 'active', 'Active'
        INACTIVE = 'inactive', 'Inactive'

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, db_index=True)
    join_date = models.DateField(default=timezone.localdate)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=AccountStatus.choices, default=AccountStatus.ACTIVE)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='members_created')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='members_updated')

    class Meta:
        ordering = ['full_name']

    def __str__(self) -> str:
        return f'{self.full_name} ({self.phone})'

    @property
    def latest_subscription(self):
        return self.subscriptions.order_by('-end_date', '-id').first()


class Plan(TimeStampedModel):
    plan_name = models.CharField(max_length=80, unique=True)
    duration_days = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))])

    class Meta:
        ordering = ['duration_days', 'price']

    def __str__(self) -> str:
        return self.plan_name


class Subscription(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        EXPIRING_SOON = 'expiring', 'Expiring Soon'
        EXPIRED = 'expired', 'Expired'

    class PaymentStatus(models.TextChoices):
        UNPAID = 'unpaid', 'Unpaid'
        PARTIAL = 'partially_paid', 'Partially Paid'
        PAID = 'fully_paid', 'Fully Paid'

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name='subscriptions')
    start_date = models.DateField()
    end_date = models.DateField()
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))])
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    remaining_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID, db_index=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='subscriptions_created')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='subscriptions_updated')

    class Meta:
        ordering = ['-end_date', '-id']

    def __str__(self) -> str:
        return f'{self.member.full_name} - {self.plan.plan_name}'

    def calculate_status(self):
        today = timezone.localdate()
        expiring_limit = today + timedelta(days=getattr(settings, 'EXPIRING_SOON_DAYS', 3))
        if self.end_date < today:
            return self.Status.EXPIRED
        if self.end_date <= expiring_limit:
            return self.Status.EXPIRING_SOON
        return self.Status.ACTIVE

    def calculate_payment_status(self):
        if self.price <= Decimal('0.00'):
            return self.PaymentStatus.PAID
        if self.remaining_amount <= Decimal('0.00') and self.paid_amount >= self.price:
            return self.PaymentStatus.PAID
        if self.paid_amount <= Decimal('0.00'):
            return self.PaymentStatus.UNPAID
        return self.PaymentStatus.PARTIAL

    def save(self, *args, **kwargs):
        if self.plan_id and not self.end_date:
            self.end_date = self.start_date + timedelta(days=self.plan.duration_days - 1)

        self.remaining_amount = self.price - self.paid_amount
        if self.remaining_amount < Decimal('0.00'):
            self.remaining_amount = Decimal('0.00')

        self.status = self.calculate_status()
        self.payment_status = self.calculate_payment_status()
        super().save(*args, **kwargs)

    def refresh_paid_from_payments(self, save=True):
        total_paid = self.payments.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        self.paid_amount = total_paid
        self.remaining_amount = self.price - total_paid
        if self.remaining_amount < Decimal('0.00'):
            self.remaining_amount = Decimal('0.00')
        self.status = self.calculate_status()
        self.payment_status = self.calculate_payment_status()
        if save:
            self.save(update_fields=['paid_amount', 'remaining_amount', 'status', 'payment_status', 'updated_at'])


class Payment(TimeStampedModel):
    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        VODAFONE_CASH = 'vodafone_cash', 'Vodafone Cash'
        INSTAPAY = 'instapay', 'Instapay'
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer'

    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name='payments')
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    payment_method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH, db_index=True)
    reference_number = models.CharField(max_length=80, blank=True)
    date = models.DateField(default=timezone.localdate)
    notes = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='payments_created')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='payments_updated')

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self) -> str:
        return f'{self.member.full_name} - {self.amount} ({self.date})'

    def save(self, *args, **kwargs):
        if self.subscription_id and not self.member_id:
            self.member = self.subscription.member
        super().save(*args, **kwargs)
        self.subscription.refresh_paid_from_payments(save=True)

    def delete(self, *args, **kwargs):
        subscription = self.subscription
        super().delete(*args, **kwargs)
        subscription.refresh_paid_from_payments(save=True)


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = 'create', 'Create'
        UPDATE = 'update', 'Update'
        DELETE = 'delete', 'Delete'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_logs')
    action = models.CharField(max_length=20, choices=Action.choices)
    target_model = models.CharField(max_length=80, db_index=True)
    target_id = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    target_display = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} {self.target_model} ({self.target_id}) by {self.user or "system"}'


class MessageTemplate(TimeStampedModel):
    class Type(models.TextChoices):
        EXPIRING = 'expiring', 'Expiring Reminder'
        EXPIRED = 'expired', 'Expired Notice'
        PAYMENT_REMINDER = 'payment_reminder', 'Payment Reminder'
        PROMOTION = 'promotion', 'Promotion'
        WELCOME_NEW = 'welcome_new', 'New Member Welcome'
        WELCOME_RENEWAL = 'welcome_renewal', 'Renewal Welcome'

    name = models.CharField(max_length=100)
    template_type = models.CharField(max_length=30, choices=Type.choices, db_index=True)
    content = models.TextField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['template_type', 'name']

    def __str__(self) -> str:
        return self.name

    @staticmethod
    def default_for_type(template_type):
        defaults = {
            MessageTemplate.Type.EXPIRING: 'Hello {name}, your subscription expires on {end_date}. Renew now to keep training 💪',
            MessageTemplate.Type.EXPIRED: 'Hello {name}, your membership has expired. Renew today to continue your program.',
            MessageTemplate.Type.PAYMENT_REMINDER: 'Hello {name}, you still have {remaining} EGP remaining on your subscription. Please pay soon to avoid service interruption.',
            MessageTemplate.Type.PROMOTION: 'Hello {name}, enjoy our latest offer on gym plans. Ask us about the new membership packages! 💪',
            MessageTemplate.Type.WELCOME_NEW: 'Welcome {name}! We are happy to have you at OTA Power Gym. Your journey starts now 💪',
            MessageTemplate.Type.WELCOME_RENEWAL: 'Welcome back {name}! Your membership has been renewed successfully. Keep pushing 💪',
        }
        content = defaults.get(template_type, '')
        return MessageTemplate(name=f'Default {template_type}', template_type=template_type, content=content)


class PendingNotification(TimeStampedModel):
    class TriggerType(models.TextChoices):
        EXPIRING = 'expiring', 'Expiring Soon'
        EXPIRED = 'expired', 'Expired'
        PAYMENT_REMINDER = 'payment_reminder', 'Payment Reminder'
        PROMOTION = 'promotion', 'Promotion'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SENT = 'sent', 'Sent'
        SKIPPED = 'skipped', 'Skipped'

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='notifications')
    subscription = models.ForeignKey(Subscription, null=True, blank=True, on_delete=models.SET_NULL, related_name='notifications')
    template = models.ForeignKey(MessageTemplate, null=True, blank=True, on_delete=models.SET_NULL, related_name='notifications')
    trigger_type = models.CharField(max_length=30, choices=TriggerType.choices, db_index=True)
    message_text = models.TextField()
    whatsapp_url = models.URLField()
    scheduled_for = models.DateField(default=timezone.localdate, db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-scheduled_for', '-created_at']
        unique_together = ('member', 'trigger_type', 'scheduled_for')

    def __str__(self) -> str:
        return f'{self.get_trigger_type_display()} for {self.member.full_name} on {self.scheduled_for}'
