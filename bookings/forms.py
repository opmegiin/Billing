
from django import forms
from django.forms import inlineformset_factory

from .models import (
    Booking,
    Passenger,
    Payment,
    Package,
    PACKAGE_CATEGORY_PREFIX,
    TourOrder,
)


# ==============================
# BOOKING FORM
# ==============================

class BookingForm(forms.ModelForm):

    class Meta:
        model = Booking

        fields = [
            'package_name',
            'duration',
            'boarding',
            'boarding_date',
            'departure_time',
            'package_cost',
            'total_passengers',
            'address',
        ]

        widgets = {
            'package_name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'readonly': 'readonly'
                }
            ),

            'duration': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'readonly': 'readonly'
                }
            ),

            'boarding': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter Boarding Place'
                }
            ),

            'boarding_date': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),

            'departure_time': forms.TimeInput(
                attrs={
                    'type': 'time',
                    'class': 'form-control'
                }
            ),

            'package_cost': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'readonly': 'readonly'
                }
            ),

            'total_passengers': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': '1',
                    'placeholder': 'Enter Total Passengers'
                }
            ),

            'address': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Enter Address'
                }
            ),
        }


# ==============================
# PASSENGER FORM
# ==============================

class PassengerForm(forms.ModelForm):

    class Meta:
        model = Passenger

        fields = [
            'name',
            'age',
            'gender',
            'mobile',
        ]

        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Passenger Name'
                }
            ),

            'age': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': '1',
                    'placeholder': 'Age'
                }
            ),

            'gender': forms.Select(
                attrs={
                    'class': 'form-control'
                }
            ),

            'mobile': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Mobile Number'
                }
            ),
        }


# New Booking - one passenger row initially
PassengerFormSet = inlineformset_factory(
    Booking,
    Passenger,
    form=PassengerForm,
    extra=1,
    can_delete=True
)


# Edit Booking - no extra passenger row
EditPassengerFormSet = inlineformset_factory(
    Booking,
    Passenger,
    form=PassengerForm,
    extra=0,
    can_delete=True
)


# ==============================
# PAYMENT FORM
# ==============================

class PaymentForm(forms.ModelForm):

    amount = forms.DecimalField(
        required=False,
        initial=0,
        min_value=0,
        decimal_places=2,
        max_digits=10,
        widget=forms.NumberInput(
            attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'Enter Amount'
            }
        )
    )

    class Meta:
        model = Payment

        fields = [
            'amount',
            'payment_mode',
            'payment_id',
            'description',
        ]

        widgets = {
            'payment_mode': forms.Select(
                attrs={
                    'class': 'form-control'
                }
            ),

            'payment_id': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Payment ID'
                }
            ),

            'description': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Description'
                }
            ),
        }


# Payment Formset - for editing existing payments
PaymentFormSet = inlineformset_factory(
    Booking,
    Payment,
    form=PaymentForm,
    extra=0,
    can_delete=True
)


# ==============================
# PACKAGE FORM
# ==============================


from django import forms
from .models import Package, PACKAGE_CATEGORY_PREFIX


class PackageForm(forms.ModelForm):

    class Meta:
        model = Package

        fields = [
            'package_category',
            'place_code',
            'package_name',
            'duration',
            'package_cost',
        ]

        widgets = {
            'package_category': forms.Select(
                attrs={
                    'class': 'form-control',
                    'id': 'id_package_category'
                }
            ),

            'place_code': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter Place Code (Example: MLYA)',
                    'id': 'id_place_code'
                }
            ),

            'package_name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter Package Name'
                }
            ),

            'duration': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter Duration (Example: 7 Days)'
                }
            ),

            'package_cost': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter Amount Per Person',
                    'step': '0.01',
                    'min': '0.01'
                }
            ),
        }

    def clean_place_code(self):

        code = self.cleaned_data.get(
            'place_code', ''
        ).strip().upper()

        if not code:
            raise forms.ValidationError(
                'Please enter a Place Code.'
            )

        if not code.isalnum():
            raise forms.ValidationError(
                'Place Code must contain only letters and numbers.'
            )

        return code

    def clean(self):

        cleaned_data = super().clean()

        category = cleaned_data.get('package_category')
        place_code = cleaned_data.get('place_code')

        if category and place_code:

            prefix = PACKAGE_CATEGORY_PREFIX.get(category)

            if prefix:

                final_code = f'{prefix}-{place_code}'

                existing = Package.objects.filter(
                    package_code=final_code
                )

                if self.instance.pk:
                    existing = existing.exclude(
                        pk=self.instance.pk
                    )

                if existing.exists():
                    self.add_error(
                        'place_code',
                        'This Package Code already exists. Please enter another Place Code.'
                    )

        return cleaned_data

class TourOrderForm(forms.ModelForm):

    class Meta:
        model = TourOrder

        fields = [
            'order_number',
            'order_date',
            'customer_details',
            'phone',
            'journey_date',
            'journey_time',
            'from_location',
            'to_location',
            'completing_date',
            'completing_time',
            'passengers',
            'fixed_rent',
            'permit_charge',
            'advance',
            'balance',
        ]

        widgets = {

            'order_date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'journey_date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'journey_time': forms.TimeInput(
                attrs={'type': 'time'}
            ),

            'completing_date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'completing_time': forms.TimeInput(
                attrs={'type': 'time'}
            ),

            'customer_details': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

