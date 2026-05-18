from django.core.management.base import BaseCommand

from gym.models import Plan


class Command(BaseCommand):
    help = 'Create default subscription plans for OTA Power Gym.'

    def handle(self, *args, **options):
        defaults = [
            ('Monthly', 30, 500),
            ('3 Months', 90, 1350),
            ('6 Months', 180, 2500),
        ]

        created = 0
        for name, days, price in defaults:
            plan, is_created = Plan.objects.get_or_create(
                plan_name=name,
                defaults={'duration_days': days, 'price': price},
            )
            if is_created:
                created += 1
            else:
                if plan.duration_days != days or plan.price != price:
                    plan.duration_days = days
                    plan.price = price
                    plan.save(update_fields=['duration_days', 'price', 'updated_at'])

        self.stdout.write(self.style.SUCCESS(f'Default plans ready. Created: {created}'))
