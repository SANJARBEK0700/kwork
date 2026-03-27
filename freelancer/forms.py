from django import forms
from django.forms import inlineformset_factory

from .models import Service, ServicePackage, ServiceFAQ, ServiceImage, OrderDelivery


class ServiceForm(forms.ModelForm):
    """
    create-service.html → Service Overview + Tags section.
    Title 80 belgidan oshmasligi shart (template hint bilan mos).
    """
    class Meta:
        model  = Service
        fields = ['title', 'category', 'subcategory', 'description', 'tags']
        widgets = {
            'title': forms.TextInput(attrs={
                'id':          'svc-title',
                'placeholder': 'design a professional logo for your business',
                'maxlength':   80,
            }),
            'category': forms.Select(attrs={'id': 'svc-cat'}),
            'description': forms.Textarea(attrs={
                'rows':        6,
                'placeholder': 'Describe your service in detail…',
            }),
            'tags': forms.CheckboxSelectMultiple(),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) > 80:
            raise forms.ValidationError('Title must be 80 characters or less.')
        return title


class ServicePackageForm(forms.ModelForm):
    """Basic / Standard / Premium yacheykalar uchun."""
    class Meta:
        model  = ServicePackage
        fields = ['package_type', 'price', 'delivery_days', 'revisions', 'description']
        widgets = {
            'price': forms.NumberInput(attrs={
                'placeholder': '50',
                'min': '5',
                'id': 'price-basic',   # JS preview uchun (basic paketda)
            }),
            'delivery_days': forms.NumberInput(attrs={'placeholder': '3', 'min': '1'}),
        }


# Inline formset — Service bilan birga 3 ta paket saqlanadi
ServicePackageFormSet = inlineformset_factory(
    Service, ServicePackage,
    form=ServicePackageForm,
    extra=3,          # Basic, Standard, Premium
    max_num=3,
    can_delete=False,
)


class ServiceFAQForm(forms.ModelForm):
    class Meta:
        model  = ServiceFAQ
        fields = ['question', 'answer']
        widgets = {
            'question': forms.TextInput(attrs={'placeholder': 'Question', 'style': 'height:40px'}),
            'answer':   forms.TextInput(attrs={'placeholder': 'Answer',   'style': 'height:40px'}),
        }


ServiceFAQFormSet = inlineformset_factory(
    Service, ServiceFAQ,
    form=ServiceFAQForm,
    extra=1,
    can_delete=True,
)


class ServiceImageForm(forms.ModelForm):
    class Meta:
        model  = ServiceImage
        fields = ['image']


ServiceImageFormSet = inlineformset_factory(
    Service, ServiceImage,
    form=ServiceImageForm,
    extra=5,      # Max 5 rasm (template bilan mos)
    max_num=5,
    can_delete=True,
)


class OrderDeliveryForm(forms.ModelForm):
    """
    submit_delivery.html — Freelancer 'Submit Delivery' bosganida
    xabar yoki fayl yuborishi uchun.
    """
    class Meta:
        model  = OrderDelivery
        fields = ['message', 'file']
        widgets = {
            'message': forms.Textarea(attrs={
                'rows':        5,
                'placeholder': 'Describe what you have delivered…',
            }),
        }
