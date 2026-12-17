
from django.urls import path
from . import views

urlpatterns = [

    # DASHBOARD
    path(
        '',
        views.dashboard,
        name='dashboard'
    ),

    # BOOKING
    path(
        'new-booking/',
        views.create_booking,
        name='create_booking'
    ),

    path(
        'edit-booking/<int:pk>/',
        views.edit_booking,
        name='edit_booking'
    ),

    path(
        'ticket/<int:pk>/',
        views.ticket,
        name='ticket'
    ),

    path(
        'delete/<int:pk>/',
        views.delete_booking,
        name='delete_booking'
    ),

    path(
        'all-bookings/',
        views.all_bookings,
        name='all_bookings'
    ),

    path(
        'all-passengers/',
        views.all_passengers,
        name='all_passengers'
    ),

    # MANAGE PACKAGES
    path(
        'packages/',
        views.manage_packages,
        name='manage_packages'
    ),

    path(
        'packages/add/',
        views.add_package,
        name='add_package'
    ),

    path(
        'packages/view/<int:pk>/',
        views.view_package,
        name='view_package'
    ),

    path(
        'packages/edit/<int:pk>/',
        views.edit_package,
        name='edit_package'
    ),

    path(
        'packages/delete/<int:pk>/',
        views.delete_package,
        name='delete_package'
    ),

    # FOUR PACKAGE CATEGORY PAGES

    path(
        'packages/upcoming/',
        views.package_category,
        {'category': 'upcoming'},
        name='upcoming_tours'
    ),

    path(
        'packages/international/',
        views.package_category,
        {'category': 'international'},
        name='international_tours'
    ),

    path(
        'packages/domestic/',
        views.package_category,
        {'category': 'domestic'},
        name='domestic_tours'
    ),

    path(
        'packages/pilgrimage/',
        views.package_category,
        {'category': 'pilgrimage'},
        name='pilgrimage_tours'
    ),

     path(
        'new-order/',
        views.create_order,
        name='create_order'
    ),

    path(
        'orders/',
        views.order_list,
        name='order_list'
    ),

    path(
        'order-ticket/<int:pk>/',
        views.order_ticket,
        name='order_ticket'
    ),

    path(
        'edit-order/<int:pk>/',
        views.edit_order,
        name='edit_order'
    ),

    path(
        'delete-order/<int:pk>/',
        views.delete_order,
        name='delete_order'
    ),


]
