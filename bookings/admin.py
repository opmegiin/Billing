
from django.contrib import admin
from .models import Booking, Passenger, Payment , Package


# Passenger Inline

class PassengerInline(admin.TabularInline):
    model = Passenger
    extra = 1


# Payment Inline

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 1


# Booking Admin

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):

    list_display = (
        'pnr',
        'receipt_no',
        'package_name',
        'boarding',
        'boarding_date',
        'total_passengers',
        'total',
        'amount_paid',
        'balance',
        'status',
    )

    search_fields = (
        'pnr',
        'receipt_no',
        'package_name',
        'boarding',
    )

    list_filter = (
        'status',
        'boarding_date',
        'booking_date',
    )

    inlines = [
        PassengerInline,
        PaymentInline,
    ]


# Passenger Admin

@admin.register(Passenger)
class PassengerAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'booking',
        'age',
        'gender',
        'mobile',
    )

    search_fields = (
        'name',
        'mobile',
        'booking__pnr',
    )


# Payment Admin

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'booking',
        'amount',
        'payment_mode',
        'payment_id',
        'payment_date',
    )

    list_filter = (
        'payment_mode',
        'payment_date',
    )


@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'package_code',
        'package_name',
        'duration',
        'package_cost',
        'is_active',
    )

    search_fields = (
        'package_code',
        'package_name',
    )

    list_filter = (
        'is_active',
    )
