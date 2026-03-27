from django.urls import path
from . import views

app_name = 'freelancer'

urlpatterns = [
    # ── Dashboard ──────────────────────────────────────────
    path('dashboard/',                    views.freelancer_dashboard,    name='dashboard'),

    # ── Services ───────────────────────────────────────────
    path('services/',                     views.my_services,             name='my_services'),
    path('services/create/',              views.create_service,          name='create_service'),
    path('services/<int:pk>/edit/',       views.edit_service,            name='edit_service'),
    path('services/<int:pk>/toggle/',     views.toggle_service_status,   name='toggle_service'),
    path('services/<int:pk>/delete/',     views.delete_service,          name='delete_service'),

    # ── Orders ─────────────────────────────────────────────
    path('orders/',                       views.freelancer_orders,       name='orders'),
    path('orders/<int:pk>/',              views.order_detail,            name='order_detail'),
    path('orders/<int:pk>/accept/',       views.accept_order,            name='accept_order'),
    path('orders/<int:pk>/decline/',      views.decline_order,           name='decline_order'),
    path('orders/<int:pk>/deliver/',      views.submit_delivery,         name='submit_delivery'),
]
