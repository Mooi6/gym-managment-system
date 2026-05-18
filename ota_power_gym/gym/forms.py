from datetime import timedelta
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Sum

from .models import Member, Payment, Plan, Subscription, MessageTemplate


class StyledModelForm(forms.ModelForm):
    """Adds Bootstrap-like classes to all widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f'{css} form-control'.strip()


class GymAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            css = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f'{css} form-control'.strip()
            if field_name == 'username':
                field.widget.attrs['autocomplete'] = 'username'
            elif field_name == 'password':
                field.widget.attrs['autocomplete'] = 'current-password'


class MemberForm(StyledModelForm):
    class Meta:
        model = Member
        fields = ['full_name', 'phone', 'join_date', 'notes', 'status']
        widgets = {
            'join_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }


class PlanForm(StyledModelForm):
    class Meta:
        model = Plan
        fields = ['plan_name', 'duration_days', 'price']


class SubscriptionForm(StyledModelForm):
    class Meta:
        model = Subscription
        fields = ['member', 'plan', 'start_date', 'end_date', 'price', 'paid_amount']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean(self):
        cleaned = super().clean()
        start_date = cleaned.get('start_date')
        end_date = cleaned.get('end_date')
        plan = cleaned.get('plan')
        price = cleaned.get('price') or Decimal('0.00')
        paid = cleaned.get('paid_amount') or Decimal('0.00')

        if start_date and not end_date and plan:
            end_date = start_date + timedelta(days=plan.duration_days - 1)
            cleaned['end_date'] = end_date

        if start_date and end_date and end_date < start_date:
            self.add_error('end_date', 'End date must be on or after the start date.')

        if paid > price:
            self.add_error('paid_amount', 'Paid amount cannot be greater than subscription price.')

        if self.instance.pk:
            existing_paid = self.instance.payments.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            if paid < existing_paid:
                self.add_error(
                    'paid_amount',
                    f'Paid amount cannot be lower than recorded payments ({existing_paid}).',
                )

        return cleaned


class PaymentForm(StyledModelForm):
    class Meta:
        model = Payment
        fields = ['subscription', 'amount', 'payment_method', 'reference_number', 'date', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }

    def save(self, commit=True):
        payment = super().save(commit=False)
        payment.member = payment.subscription.member
        if commit:
            payment.save()
        return payment


class MessageTemplateForm(StyledModelForm):
    class Meta:
        model = MessageTemplate
        fields = ['name', 'template_type', 'content', 'is_active']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].help_text = (
            'Use variables like {name}, {plan}, {end_date}, {remaining}, {price}, {today}.'
        )
