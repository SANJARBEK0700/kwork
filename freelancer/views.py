from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Avg
from django.utils import timezone
from datetime import timedelta

from .models import (
    FreelancerProfile, Service, ServicePackage,
    ServiceFAQ, ServiceImage, Tag, Order, OrderDelivery, Review
)
from .forms import (
    ServiceForm, ServicePackageFormSet, ServiceFAQFormSet,
    ServiceImageFormSet, OrderDeliveryForm
)


# ─────────────────────────────────────────────────────────────
# HELPER: Freelancer profilini olish yoki 404
# ─────────────────────────────────────────────────────────────

def get_freelancer_or_404(user):
    return get_object_or_404(FreelancerProfile, user=user)


# ─────────────────────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────────────────────

@login_required
def freelancer_dashboard(request):
    """
    freelancer/dashboard.html — Welcome banner, stats cards,
    active orders va earnings chart uchun barcha ma'lumotlar.
    """
    freelancer = get_freelancer_or_404(request.user)

    # Oylik daromad (joriy oy)
    now         = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0)
    month_earned = (
        Order.objects
        .filter(freelancer=freelancer, status='completed', updated_at__gte=month_start)
        .aggregate(total=Sum('amount'))['total'] or 0
    )

    # Statistika
    active_orders    = freelancer.orders.filter(status__in=['active', 'revision'])
    completed_orders = freelancer.orders.filter(status='completed')
    avg_rating       = Review.objects.filter(service__freelancer=freelancer).aggregate(
                           avg=Avg('rating'))['avg'] or 0
    reviews_count    = Review.objects.filter(service__freelancer=freelancer).count()

    # So'nggi 4 oy uchun earnings chart ma'lumoti
    earnings_chart = []
    for i in range(3, -1, -1):
        month = now - timedelta(days=30 * i)
        ms = month.replace(day=1)
        me = (ms + timedelta(days=32)).replace(day=1)
        earned = (
            Order.objects
            .filter(freelancer=freelancer, status='completed',
                    updated_at__gte=ms, updated_at__lt=me)
            .aggregate(total=Sum('amount'))['total'] or 0
        )
        earnings_chart.append({
            'month': ms.strftime('%b'),
            'amount': float(earned),
        })

    context = {
        'freelancer':       freelancer,
        'month_earned':     month_earned,
        'active_orders':    active_orders[:5],       # Dashboard'da faqat 5 ta
        'completed_count':  completed_orders.count(),
        'active_count':     active_orders.count(),
        'avg_rating':       round(avg_rating, 1),
        'reviews_count':    reviews_count,
        'earnings_chart':   earnings_chart,
        'profile_pct':      freelancer.profile_completion,
    }
    return render(request, 'freelancer/dashboard.html', context)


# ─────────────────────────────────────────────────────────────
# SERVICES — Ro'yxat
# ─────────────────────────────────────────────────────────────

@login_required
def my_services(request):
    """
    freelancer/my-services.html — services jadvali, stats kartalar,
    search va status filter.
    """
    freelancer = get_freelancer_or_404(request.user)
    services   = freelancer.services.all()

    # Qidiruv
    query = request.GET.get('q', '').strip()
    if query:
        services = services.filter(title__icontains=query)

    # Status filter
    status = request.GET.get('status', '')
    if status in dict(Service.STATUS_CHOICES):
        services = services.filter(status=status)

    # Stats kartalar uchun
    total_views   = services.aggregate(v=Sum('views_count'))['v'] or 0
    total_revenue = (
        Order.objects
        .filter(freelancer=freelancer, status='completed')
        .aggregate(t=Sum('amount'))['t'] or 0
    )

    context = {
        'freelancer':    freelancer,
        'services':      services,
        'total_views':   total_views,
        'total_revenue': total_revenue,
        'active_count':  services.filter(status='active').count(),
        'query':         query,
        'current_status': status,
    }
    return render(request, 'freelancer/my_services.html', context)


# ─────────────────────────────────────────────────────────────
# SERVICES — Yaratish
# ─────────────────────────────────────────────────────────────

@login_required
def create_service(request):
    """
    freelancer/create-service.html — Service yaratish formasi.
    Basic / Standard / Premium paketlar va FAQ inline formset sifatida.
    """
    freelancer = get_freelancer_or_404(request.user)

    if request.method == 'POST':
        form           = ServiceForm(request.POST)
        package_formset = ServicePackageFormSet(request.POST, prefix='packages')
        faq_formset    = ServiceFAQFormSet(request.POST, prefix='faqs')
        image_formset  = ServiceImageFormSet(request.POST, request.FILES, prefix='images')

        if (form.is_valid() and package_formset.is_valid()
                and faq_formset.is_valid() and image_formset.is_valid()):

            service = form.save(commit=False)
            service.freelancer = freelancer

            # "Publish" yoki "Draft" tugmasiga qarab
            if 'publish' in request.POST:
                service.status = 'active'
            else:
                service.status = 'draft'

            service.save()
            form.save_m2m()  # Tags M2M uchun

            # Paketlar
            packages = package_formset.save(commit=False)
            for pkg in packages:
                pkg.service = service
                pkg.save()

            # FAQlar
            faqs = faq_formset.save(commit=False)
            for i, faq in enumerate(faqs):
                faq.service = service
                faq.order   = i
                faq.save()

            # Rasmlar
            images = image_formset.save(commit=False)
            for i, img in enumerate(images):
                img.service    = service
                img.order      = i
                img.is_primary = (i == 0)
                img.save()

            if service.status == 'active':
                messages.success(request, '🎉 Service published successfully!')
            else:
                messages.info(request, 'Draft saved.')

            return redirect('freelancer:my_services')

    else:
        form            = ServiceForm()
        package_formset = ServicePackageFormSet(prefix='packages')
        faq_formset     = ServiceFAQFormSet(prefix='faqs')
        image_formset   = ServiceImageFormSet(prefix='images')

    context = {
        'freelancer':       freelancer,
        'form':             form,
        'package_formset':  package_formset,
        'faq_formset':      faq_formset,
        'image_formset':    image_formset,
    }
    return render(request, 'freelancer/create_service.html', context)


# ─────────────────────────────────────────────────────────────
# SERVICES — Tahrirlash
# ─────────────────────────────────────────────────────────────

@login_required
def edit_service(request, pk):
    """
    create-service.html formini tahrirlash uchun qayta ishlatadi.
    """
    freelancer = get_freelancer_or_404(request.user)
    service    = get_object_or_404(Service, pk=pk, freelancer=freelancer)

    if request.method == 'POST':
        form            = ServiceForm(request.POST, instance=service)
        package_formset = ServicePackageFormSet(request.POST, prefix='packages', instance=service)
        faq_formset     = ServiceFAQFormSet(request.POST, prefix='faqs', instance=service)
        image_formset   = ServiceImageFormSet(request.POST, request.FILES, prefix='images', instance=service)

        if (form.is_valid() and package_formset.is_valid()
                and faq_formset.is_valid() and image_formset.is_valid()):
            form.save()
            package_formset.save()
            faq_formset.save()
            image_formset.save()
            messages.success(request, 'Service updated.')
            return redirect('freelancer:my_services')
    else:
        form            = ServiceForm(instance=service)
        package_formset = ServicePackageFormSet(prefix='packages', instance=service)
        faq_formset     = ServiceFAQFormSet(prefix='faqs', instance=service)
        image_formset   = ServiceImageFormSet(prefix='images', instance=service)

    context = {
        'freelancer':       freelancer,
        'form':             form,
        'package_formset':  package_formset,
        'faq_formset':      faq_formset,
        'image_formset':    image_formset,
        'editing':          True,
        'service':          service,
    }
    return render(request, 'freelancer/create_service.html', context)


# ─────────────────────────────────────────────────────────────
# SERVICES — Holat o'zgartirish (Pause / Activate / Delete)
# ─────────────────────────────────────────────────────────────

@login_required
def toggle_service_status(request, pk):
    """My-services.html'dagi ⏸ / ▶ tugmasi."""
    freelancer = get_freelancer_or_404(request.user)
    service    = get_object_or_404(Service, pk=pk, freelancer=freelancer)

    if service.status == 'active':
        service.status = 'paused'
        messages.warning(request, 'Service paused.')
    elif service.status == 'paused':
        service.status = 'active'
        messages.success(request, 'Service activated.')

    service.save()
    return redirect('freelancer:my_services')


@login_required
def delete_service(request, pk):
    """My-services.html'dagi 🗑 tugmasi — faqat POST."""
    freelancer = get_freelancer_or_404(request.user)
    service    = get_object_or_404(Service, pk=pk, freelancer=freelancer)

    if request.method == 'POST':
        service.delete()
        messages.error(request, 'Service deleted.')

    return redirect('freelancer:my_services')


# ─────────────────────────────────────────────────────────────
# ORDERS
# ─────────────────────────────────────────────────────────────

@login_required
def freelancer_orders(request):
    """
    freelancer/orders.html — All / Active / Pending / Revision / Completed tablar.
    """
    freelancer = get_freelancer_or_404(request.user)
    tab        = request.GET.get('tab', 'all')

    orders = freelancer.orders.select_related('client', 'service', 'package')

    STATUS_TABS = ['active', 'pending', 'revision', 'completed', 'cancelled']
    if tab in STATUS_TABS:
        orders = orders.filter(status=tab)

    context = {
        'freelancer': freelancer,
        'orders':     orders,
        'active_tab': tab,
    }
    return render(request, 'freelancer/orders.html', context)


@login_required
def order_detail(request, pk):
    """Order kartasining batafsil sahifasi."""
    freelancer = get_freelancer_or_404(request.user)
    order      = get_object_or_404(Order, pk=pk, freelancer=freelancer)

    context = {
        'freelancer': freelancer,
        'order':      order,
    }
    return render(request, 'freelancer/order_detail.html', context)


@login_required
def accept_order(request, pk):
    """orders.html'dagi ✅ Accept Order tugmasi."""
    freelancer = get_freelancer_or_404(request.user)
    order      = get_object_or_404(Order, pk=pk, freelancer=freelancer, status='pending')

    if request.method == 'POST':
        order.status = 'active'
        order.save()
        messages.success(request, f'Order {order.order_id} accepted!')

    return redirect('freelancer:orders')


@login_required
def decline_order(request, pk):
    """orders.html'dagi ❌ Decline tugmasi."""
    freelancer = get_freelancer_or_404(request.user)
    order      = get_object_or_404(Order, pk=pk, freelancer=freelancer, status='pending')

    if request.method == 'POST':
        order.status = 'cancelled'
        order.save()
        messages.warning(request, f'Order {order.order_id} declined.')

    return redirect('freelancer:orders')


@login_required
def submit_delivery(request, pk):
    """
    orders.html'dagi 📤 Submit Delivery / 🔄 Submit Revision tugmasi.
    Fayl yoki xabar yuborish imkonini beradi.
    """
    freelancer = get_freelancer_or_404(request.user)
    order      = get_object_or_404(Order, pk=pk, freelancer=freelancer,
                                   status__in=['active', 'revision'])

    if request.method == 'POST':
        form = OrderDeliveryForm(request.POST, request.FILES)
        if form.is_valid():
            delivery       = form.save(commit=False)
            delivery.order = order
            delivery.save()

            order.status   = 'completed'
            order.progress = 100
            order.save()

            messages.success(request, '📤 Delivery submitted successfully!')
            return redirect('freelancer:orders')
    else:
        form = OrderDeliveryForm()

    context = {
        'freelancer': freelancer,
        'order':      order,
        'form':       form,
    }
    return render(request, 'freelancer/submit_delivery.html', context)
