from decimal import Decimal
import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST

from .models import (
    Booking,
    Passenger,
    Payment,
    Package,
    PackageImage,
)

from .forms import (
    BookingForm,
    PassengerFormSet,
    PaymentForm,
    PaymentFormSet,
    EditPassengerFormSet,
    PackageForm,
)


# =====================================
# 1. DASHBOARD
# =====================================

def dashboard(request):

    active_bookings = Booking.objects.exclude(
        status='CANCELLED'
    ).prefetch_related('payments')

    total_bookings = Booking.objects.count()

    total_passengers = sum(
        booking.total_passengers
        for booking in active_bookings
    )

    total_collection = Decimal('0.00')
    total_balance = Decimal('0.00')

    for booking in active_bookings:

        paid = sum(
            (p.amount for p in booking.payments.all()),
            Decimal('0.00')
        )

        total_collection += paid

        total_balance += (
            booking.total
            - booking.discount
            - paid
        )

    recent_bookings = Booking.objects.order_by(
        '-created_at'
    )[:10]

    packages = Package.objects.filter(
        is_active=True
    ).prefetch_related('images')

    context = {
        'total_bookings': total_bookings,
        'total_passengers': total_passengers,
        'total_collection': total_collection,
        'total_balance': total_balance,
        'recent_bookings': recent_bookings,
        'packages': packages,
    }

    return render(
        request,
        'bookings/dashboard.html',
        context
    )


# =====================================
# 2. CATEGORY-WISE PACKAGE PAGE
# =====================================

def package_category(request, category):

    category_mapping = {
        'upcoming': 'UPCOMING TOURS',
        'international': 'INTERNATIONAL TOURS',
        'domestic': 'DOMESTIC TOURS',
        'pilgrimage': 'PILGRIMAGE TOURS',
    }

    selected_category = category_mapping.get(
        category.lower()
    )

    if not selected_category:

        messages.error(
            request,
            'Invalid package category.'
        )

        return redirect('dashboard')

    packages = Package.objects.filter(
        package_category=selected_category,
        is_active=True
    ).prefetch_related(
        'images'
    ).order_by('-created_at')

    context = {
        'packages': packages,
        'category_name': selected_category,
    }

    return render(
        request,
        'bookings/package_category.html',
        context
    )


# =====================================
# 3. CREATE BOOKING
# =====================================

logger = logging.getLogger(__name__)

def create_booking(request):

    # =====================================
    # 1. GET / POST PACKAGE CODE
    # =====================================

    if request.method == 'POST':
        package_code = request.POST.get(
            'package_code', ''
        ).strip()
    else:
        package_code = request.GET.get(
            'package_code', ''
        ).strip()

    # =====================================
    # 2. GET SELECTED PACKAGE
    # =====================================

    package = Package.objects.filter(
        package_code=package_code,
        is_active=True
    ).first()

    if not package:

        messages.error(
            request,
            'Invalid package selected. Please select a package again.'
        )

        return redirect('dashboard')

    # =====================================
    # 3. PACKAGE INITIAL DATA
    # =====================================

    package_initial = {
        'package_name': package.package_name,
        'duration': package.duration,
        'package_cost': package.package_cost,
    }

    # =====================================
    # 4. POST REQUEST
    # =====================================

    if request.method == 'POST':

        booking_form = BookingForm(request.POST)

        passenger_formset = PassengerFormSet(request.POST)

        payment_form = PaymentForm(request.POST)

        if (
            booking_form.is_valid()
            and passenger_formset.is_valid()
            and payment_form.is_valid()
        ):

            # =====================================
            # 5. PASSENGER VALIDATION
            # =====================================

            passenger_count = sum(
                1
                for data in passenger_formset.cleaned_data
                if data
                and data.get('name')
                and not data.get('DELETE', False)
            )

            expected_count = booking_form.cleaned_data.get(
                'total_passengers'
            )

            # =====================================
            # 6. AMOUNT CALCULATION
            # =====================================

            package_cost = Decimal(
                str(package.package_cost)
            )

            discount = (
                booking_form.cleaned_data.get('discount')
                or Decimal('0.00')
            )

            amount = (
                payment_form.cleaned_data.get('amount')
                or Decimal('0.00')
            )

            total = package_cost * expected_count

            payable_amount = total - discount

            balance = payable_amount - amount

            # =====================================
            # 7. VALIDATION
            # =====================================

            if passenger_count != expected_count:

                messages.error(
                    request,
                    'Passenger count and passenger details must match.'
                )

            elif discount < Decimal('0.00'):

                messages.error(
                    request,
                    'Discount cannot be negative.'
                )

            elif discount > total:

                messages.error(
                    request,
                    'Discount cannot exceed package total.'
                )

            elif amount < Decimal('0.00'):

                messages.error(
                    request,
                    'Payment amount cannot be negative.'
                )

            elif amount > payable_amount:

                messages.error(
                    request,
                    'Payment cannot exceed payable amount.'
                )

            else:

                # =====================================
                # 8. SAVE BOOKING
                # =====================================

                try:

                    with transaction.atomic():

                        booking = booking_form.save(
                            commit=False
                        )

                        # Assign selected package

                        booking.package = package

                        # Always use database package details

                        booking.package_name = package.package_name

                        booking.duration = package.duration

                        booking.package_cost = package.package_cost

                        booking.discount = discount

                        booking.save()

                        # =================================
                        # 9. SAVE PASSENGERS
                        # =================================

                        passenger_formset.instance = booking

                        passenger_formset.save()

                        # =================================
                        # 10. SAVE PAYMENT
                        # =================================

                        if amount > Decimal('0.00'):

                            payment = payment_form.save(
                                commit=False
                            )

                            payment.booking = booking

                            payment.amount = amount

                            payment.save()

                    # =================================
                    # 11. SUCCESS
                    # =================================

                    messages.success(
                        request,
                        'Booking created successfully!'
                    )

                    return redirect(
                        'ticket',
                        pk=booking.pk
                    )

                except Exception:

                    logger.exception(
                        'Booking creation failed'
                    )

                    messages.error(
                        request,
                        'Booking could not be saved. Please try again.'
                    )

    # =====================================
    # 12. GET REQUEST
    # =====================================

    else:

        booking_form = BookingForm(
            initial=package_initial
        )

        passenger_formset = PassengerFormSet()

        payment_form = PaymentForm()

    # =====================================
    # 13. TEMPLATE CONTEXT
    # =====================================

    context = {

        'booking_form': booking_form,

        'passenger_formset': passenger_formset,

        'payment_form': payment_form,

        'package_code': package.package_code,

        'package': package,

    }

    return render(
        request,
        'bookings/booking_form.html',
        context
    )



# =====================================
# 4. TICKET
# =====================================

def ticket(request, pk):

    booking = get_object_or_404(
        Booking.objects.prefetch_related(
            'passengers',
            'payments'
        ),
        pk=pk
    )

    return render(
        request,
        'bookings/ticket.html',
        {
            'booking': booking
        }
    )


# =====================================
# 5. EDIT BOOKING
# =====================================

def edit_booking(request, pk):

    booking = get_object_or_404(
        Booking,
        pk=pk
    )

    passenger_queryset = booking.passengers.exclude(
        name__exact=''
    )

    payment_queryset = booking.payments.filter(
        amount__gt=0
    )

    if request.method == 'POST':

        booking_form = BookingForm(
            request.POST,
            instance=booking
        )

        passenger_formset = EditPassengerFormSet(
            request.POST,
            instance=booking,
            queryset=passenger_queryset
        )

        payment_formset = PaymentFormSet(
            request.POST,
            instance=booking,
            queryset=payment_queryset
        )

        if (
            booking_form.is_valid()
            and passenger_formset.is_valid()
            and payment_formset.is_valid()
        ):

            passenger_count = sum(
                1
                for data in passenger_formset.cleaned_data
                if data
                and data.get('name')
                and not data.get('DELETE', False)
            )

            expected_count = booking_form.cleaned_data[
                'total_passengers'
            ]

            payment_total = sum(
                (
                    data.get('amount') or Decimal('0.00')
                    for data in payment_formset.cleaned_data
                    if data and not data.get('DELETE', False)
                ),
                Decimal('0.00')
            )

            package_total = (
                booking_form.cleaned_data['package_cost']
                * expected_count
            )

            discount = (
                booking_form.cleaned_data.get('discount')
                or Decimal('0.00')
            )

            if passenger_count != expected_count:

                messages.error(
                    request,
                    'Passenger count and passenger details must match.'
                )

            elif discount > package_total:

                messages.error(
                    request,
                    'Discount cannot exceed package total.'
                )

            elif discount + payment_total > package_total:

                messages.error(
                    request,
                    'Payment and discount cannot exceed package total.'
                )

            else:

                try:

                    with transaction.atomic():

                        booking_form.save()

                        passenger_formset.instance = booking

                        passenger_formset.save()

                        payment_formset.instance = booking

                        payment_formset.save()

                    messages.success(
                        request,
                        'Booking updated successfully!'
                    )

                    return redirect(
                        'ticket',
                        pk=booking.pk
                    )

                except Exception as e:

                    messages.error(
                        request,
                        f'Booking update failed: {e}'
                    )

    else:

        booking_form = BookingForm(
            instance=booking
        )

        passenger_formset = EditPassengerFormSet(
            instance=booking,
            queryset=passenger_queryset
        )

        payment_formset = PaymentFormSet(
            instance=booking,
            queryset=payment_queryset
        )

    context = {
        'booking': booking,
        'booking_form': booking_form,
        'passenger_formset': passenger_formset,
        'payment_formset': payment_formset,
    }

    return render(
        request,
        'bookings/edit_booking.html',
        context
    )


# =====================================
# 6. DELETE BOOKING
# =====================================

@require_POST
def delete_booking(request, pk):

    booking = get_object_or_404(
        Booking,
        pk=pk
    )

    with transaction.atomic():

        booking.delete()

    messages.success(
        request,
        'Booking and all related records deleted successfully!'
    )

    return redirect('dashboard')


# =====================================
# 7. ALL BOOKINGS
# =====================================

def all_bookings(request):

    bookings = Booking.objects.all().order_by(
        '-id'
    )

    return render(
        request,
        'bookings/all_bookings.html',
        {
            'bookings': bookings
        }
    )


# =====================================
# 8. ALL PASSENGERS
# =====================================

def all_passengers(request):

    passengers = Passenger.objects.select_related(
        'booking'
    ).all().order_by('-id')

    return render(
        request,
        'bookings/all_passengers.html',
        {
            'passengers': passengers
        }
    )


# =====================================
# 9. MANAGE PACKAGES
# =====================================

def manage_packages(request):

    packages = Package.objects.prefetch_related(
        'images'
    ).all().order_by('-created_at')

    return render(
        request,
        'bookings/manage_packages.html',
        {
            'packages': packages
        }
    )


# =====================================
# 10. SAVE PACKAGE IMAGES
# =====================================

def save_package_images(request, package):

    uploaded_images = request.FILES.getlist(
        'image_files'
    )

    for uploaded_image in uploaded_images:

        PackageImage.objects.create(
            package=package,
            image=uploaded_image
        )

    image_urls = request.POST.get(
        'image_urls',
        ''
    )

    for url in image_urls.splitlines():

        url = url.strip()

        if not url:
            continue

        image_obj = PackageImage(
            package=package,
            image_url=url
        )

        try:

            image_obj.full_clean()

            image_obj.save()

        except ValidationError:

            messages.warning(
                request,
                f'Invalid image URL skipped: {url}'
            )


# =====================================
# 11. ADD PACKAGE
# =====================================

def add_package(request):

    if request.method == 'POST':

        form = PackageForm(
            request.POST
        )

        if form.is_valid():

            package = form.save()

            save_package_images(
                request,
                package
            )

            messages.success(
                request,
                'Package and images added successfully!'
            )

            return redirect('manage_packages')

    else:

        form = PackageForm()

    return render(
        request,
        'bookings/package_form.html',
        {
            'form': form,
            'page_title': 'Add New Package',
            'package': None,
        }
    )


# =====================================
# 12. VIEW PACKAGE
# =====================================

def view_package(request, pk):

    package = get_object_or_404(
        Package.objects.prefetch_related('images'),
        pk=pk
    )

    return render(
        request,
        'bookings/package_detail.html',
        {
            'package': package
        }
    )


# =====================================
# 13. EDIT PACKAGE
# =====================================

def edit_package(request, pk):

    package = get_object_or_404(
        Package,
        pk=pk
    )

    if request.method == 'POST':

        form = PackageForm(
            request.POST,
            instance=package
        )

        if form.is_valid():

            form.save()

            delete_image_ids = request.POST.getlist(
                'delete_images'
            )

            if delete_image_ids:

                package.images.filter(
                    pk__in=delete_image_ids
                ).delete()

            save_package_images(
                request,
                package
            )

            messages.success(
                request,
                'Package and images updated successfully!'
            )

            return redirect('manage_packages')

    else:

        form = PackageForm(
            instance=package
        )

    return render(
        request,
        'bookings/package_form.html',
        {
            'form': form,
            'page_title': 'Edit Package',
            'package': package,
        }
    )


# =====================================
# 14. DELETE PACKAGE
# =====================================

@require_POST
def delete_package(request, pk):

    package = get_object_or_404(
        Package,
        pk=pk
    )

    try:

        package.delete()

        messages.success(
            request,
            'Package deleted successfully!'
        )

    except ProtectedError:

        messages.error(
            request,
            'This package is already used in bookings. '
            'It cannot be deleted.'
        )

    return redirect('manage_packages')


from .models import TourOrder
from .forms import TourOrderForm


# =================================
# CREATE NEW ORDER
# =================================

def create_order(request):

    if request.method == 'POST':

        form = TourOrderForm(request.POST)

        if form.is_valid():

            order = form.save()

            messages.success(
                request,
                'Order saved successfully!'
            )

            return redirect(
                'order_ticket',
                pk=order.pk
            )

    else:

        form = TourOrderForm()

    return render(
        request,
        'bookings/order_form.html',
        {'form': form}
    )


# =================================
# ORDER LIST
# =================================

def order_list(request):

    orders = TourOrder.objects.all()

    return render(
        request,
        'bookings/order_list.html',
        {'orders': orders}
    )


# =================================
# VIEW / PRINT TICKET
# =================================

def order_ticket(request, pk):

    order = get_object_or_404(
        TourOrder,
        pk=pk
    )

    return render(
        request,
        'bookings/order_ticket.html',
        {'order': order}
    )


# =================================
# EDIT ORDER
# =================================

def edit_order(request, pk):

    order = get_object_or_404(
        TourOrder,
        pk=pk
    )

    if request.method == 'POST':

        form = TourOrderForm(
            request.POST,
            instance=order
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Order updated successfully!'
            )

            return redirect(
                'order_ticket',
                pk=order.pk
            )

    else:

        form = TourOrderForm(
            instance=order
        )

    return render(
        request,
        'bookings/order_form.html',
        {
            'form': form,
            'edit_mode': True
        }
    )


# =================================
# DELETE ORDER
# =================================

def delete_order(request, pk):

    order = get_object_or_404(
        TourOrder,
        pk=pk
    )

    if request.method == 'POST':

        order.delete()

        messages.success(
            request,
            'Order deleted successfully!'
        )

    return redirect('order_list')
