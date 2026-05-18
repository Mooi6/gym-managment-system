import re
from datetime import timedelta
from urllib.parse import quote_plus

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone

from .models import AuditLog, MessageTemplate, PendingNotification, Subscription, Payment
from .utils import refresh_subscriptions_statuses


def normalize_phone_for_whatsapp(phone: str) -> str:
    digits = re.sub(r'\D+', '', phone or '')
    if digits.startswith('0'):
        digits = digits[1:]
    if digits and not digits.startswith('20'):
        digits = f'20{digits}'
    return digits


def build_whatsapp_url(phone: str, message: str) -> str:
    normalized = normalize_phone_for_whatsapp(phone)
    payload = quote_plus(message or '')
    return f'https://wa.me/{normalized}?text={payload}'


def render_whatsapp_message(template, member, subscription=None):
    context = {
        'name': member.full_name,
        'phone': member.phone,
        'join_date': member.join_date,
        'remaining': getattr(subscription, 'remaining_amount', ''),
        'price': getattr(subscription, 'price', ''),
        'plan': getattr(subscription, 'plan', None) and subscription.plan.plan_name,
        'end_date': getattr(subscription, 'end_date', ''),
        'today': timezone.localdate(),
    }
    try:
        return template.content.format(**context)
    except Exception:
        return template.content


def record_audit(user, action: str, target, notes=''):
    if target is None:
        return None
    return AuditLog.objects.create(
        user=user if user.is_authenticated else None,
        action=action,
        target_model=target._meta.label_lower,
        target_id=getattr(target, 'pk', None),
        target_display=str(target),
        notes=notes,
    )


def aggregate_dashboard_metrics():
    today = timezone.localdate()
    total_revenue = Payment.objects.aggregate(total=Sum('amount'))['total'] or 0
    outstanding_balance = Subscription.objects.aggregate(total=Sum('remaining_amount'))['total'] or 0
    return total_revenue, outstanding_balance


def generate_whatsapp_notifications():
    today = timezone.localdate()
    expiring_soon = Subscription.objects.filter(end_date__gt=today, end_date__lte=today + timedelta(days=getattr(settings, 'EXPIRING_SOON_DAYS', 3)))
    expired = Subscription.objects.filter(end_date__lt=today)
    outstanding = Subscription.objects.filter(remaining_amount__gt=0)

    created = 0
    template_map = {
        'expiring': MessageTemplate.objects.filter(template_type=MessageTemplate.Type.EXPIRING, is_active=True).first(),
        'expired': MessageTemplate.objects.filter(template_type=MessageTemplate.Type.EXPIRED, is_active=True).first(),
        'payment_reminder': MessageTemplate.objects.filter(template_type=MessageTemplate.Type.PAYMENT_REMINDER, is_active=True).first(),
    }

    defaults = {
        'scheduled_for': today,
        'status': PendingNotification.Status.PENDING,
    }

    for subscription in expiring_soon:
        template = template_map['expiring'] or MessageTemplate.default_for_type('expiring')
        message = render_whatsapp_message(template, subscription.member, subscription)
        defaults.update(
            {
                'template': template,
                'message_text': message,
                'whatsapp_url': build_whatsapp_url(subscription.member.phone, message),
                'subscription': subscription,
                'trigger_type': PendingNotification.TriggerType.EXPIRING,
            }
        )
        _, created_new = PendingNotification.objects.update_or_create(
            member=subscription.member,
            trigger_type=PendingNotification.TriggerType.EXPIRING,
            scheduled_for=today,
            defaults=defaults,
        )
        created += 1 if created_new else 0

    for subscription in expired:
        template = template_map['expired'] or MessageTemplate.default_for_type('expired')
        message = render_whatsapp_message(template, subscription.member, subscription)
        defaults.update(
            {
                'template': template,
                'message_text': message,
                'whatsapp_url': build_whatsapp_url(subscription.member.phone, message),
                'subscription': subscription,
                'trigger_type': PendingNotification.TriggerType.EXPIRED,
            }
        )
        _, created_new = PendingNotification.objects.update_or_create(
            member=subscription.member,
            trigger_type=PendingNotification.TriggerType.EXPIRED,
            scheduled_for=today,
            defaults=defaults,
        )
        created += 1 if created_new else 0

    for subscription in outstanding:
        template = template_map['payment_reminder'] or MessageTemplate.default_for_type('payment_reminder')
        message = render_whatsapp_message(template, subscription.member, subscription)
        defaults.update(
            {
                'template': template,
                'message_text': message,
                'whatsapp_url': build_whatsapp_url(subscription.member.phone, message),
                'subscription': subscription,
                'trigger_type': PendingNotification.TriggerType.PAYMENT_REMINDER,
            }
        )
        _, created_new = PendingNotification.objects.update_or_create(
            member=subscription.member,
            trigger_type=PendingNotification.TriggerType.PAYMENT_REMINDER,
            scheduled_for=today,
            defaults=defaults,
        )
        created += 1 if created_new else 0

    refresh_subscriptions_statuses()
    return created
