from django.contrib import admin
from .models import (
    FreelancerProfile, Skill, PortfolioItem,
    Category, Subcategory, Service, ServicePackage,
    ServiceFAQ, ServiceImage, Tag,
    Order, OrderDelivery, Review,
)


class ServicePackageInline(admin.TabularInline):
    model  = ServicePackage
    extra  = 0


class ServiceFAQInline(admin.TabularInline):
    model  = ServiceFAQ
    extra  = 0


class ServiceImageInline(admin.TabularInline):
    model  = ServiceImage
    extra  = 0


@admin.register(FreelancerProfile)
class FreelancerProfileAdmin(admin.ModelAdmin):
    list_display  = ['user', 'level', 'response_rate', 'total_earned', 'is_available']
    list_filter   = ['level', 'is_available']
    search_fields = ['user__username', 'user__email']


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display  = ['title', 'freelancer', 'category', 'status', 'views_count', 'created_at']
    list_filter   = ['status', 'category']
    search_fields = ['title', 'freelancer__user__username']
    inlines       = [ServicePackageInline, ServiceFAQInline, ServiceImageInline]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_id', 'service', 'client', 'freelancer', 'status', 'amount', 'deadline']
    list_filter  = ['status']
    search_fields = ['client__username', 'service__title']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon']


admin.site.register(Skill)
admin.site.register(Tag)
admin.site.register(Subcategory)
admin.site.register(PortfolioItem)
admin.site.register(Review)
admin.site.register(OrderDelivery)
