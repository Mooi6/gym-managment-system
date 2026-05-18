from django.core.management.base import BaseCommand

from gym.services import generate_whatsapp_notifications


class Command(BaseCommand):
    help = 'Create WhatsApp pending notifications for expiring, expired, and unpaid subscriptions.'

    def handle(self, *args, **options):
        count = generate_whatsapp_notifications()
        self.stdout.write(self.style.SUCCESS(f'Generated {count} pending WhatsApp notifications.'))
