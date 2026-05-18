from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.translation import get_language
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from .forms import GymAuthenticationForm, MemberForm, MessageTemplateForm, PaymentForm, PlanForm, SubscriptionForm
from .models import (
    AuditLog,
    Member,
    MessageTemplate,
    PendingNotification,
    Payment,
    Plan,
    Subscription,
)
from .permissions import AdminRequiredMixin, MemberAccessRequiredMixin, StaffRequiredMixin
from .services import build_whatsapp_url, record_audit, render_whatsapp_message
from .utils import (
    build_member_qr_payload,
    create_database_backup,
    export_csv,
    payment_total_for_range,
    refresh_subscriptions_statuses,
    subscription_status_distribution,
)


def month_shift_start(base_month, shift):
    month_index = base_month.month - 1 + shift
    year = base_month.year + month_index // 12
    month = month_index % 12 + 1
    return base_month.replace(year=year, month=month, day=1)


def tr(en_text, ar_text):
    language = get_language() or 'en'
    return ar_text if language.startswith('ar') else en_text


class DashboardView(AdminRequiredMixin, TemplateView):
    template_name = 'gym/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        refresh_subscriptions_statuses()

        today = timezone.localdate()
        month_start = today.replace(day=1)

        total_members = Member.objects.count()
        active_members = Member.objects.filter(
            subscriptions__status__in=[Subscription.Status.ACTIVE, Subscription.Status.EXPIRING_SOON]
        ).distinct().count()
        expired_members = Member.objects.filter(subscriptions__status=Subscription.Status.EXPIRED).distinct().count()

        expiring_subscriptions = Subscription.objects.filter(status=Subscription.Status.EXPIRING_SOON)
        pending_subscriptions = Subscription.objects.filter(remaining_amount__gt=Decimal('0.00'))

        today_income = Payment.objects.filter(date=today).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        monthly_income = Payment.objects.filter(date__gte=month_start, date__lte=today).aggregate(total=Sum('amount'))[
            'total'
        ] or Decimal('0.00')
        total_revenue = Payment.objects.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        outstanding_balance = Subscription.objects.aggregate(total=Sum('remaining_amount'))['total'] or Decimal('0.00')

        labels = []
        values = []
        first_month = month_shift_start(month_start, -5)
        for offset in range(0, 6):
            current_month = month_shift_start(first_month, offset)
            next_month = month_shift_start(current_month, 1)
            total = Payment.objects.filter(date__gte=current_month, date__lt=next_month).aggregate(total=Sum('amount'))[
                'total'
            ] or Decimal('0.00')
            labels.append(current_month.strftime('%b %Y'))
            values.append(float(total))

        context.update(
            {
                'current_date': today,
                'total_members': total_members,
                'active_members': active_members,
                'expired_members': expired_members,
                'expiring_soon': expiring_subscriptions.count(),
                'pending_payments': pending_subscriptions.count(),
                'today_income': today_income,
                'monthly_income': monthly_income,
                'total_revenue': total_revenue,
                'outstanding_balance': outstanding_balance,
                'notifications_count': PendingNotification.objects.filter(status=PendingNotification.Status.PENDING).count(),
                'expiring_subscriptions': expiring_subscriptions.select_related('member', 'plan')[:10],
                'expired_subscriptions': Subscription.objects.filter(status=Subscription.Status.EXPIRED)
                .select_related('member', 'plan')[:10],
                'pending_subscriptions': pending_subscriptions.select_related('member', 'plan')[:10],
                'revenue_labels': labels,
                'revenue_values': values,
                'status_distribution': subscription_status_distribution(),
            }
        )
        return context


class MemberListView(MemberAccessRequiredMixin, ListView):
    model = Member
    template_name = 'gym/member_list.html'
    context_object_name = 'members'
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get('q', '').strip()
        phone = self.request.GET.get('phone', '').strip()
        if q:
            queryset = queryset.filter(full_name__icontains=q)
        if phone:
            queryset = queryset.filter(phone__icontains=phone)
        return queryset


class MemberDetailView(MemberAccessRequiredMixin, DetailView):
    model = Member
    template_name = 'gym/member_detail.html'
    context_object_name = 'member'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        member = self.object
        latest_subscription = member.latest_subscription
        scenario_types = [
            MessageTemplate.Type.WELCOME_NEW,
            MessageTemplate.Type.WELCOME_RENEWAL,
            MessageTemplate.Type.EXPIRING,
            MessageTemplate.Type.EXPIRED,
            MessageTemplate.Type.PAYMENT_REMINDER,
            MessageTemplate.Type.PROMOTION,
        ]
        active_templates = {}
        for template in MessageTemplate.objects.filter(is_active=True, template_type__in=scenario_types).order_by(
            'template_type', '-id'
        ):
            active_templates.setdefault(template.template_type, template)

        whatsapp_scenarios = []
        for template_type in scenario_types:
            # Scenarios tied to subscriptions need at least one subscription for useful content.
            if template_type in (
                MessageTemplate.Type.EXPIRING,
                MessageTemplate.Type.EXPIRED,
                MessageTemplate.Type.PAYMENT_REMINDER,
                MessageTemplate.Type.WELCOME_RENEWAL,
            ) and not latest_subscription:
                continue

            template = active_templates.get(template_type) or MessageTemplate.default_for_type(template_type)
            message = render_whatsapp_message(template, member, latest_subscription)
            whatsapp_scenarios.append(
                {
                    'type': template_type,
                    'label': {
                        MessageTemplate.Type.WELCOME_NEW: tr('Welcome New Member', 'ترحيب عضو جديد'),
                        MessageTemplate.Type.WELCOME_RENEWAL: tr('Welcome After Renewal', 'ترحيب بعد التجديد'),
                        MessageTemplate.Type.EXPIRING: tr('Expiring Soon Reminder', 'تذكير قرب الانتهاء'),
                        MessageTemplate.Type.EXPIRED: tr('Expired Membership', 'اشتراك منتهي'),
                        MessageTemplate.Type.PAYMENT_REMINDER: tr('Payment Reminder', 'تذكير دفع'),
                        MessageTemplate.Type.PROMOTION: tr('Promotion / Offer', 'عرض أو بروموشن'),
                    }[template_type],
                    'url': build_whatsapp_url(member.phone, message),
                }
            )

        default_message = render_whatsapp_message(
            active_templates.get(MessageTemplate.Type.EXPIRING) or MessageTemplate.default_for_type(MessageTemplate.Type.EXPIRING),
            member,
            latest_subscription,
        )
        context.update(
            {
                'subscriptions': member.subscriptions.select_related('plan').all(),
                'payments': member.payments.select_related('subscription').all(),
                'member_qr': build_member_qr_payload(member),
                'whatsapp_url': build_whatsapp_url(member.phone, default_message),
                'whatsapp_scenarios': whatsapp_scenarios,
                'latest_subscription': latest_subscription,
            }
        )
        return context


class MemberCreateView(MemberAccessRequiredMixin, CreateView):
    model = Member
    form_class = MemberForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('member_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        response = super().form_valid(form)
        record_audit(self.request.user, AuditLog.Action.CREATE, self.object)
        messages.success(self.request, tr('Member created successfully.', 'تمت إضافة العضو بنجاح.'))
        return response


class MemberUpdateView(StaffRequiredMixin, UpdateView):
    model = Member
    form_class = MemberForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('member_list')

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        response = super().form_valid(form)
        record_audit(self.request.user, AuditLog.Action.UPDATE, self.object)
        messages.success(self.request, tr('Member updated successfully.', 'تم تحديث العضو بنجاح.'))
        return response


class MemberDeleteView(AdminRequiredMixin, DeleteView):
    model = Member
    template_name = 'gym/confirm_delete.html'
    success_url = reverse_lazy('member_list')

    def delete(self, request, *args, **kwargs):
        member = self.get_object()
        record_audit(request.user, AuditLog.Action.DELETE, member)
        messages.success(request, tr('Member deleted.', 'تم حذف العضو.'))
        return super().delete(request, *args, **kwargs)


class PlanListView(AdminRequiredMixin, ListView):
    model = Plan
    template_name = 'gym/plan_list.html'
    context_object_name = 'plans'


class PlanCreateView(AdminRequiredMixin, CreateView):
    model = Plan
    form_class = PlanForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('plan_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, tr('Plan created successfully.', 'تمت إضافة الباقة بنجاح.'))
        return response


class PlanUpdateView(AdminRequiredMixin, UpdateView):
    model = Plan
    form_class = PlanForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('plan_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, tr('Plan updated successfully.', 'تم تحديث الباقة بنجاح.'))
        return response


class PlanDeleteView(AdminRequiredMixin, DeleteView):
    model = Plan
    template_name = 'gym/confirm_delete.html'
    success_url = reverse_lazy('plan_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, tr('Plan deleted.', 'تم حذف الباقة.'))
        return super().delete(request, *args, **kwargs)


class SubscriptionListView(AdminRequiredMixin, ListView):
    model = Subscription
    template_name = 'gym/subscription_list.html'
    context_object_name = 'subscriptions'
    paginate_by = 20

    def get_queryset(self):
        refresh_subscriptions_statuses()
        queryset = super().get_queryset().select_related('member', 'plan')
        q = self.request.GET.get('q', '').strip()
        status = self.request.GET.get('status', '').strip()

        if q:
            queryset = queryset.filter(Q(member__full_name__icontains=q) | Q(member__phone__icontains=q))
        if status:
            queryset = queryset.filter(status=status)
        return queryset


class SubscriptionCreateView(StaffRequiredMixin, CreateView):
    model = Subscription
    form_class = SubscriptionForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('subscription_list')

    def get_initial(self):
        initial = super().get_initial()
        initial['start_date'] = timezone.localdate()
        member_id = self.request.GET.get('member')
        if member_id and Member.objects.filter(pk=member_id).exists():
            initial['member'] = Member.objects.get(pk=member_id)
        return initial

    def get_success_url(self):
        if self.object and self.object.member_id:
            return reverse('member_detail', kwargs={'pk': self.object.member_id})
        return super().get_success_url()

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        response = super().form_valid(form)
        if self.object.paid_amount > Decimal('0.00'):
            Payment.objects.create(
                subscription=self.object,
                member=self.object.member,
                amount=self.object.paid_amount,
                date=self.object.start_date,
                notes=tr('Initial payment', 'دفعة أولية'),
            )
        record_audit(self.request.user, AuditLog.Action.CREATE, self.object)
        messages.success(self.request, tr('Subscription created successfully.', 'تمت إضافة الاشتراك بنجاح.'))
        return response


class SubscriptionUpdateView(StaffRequiredMixin, UpdateView):
    model = Subscription
    form_class = SubscriptionForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('subscription_list')

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        previous = self.get_object()
        previous_paid = previous.paid_amount
        response = super().form_valid(form)

        delta = self.object.paid_amount - previous_paid
        if delta > Decimal('0.00'):
            Payment.objects.create(
                subscription=self.object,
                member=self.object.member,
                amount=delta,
                date=timezone.localdate(),
                notes=tr('Adjustment payment from subscription update', 'دفعة تعديل من تحديث الاشتراك'),
            )
        record_audit(self.request.user, AuditLog.Action.UPDATE, self.object)
        messages.success(self.request, tr('Subscription updated successfully.', 'تم تحديث الاشتراك بنجاح.'))
        return response


class SubscriptionDeleteView(StaffRequiredMixin, DeleteView):
    model = Subscription
    template_name = 'gym/confirm_delete.html'
    success_url = reverse_lazy('subscription_list')

    def delete(self, request, *args, **kwargs):
        subscription = self.get_object()
        record_audit(request.user, AuditLog.Action.DELETE, subscription)
        messages.success(request, tr('Subscription deleted.', 'تم حذف الاشتراك.'))
        return super().delete(request, *args, **kwargs)


class SubscriptionRenewView(StaffRequiredMixin, View):
    def post(self, request, pk):
        original = get_object_or_404(Subscription, pk=pk)
        start_date = max(timezone.localdate(), original.end_date + timedelta(days=1))
        end_date = start_date + timedelta(days=original.plan.duration_days - 1)

        new_subscription = Subscription.objects.create(
            member=original.member,
            plan=original.plan,
            start_date=start_date,
            end_date=end_date,
            price=original.plan.price,
            paid_amount=Decimal('0.00'),
            created_by=request.user,
            updated_by=request.user,
        )
        record_audit(request.user, AuditLog.Action.CREATE, new_subscription)
        messages.success(self.request, tr('Subscription renewed. Add payment if needed.', 'تم تجديد الاشتراك. أضف دفعة إذا لزم.'))
        return redirect('subscription_update', pk=new_subscription.pk)


class PaymentListView(AdminRequiredMixin, ListView):
    model = Payment
    template_name = 'gym/payment_list.html'
    context_object_name = 'payments'
    paginate_by = 30

    def get_queryset(self):
        queryset = super().get_queryset().select_related('member', 'subscription', 'subscription__plan')
        q = self.request.GET.get('q', '').strip()
        method = self.request.GET.get('method', '').strip()
        entry_type = self.request.GET.get('entry_type', '').strip()
        date_from = self.request.GET.get('date_from', '').strip()
        date_to = self.request.GET.get('date_to', '').strip()

        if q:
            queryset = queryset.filter(Q(member__full_name__icontains=q) | Q(member__phone__icontains=q))
        if method:
            queryset = queryset.filter(payment_method=method)
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        if entry_type == 'adjustment':
            queryset = queryset.filter(notes__icontains='adjustment')
        elif entry_type == 'manual':
            queryset = queryset.exclude(notes__icontains='adjustment')

        self.filtered_queryset = queryset
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        month_start = today.replace(day=1)

        all_payments = Payment.objects.all()
        filtered = getattr(self, 'filtered_queryset', Payment.objects.none())

        page_items = context.get('payments') or []
        for payment in page_items:
            payment.is_adjustment = 'adjustment' in (payment.notes or '').lower()

        context.update(
            {
                'methods': Payment.Method.choices,
                'entry_type': self.request.GET.get('entry_type', '').strip(),
                'selected_method': self.request.GET.get('method', '').strip(),
                'date_from': self.request.GET.get('date_from', '').strip(),
                'date_to': self.request.GET.get('date_to', '').strip(),
                'today_total': all_payments.filter(date=today).aggregate(total=Sum('amount'))['total'] or Decimal('0.00'),
                'month_total': all_payments.filter(date__gte=month_start, date__lte=today).aggregate(total=Sum('amount'))[
                    'total'
                ] or Decimal('0.00'),
                'filtered_total': filtered.aggregate(total=Sum('amount'))['total'] or Decimal('0.00'),
                'filtered_count': filtered.count(),
            }
        )
        return context


class PaymentCreateView(StaffRequiredMixin, CreateView):
    model = Payment
    form_class = PaymentForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('payment_list')

    def get_initial(self):
        initial = super().get_initial()
        member_id = self.request.GET.get('member')
        if member_id:
            latest = Subscription.objects.filter(member_id=member_id).order_by('-end_date', '-id').first()
            if latest:
                initial['subscription'] = latest
        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        member_id = self.request.GET.get('member')
        if member_id:
            form.fields['subscription'].queryset = Subscription.objects.filter(member_id=member_id).select_related('plan')
        return form

    def get_success_url(self):
        if self.object and self.object.member_id:
            return reverse('member_detail', kwargs={'pk': self.object.member_id})
        return super().get_success_url()

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        response = super().form_valid(form)
        record_audit(self.request.user, AuditLog.Action.CREATE, self.object)
        messages.success(self.request, tr('Payment added successfully.', 'تمت إضافة الدفعة بنجاح.'))
        return response


class PaymentUpdateView(StaffRequiredMixin, UpdateView):
    model = Payment
    form_class = PaymentForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('payment_list')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if self.object and self.object.member_id:
            form.fields['subscription'].queryset = Subscription.objects.filter(member_id=self.object.member_id).select_related(
                'plan'
            )
        return form

    def get_success_url(self):
        if self.object and self.object.member_id:
            return reverse('member_detail', kwargs={'pk': self.object.member_id})
        return super().get_success_url()

    def form_valid(self, form):
        previous = self.get_object()
        previous_subscription = previous.subscription
        form.instance.updated_by = self.request.user
        response = super().form_valid(form)
        if previous_subscription.id != self.object.subscription_id:
            previous_subscription.refresh_paid_from_payments(save=True)
        record_audit(self.request.user, AuditLog.Action.UPDATE, self.object)
        messages.success(self.request, tr('Payment updated successfully.', 'تم تحديث الدفعة بنجاح.'))
        return response


class PaymentDeleteView(StaffRequiredMixin, DeleteView):
    model = Payment
    template_name = 'gym/confirm_delete.html'
    success_url = reverse_lazy('payment_list')

    def delete(self, request, *args, **kwargs):
        payment = self.get_object()
        member_id = payment.member_id
        record_audit(request.user, AuditLog.Action.DELETE, payment)
        messages.success(self.request, tr('Payment deleted.', 'تم حذف الدفعة.'))
        super().delete(request, *args, **kwargs)
        if member_id:
            return redirect('member_detail', pk=member_id)
        return redirect('payment_list')


class ReportsView(AdminRequiredMixin, TemplateView):
    template_name = 'gym/reports.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        refresh_subscriptions_statuses()

        today = timezone.localdate()
        month_start = today.replace(day=1)

        context.update(
            {
                'today_revenue': payment_total_for_range(today, today),
                'monthly_revenue': payment_total_for_range(month_start, today),
                'expired_subscriptions': Subscription.objects.filter(status=Subscription.Status.EXPIRED).select_related(
                    'member', 'plan'
                ),
                'pending_subscriptions': Subscription.objects.filter(remaining_amount__gt=0).select_related('member', 'plan'),
            }
        )
        return context


class SettingsView(AdminRequiredMixin, TemplateView):
    template_name = 'gym/settings.html'

    def post(self, request, *args, **kwargs):
        backup_file = create_database_backup()
        messages.success(
            request,
            tr(f'Backup created: {backup_file.name}', f'تم إنشاء نسخة احتياطية: {backup_file.name}'),
        )
        return redirect('settings')


class MessageTemplateListView(AdminRequiredMixin, ListView):
    model = MessageTemplate
    template_name = 'gym/message_template_list.html'
    context_object_name = 'templates'


class MessageTemplateCreateView(AdminRequiredMixin, CreateView):
    model = MessageTemplate
    form_class = MessageTemplateForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('message_template_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, tr('Template saved.', 'تم حفظ القالب.'))
        return response


class MessageTemplateUpdateView(AdminRequiredMixin, UpdateView):
    model = MessageTemplate
    form_class = MessageTemplateForm
    template_name = 'gym/form.html'
    success_url = reverse_lazy('message_template_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, tr('Template updated.', 'تم تحديث القالب.'))
        return response


class MessageTemplateDeleteView(AdminRequiredMixin, DeleteView):
    model = MessageTemplate
    template_name = 'gym/confirm_delete.html'
    success_url = reverse_lazy('message_template_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, tr('Template removed.', 'تم حذف القالب.'))
        return super().delete(request, *args, **kwargs)


class NotificationListView(StaffRequiredMixin, ListView):
    model = PendingNotification
    template_name = 'gym/notification_list.html'
    context_object_name = 'notifications'
    paginate_by = 25

    def get_queryset(self):
        return super().get_queryset().select_related('member', 'subscription', 'template')


class NotificationSendView(StaffRequiredMixin, View):
    def get(self, request, pk):
        notification = get_object_or_404(PendingNotification, pk=pk)
        notification.status = PendingNotification.Status.SENT
        notification.sent_at = timezone.now()
        notification.save(update_fields=['status', 'sent_at'])
        return redirect(notification.whatsapp_url)


class GymLoginView(LoginView):
    template_name = 'registration/login.html'
    form_class = GymAuthenticationForm

    def get_success_url(self):
        user = self.request.user
        if user.is_authenticated and not user.is_admin:
            return reverse('member_list')
        return super().get_success_url()


class GymLogoutView(LogoutView):
    next_page = reverse_lazy('login')


def export_report_csv(request, report_type):
    refresh_subscriptions_statuses()
    today = timezone.localdate()
    month_start = today.replace(day=1)

    if report_type == 'expired':
        rows = Subscription.objects.filter(status=Subscription.Status.EXPIRED).select_related('member', 'plan')
        filename, content = export_csv(
            'expired_subscriptions.csv',
            ['Member', 'Phone', 'Plan', 'End Date', 'Remaining'],
            [[r.member.full_name, r.member.phone, r.plan.plan_name, r.end_date, r.remaining_amount] for r in rows],
        )
    elif report_type == 'pending':
        rows = Subscription.objects.filter(remaining_amount__gt=0).select_related('member', 'plan')
        filename, content = export_csv(
            'pending_balances.csv',
            ['Member', 'Phone', 'Plan', 'Price', 'Paid', 'Remaining'],
            [[r.member.full_name, r.member.phone, r.plan.plan_name, r.price, r.paid_amount, r.remaining_amount] for r in rows],
        )
    elif report_type == 'today_income':
        rows = Payment.objects.filter(date=today).select_related('member', 'subscription')
        filename, content = export_csv(
            'today_income.csv',
            ['Date', 'Member', 'Subscription ID', 'Amount', 'Notes'],
            [[r.date, r.member.full_name, r.subscription_id, r.amount, r.notes] for r in rows],
        )
    elif report_type == 'monthly_income':
        rows = Payment.objects.filter(date__gte=month_start, date__lte=today).select_related('member', 'subscription')
        filename, content = export_csv(
            'monthly_income.csv',
            ['Date', 'Member', 'Subscription ID', 'Amount', 'Notes'],
            [[r.date, r.member.full_name, r.subscription_id, r.amount, r.notes] for r in rows],
        )
    else:
        return redirect('reports')

    response = HttpResponse(content, content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename={filename}'
    return response


def plan_details_api(request, pk):
    plan = get_object_or_404(Plan, pk=pk)
    return JsonResponse(
        {
            'id': plan.id,
            'plan_name': plan.plan_name,
            'duration_days': plan.duration_days,
            'price': str(plan.price),
        }
    )


def quick_member_search_api(request):
    q = request.GET.get('q', '').strip()
    members = Member.objects.none()
    if q:
        members = Member.objects.filter(Q(full_name__icontains=q) | Q(phone__icontains=q))[:10]
    return JsonResponse(
        {
            'results': [
                {
                    'id': m.id,
                    'full_name': m.full_name,
                    'phone': m.phone,
                }
                for m in members
            ]
        }
    )
