import shutil
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Member, Payment, Plan, Subscription


class GymPagesSmokeTests(TestCase):
    def setUp(self):
        self.member = Member.objects.create(full_name='Ahmed Ali', phone='01000000000')
        self.plan = Plan.objects.create(plan_name='Monthly', duration_days=30, price=Decimal('500.00'))
        self.subscription = Subscription.objects.create(
            member=self.member,
            plan=self.plan,
            start_date=timezone.localdate(),
            end_date=timezone.localdate() + timedelta(days=29),
            price=Decimal('500.00'),
            paid_amount=Decimal('100.00'),
        )

    def test_core_pages_return_200(self):
        urls = [
            reverse('dashboard'),
            reverse('member_list'),
            reverse('member_create'),
            reverse('member_detail', args=[self.member.pk]),
            reverse('plan_list'),
            reverse('plan_create'),
            reverse('subscription_list'),
            reverse('subscription_create'),
            reverse('payment_list'),
            reverse('payment_create'),
            reverse('reports'),
            reverse('settings'),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_payment_updates_subscription_remaining_amount(self):
        Payment.objects.create(
            subscription=self.subscription,
            member=self.member,
            amount=Decimal('150.00'),
            date=timezone.localdate(),
        )
        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.paid_amount, Decimal('150.00'))
        self.assertEqual(self.subscription.remaining_amount, Decimal('350.00'))

    def test_renew_subscription_creates_new_subscription(self):
        response = self.client.post(reverse('subscription_renew', args=[self.subscription.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Subscription.objects.filter(member=self.member).count(), 2)


class ReportsAndApiTests(TestCase):
    def setUp(self):
        self.member = Member.objects.create(full_name='Mona Adel', phone='01111111111')
        self.plan = Plan.objects.create(plan_name='3 Months', duration_days=90, price=Decimal('1200.00'))
        self.subscription = Subscription.objects.create(
            member=self.member,
            plan=self.plan,
            start_date=timezone.localdate(),
            end_date=timezone.localdate() + timedelta(days=89),
            price=Decimal('1200.00'),
            paid_amount=Decimal('300.00'),
        )
        Payment.objects.create(
            subscription=self.subscription,
            member=self.member,
            amount=Decimal('300.00'),
            date=timezone.localdate(),
        )

    def test_report_exports_return_csv(self):
        report_types = ['expired', 'pending', 'today_income', 'monthly_income']
        for report_type in report_types:
            with self.subTest(report_type=report_type):
                response = self.client.get(reverse('export_report_csv', args=[report_type]))
                self.assertEqual(response.status_code, 200)
                self.assertIn('text/csv', response['Content-Type'])

    def test_api_endpoints(self):
        plan_response = self.client.get(reverse('plan_details_api', args=[self.plan.pk]))
        self.assertEqual(plan_response.status_code, 200)
        self.assertEqual(plan_response.json()['plan_name'], self.plan.plan_name)

        member_search = self.client.get(reverse('quick_member_search_api'), {'q': 'Mona'})
        self.assertEqual(member_search.status_code, 200)
        self.assertGreaterEqual(len(member_search.json()['results']), 1)


@override_settings(BACKUP_DIR=Path('test_backups'))
class SettingsAndLanguageTests(TestCase):
    def tearDown(self):
        shutil.rmtree('test_backups', ignore_errors=True)

    def test_backup_is_created(self):
        response = self.client.post(reverse('settings'), follow=True)
        self.assertEqual(response.status_code, 200)
        backup_dir = Path('test_backups')
        self.assertTrue(backup_dir.exists())
        backups = list(backup_dir.glob('gym_backup_*.db'))
        self.assertTrue(backups)

    def test_language_toggle_to_arabic_and_back_to_english(self):
        set_lang_url = reverse('set_language')

        ar_response = self.client.post(
            set_lang_url,
            {'language': 'ar', 'next': reverse('dashboard')},
            follow=True,
        )
        self.assertEqual(ar_response.status_code, 200)
        self.assertContains(ar_response, 'لوحة التحكم')

        en_response = self.client.post(
            set_lang_url,
            {'language': 'en', 'next': reverse('dashboard')},
            follow=True,
        )
        self.assertEqual(en_response.status_code, 200)
        self.assertContains(en_response, 'Dashboard')
