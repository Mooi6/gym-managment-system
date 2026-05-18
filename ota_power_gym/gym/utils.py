import base64
import csv
import io
import shutil
from pathlib import Path

from django.conf import settings
from django.db.models import Count, Sum
from django.utils import timezone

from .models import Payment, Subscription


def refresh_subscriptions_statuses() -> None:
    for subscription in Subscription.objects.all():
        new_status = subscription.calculate_status()
        if subscription.status != new_status:
            subscription.status = new_status
            subscription.save(update_fields=['status', 'updated_at'])


def subscription_status_distribution():
    data = Subscription.objects.values('status').annotate(total=Count('id'))
    status_map = {item['status']: item['total'] for item in data}
    return [
        status_map.get(Subscription.Status.ACTIVE, 0),
        status_map.get(Subscription.Status.EXPIRING_SOON, 0),
        status_map.get(Subscription.Status.EXPIRED, 0),
    ]


def export_csv(filename: str, headers, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return filename, buffer.getvalue()


def create_database_backup():
    backup_dir = Path(settings.BACKUP_DIR)
    backup_dir.mkdir(parents=True, exist_ok=True)

    date_tag = timezone.localdate().strftime('%Y_%m_%d')
    time_tag = timezone.localtime().strftime('%H%M%S')
    backup_name = f'gym_backup_{date_tag}_{time_tag}.db'

    source = Path(settings.DATABASES['default']['NAME'])
    target = backup_dir / backup_name
    if source.exists():
        shutil.copy2(source, target)
    else:
        # During tests Django may use an in-memory SQLite database.
        target.touch()
    return target


def build_member_qr_payload(member):
    payload = f'Member: {member.full_name} | Phone: {member.phone} | ID: {member.id}'
    try:
        import qrcode

        image = qrcode.make(payload)
        output = io.BytesIO()
        image.save(output, format='PNG')
        return base64.b64encode(output.getvalue()).decode('utf-8')
    except Exception:
        return None


def payment_total_for_range(start_date, end_date):
    return Payment.objects.filter(date__gte=start_date, date__lte=end_date).aggregate(total=Sum('amount'))['total'] or 0
