from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.GymLoginView.as_view(), name='login'),
    path('logout/', views.GymLogoutView.as_view(), name='logout'),
    path('', views.DashboardView.as_view(), name='dashboard'),

    path('members/', views.MemberListView.as_view(), name='member_list'),
    path('members/add/', views.MemberCreateView.as_view(), name='member_create'),
    path('members/<int:pk>/', views.MemberDetailView.as_view(), name='member_detail'),
    path('members/<int:pk>/edit/', views.MemberUpdateView.as_view(), name='member_update'),
    path('members/<int:pk>/delete/', views.MemberDeleteView.as_view(), name='member_delete'),

    path('plans/', views.PlanListView.as_view(), name='plan_list'),
    path('plans/add/', views.PlanCreateView.as_view(), name='plan_create'),
    path('plans/<int:pk>/edit/', views.PlanUpdateView.as_view(), name='plan_update'),
    path('plans/<int:pk>/delete/', views.PlanDeleteView.as_view(), name='plan_delete'),

    path('subscriptions/', views.SubscriptionListView.as_view(), name='subscription_list'),
    path('subscriptions/add/', views.SubscriptionCreateView.as_view(), name='subscription_create'),
    path('subscriptions/<int:pk>/edit/', views.SubscriptionUpdateView.as_view(), name='subscription_update'),
    path('subscriptions/<int:pk>/delete/', views.SubscriptionDeleteView.as_view(), name='subscription_delete'),
    path('subscriptions/<int:pk>/renew/', views.SubscriptionRenewView.as_view(), name='subscription_renew'),

    path('payments/', views.PaymentListView.as_view(), name='payment_list'),
    path('payments/add/', views.PaymentCreateView.as_view(), name='payment_create'),
    path('payments/<int:pk>/edit/', views.PaymentUpdateView.as_view(), name='payment_update'),
    path('payments/<int:pk>/delete/', views.PaymentDeleteView.as_view(), name='payment_delete'),

    path('notifications/', views.NotificationListView.as_view(), name='notification_list'),
    path('notifications/<int:pk>/send/', views.NotificationSendView.as_view(), name='notification_send'),

    path('message-templates/', views.MessageTemplateListView.as_view(), name='message_template_list'),
    path('message-templates/add/', views.MessageTemplateCreateView.as_view(), name='message_template_create'),
    path('message-templates/<int:pk>/edit/', views.MessageTemplateUpdateView.as_view(), name='message_template_update'),
    path('message-templates/<int:pk>/delete/', views.MessageTemplateDeleteView.as_view(), name='message_template_delete'),

    path('reports/', views.ReportsView.as_view(), name='reports'),
    path('reports/export/<str:report_type>/', views.export_report_csv, name='export_report_csv'),

    path('settings/', views.SettingsView.as_view(), name='settings'),

    path('api/plans/<int:pk>/', views.plan_details_api, name='plan_details_api'),
    path('api/members/search/', views.quick_member_search_api, name='quick_member_search_api'),
]
