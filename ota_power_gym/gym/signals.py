from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Payment


@receiver(post_save, sender=Payment)
def refresh_subscription_after_payment_save(sender, instance, **kwargs):
    if instance.subscription_id:
        instance.subscription.refresh_paid_from_payments(save=True)


@receiver(post_delete, sender=Payment)
def refresh_subscription_after_payment_delete(sender, instance, **kwargs):
    if instance.subscription_id:
        instance.subscription.refresh_paid_from_payments(save=True)
