from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.utils.text import slugify
from decimal import Decimal
import secrets


# =====================================
# PACKAGE CATEGORY PREFIX
# =====================================

PACKAGE_CATEGORY_PREFIX = {
    'INTERNATIONAL TOURS': 'GTIN',
    'DOMESTIC TOURS': 'GTD',
    'PILGRIMAGE TOURS': 'GTP',
    'UPCOMING TOURS': 'GTUP',
}


# =====================================
# 1. PACKAGE MODEL
# =====================================

class Package(models.Model):

    PACKAGE_CATEGORY_CHOICES = [
        ('UPCOMING TOURS', 'UPCOMING TOURS'),
        ('INTERNATIONAL TOURS', 'INTERNATIONAL TOURS'),
        ('DOMESTIC TOURS', 'DOMESTIC TOURS'),
        ('PILGRIMAGE TOURS', 'PILGRIMAGE TOURS'),
    ]

    package_category = models.CharField(
        max_length=50,
        choices=PACKAGE_CATEGORY_CHOICES,
        default='UPCOMING TOURS'
    )

    package_code = models.CharField(
        max_length=50,
        unique=True,
        blank=True,
        default=''
    )

    place_code = models.CharField(
        max_length=30,
        blank=True,
        default=''
    )

    package_name = models.CharField(
        max_length=200
    )

    duration = models.CharField(
        max_length=100
    )

    package_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01'))
        ]
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def save(self, *args, **kwargs):

        prefix = PACKAGE_CATEGORY_PREFIX.get(
            self.package_category,
            'GT'
        )

        # Generate place code if empty
        if not self.place_code:
            self.place_code = (
                slugify(self.package_name)
                .replace('-', '')
                .upper()[:30]
            )

        else:
            self.place_code = (
                self.place_code.strip()
                .replace(' ', '')
                .upper()
            )

        # Generate unique package code
        base_code = f'{prefix}-{self.place_code}'
        new_code = base_code
        counter = 2

        while Package.objects.filter(
            package_code=new_code
        ).exclude(pk=self.pk).exists():

            new_code = f'{base_code}-{counter}'
            counter += 1

        self.package_code = new_code

        # Include generated fields when update_fields is used
        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields'])
            kwargs['update_fields'].update([
                'package_code',
                'place_code'
            ])

        super().save(*args, **kwargs)

    @property
    def card_image(self):

        package_image = self.images.order_by('id').first()

        if package_image:

            if package_image.image:
                return package_image.image.url

            if package_image.image_url:
                return package_image.image_url

        return ''

    def __str__(self):

        return f'{self.package_code} - {self.package_name}'

    class Meta:
        ordering = ['package_name']


# =====================================
# 2. PACKAGE IMAGES MODEL
# =====================================

class PackageImage(models.Model):

    package = models.ForeignKey(
        Package,
        on_delete=models.CASCADE,
        related_name='images'
    )

    image = models.ImageField(
        upload_to='packages/',
        blank=True,
        null=True
    )

    image_url = models.URLField(
        max_length=1000,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):

        return f'{self.package.package_name} Image'

    class Meta:
        ordering = ['id']


# =====================================
# 3. BOOKING MODEL
# =====================================

class Booking(models.Model):

    pnr = models.CharField(
        max_length=20,
        unique=True,
        blank=True
    )

    receipt_no = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        editable=False
    )

    package_name = models.CharField(
        max_length=200
    )

    duration = models.CharField(
        max_length=100,
        blank=True
    )

    boarding = models.CharField(
        max_length=200
    )

    boarding_date = models.DateField()

    departure_time = models.TimeField()

    booking_date = models.DateField(
        default=timezone.localdate
    )

    package_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01'))
        ]
    )

    total_passengers = models.PositiveIntegerField(
        validators=[
            MinValueValidator(1)
        ]
    )

    address = models.TextField(
        blank=True
    )

    discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    STATUS_CHOICES = [
        ('CONFIRMED', 'Confirmed'),
        ('PENDING', 'Pending'),
        ('CANCELLED', 'Cancelled'),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='CONFIRMED'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    package = models.ForeignKey(
        Package,
        on_delete=models.PROTECT,
        related_name='bookings',
        null=True,
        blank=True
    )

    # AUTOMATIC PNR AND RECEIPT NUMBER

    def save(self, *args, **kwargs):

        if not self.pnr:

            while True:

                new_pnr = str(
                    secrets.randbelow(900000) + 100000
                )

                if not Booking.objects.filter(
                    pnr=new_pnr
                ).exists():

                    self.pnr = new_pnr
                    break

        if not self.pk:

            super().save(*args, **kwargs)

            if not self.receipt_no:

                self.receipt_no = f'{self.pk:03d}'

                super().save(
                    update_fields=['receipt_no']
                )

        else:

            super().save(*args, **kwargs)

    # PACKAGE TOTAL

    @property
    def total(self):

        return (
            self.package_cost *
            self.total_passengers
        )

    # TOTAL AMOUNT PAID

    @property
    def amount_paid(self):

        return self.payments.aggregate(
            total=models.Sum('amount')
        )['total'] or Decimal('0.00')

    # BALANCE

    @property
    def balance(self):

        return self.total - self.amount_paid

    def __str__(self):

        return f'{self.pnr} - {self.package_name}'

    class Meta:
        ordering = ['-created_at']


# =====================================
# 4. PASSENGER MODEL
# =====================================

class Passenger(models.Model):

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='passengers'
    )

    name = models.CharField(
        max_length=100
    )

    age = models.PositiveIntegerField()

    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]

    gender = models.CharField(
        max_length=1,
        choices=GENDER_CHOICES
    )

    mobile = models.CharField(
        max_length=15
    )

    def __str__(self):

        return self.name

    class Meta:
        ordering = ['id']


# =====================================
# 5. PAYMENT MODEL
# =====================================

class Payment(models.Model):

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01'))
        ]
    )

    PAYMENT_MODE_CHOICES = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
        ('BANK', 'Bank Transfer'),
    ]

    payment_mode = models.CharField(
        max_length=20,
        choices=PAYMENT_MODE_CHOICES,
        default='CASH'
    )

    payment_id = models.CharField(
        max_length=100,
        blank=True
    )

    payment_date = models.DateTimeField(
        default=timezone.now
    )

    description = models.CharField(
        max_length=255,
        blank=True
    )

    def __str__(self):

        return f'{self.booking.pnr} - Rs.{self.amount}'

    class Meta:
        ordering = ['-payment_date']

class TourOrder(models.Model):

    # MANUAL ORDER NUMBER
    order_number = models.CharField(
        max_length=30,
        unique=True
    )

    # CUSTOMER DETAILS
    order_date = models.DateField()

    customer_details = models.TextField()

    phone = models.CharField(
        max_length=15
    )

    # JOURNEY DETAILS
    journey_date = models.DateField()

    journey_time = models.TimeField()

    from_location = models.CharField(
        max_length=200
    )

    to_location = models.CharField(
        max_length=200
    )

    completing_date = models.DateField()

    completing_time = models.TimeField()

    passengers = models.PositiveIntegerField()

    # PAYMENT DETAILS - MANUAL ENTRY
    fixed_rent = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    permit_charge = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    advance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.order_number

    class Meta:
        ordering = ['-created_at']

