from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class FreelancerProfile(models.Model):
    """
    Freelancer profili — sidebar'dagi user info, profile strength va level badge uchun.
    """
    LEVEL_CHOICES = [
        ('new',        'New Seller'),
        ('level_1',    'Level 1 Seller'),
        ('level_2',    'Level 2 Seller'),
        ('top_rated',  'Top Rated Seller'),
    ]

    user            = models.OneToOneField(User, on_delete=models.CASCADE, related_name='freelancer_profile')
    bio             = models.TextField(blank=True)
    avatar          = models.ImageField(upload_to='avatars/', blank=True, null=True)
    level           = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='new')
    response_rate   = models.PositiveSmallIntegerField(default=100,
                          validators=[MinValueValidator(0), MaxValueValidator(100)])  # foizda
    total_earned    = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    skills          = models.ManyToManyField('Skill', blank=True)
    is_available    = models.BooleanField(default=True)
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = 'Freelancer Profile'
        verbose_name_plural = 'Freelancer Profiles'

    def __str__(self):
        return f"{self.user.get_full_name()} — {self.get_level_display()}"

    @property
    def profile_completion(self):
        """Dashboard'dagi 'Profile Strength' progress bar uchun."""
        score = 0
        if self.avatar:
            score += 25
        if self.bio:
            score += 25
        if self.portfolio_items.exists():
            score += 25
        if self.skills.exists():
            score += 25
        return score

    @property
    def initials(self):
        """Sidebar avatar placeholder uchun: 'Sara Kim' → 'SK'."""
        parts = self.user.get_full_name().split()
        return ''.join(p[0].upper() for p in parts[:2]) if parts else 'U'


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class PortfolioItem(models.Model):
    """Freelancer portfolio — create-service va profile sahifasi uchun."""
    freelancer  = models.ForeignKey(FreelancerProfile, on_delete=models.CASCADE, related_name='portfolio_items')
    title       = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image       = models.ImageField(upload_to='portfolio/')
    url         = models.URLField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# ──────────────────────────────────────────────
# SERVICE (Kwork'da "kwork", Fiverr'da "gig")
# ──────────────────────────────────────────────

class Category(models.Model):
    """Create-service formdagi Category select uchun."""
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=10, blank=True)  # emoji

    class Meta:
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class Subcategory(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='subcategories')
    name     = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.category.name} → {self.name}"


class Service(models.Model):
    """
    Freelancer yaratiladigan xizmat.
    Create-service.html formi shu modelga to'g'ridan-to'g'ri map qilinadi.
    """
    STATUS_CHOICES = [
        ('draft',     'Draft'),
        ('active',    'Active'),
        ('paused',    'Paused'),
        ('rejected',  'Rejected'),
    ]

    freelancer  = models.ForeignKey(FreelancerProfile, on_delete=models.CASCADE, related_name='services')
    title       = models.CharField(max_length=80)           # "I will ..." prefixsiz saqlanadi
    category    = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)
    subcategory = models.ForeignKey(Subcategory, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField()
    status      = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    tags        = models.ManyToManyField('Tag', blank=True)
    views_count = models.PositiveIntegerField(default=0)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"I will {self.title}"

    @property
    def starting_price(self):
        """My-services tablesi va service card uchun eng arzon paket narxi."""
        pkg = self.packages.order_by('price').first()
        return pkg.price if pkg else None

    @property
    def avg_rating(self):
        reviews = self.reviews.all()
        if not reviews.exists():
            return None
        return round(sum(r.rating for r in reviews) / reviews.count(), 1)

    @property
    def reviews_count(self):
        return self.reviews.count()


class ServicePackage(models.Model):
    """
    Create-service.html'dagi Basic / Standard / Premium 3-ustunli narx jadvali.
    Har bir Service uchun 1-3 ta paket bo'lishi mumkin.
    """
    PACKAGE_TYPE = [
        ('basic',    'Basic'),
        ('standard', 'Standard'),
        ('premium',  'Premium'),
    ]
    REVISION_CHOICES = [
        (1, '1'), (2, '2'), (3, '3'), (5, '5'), (0, 'Unlimited'),
    ]

    service       = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='packages')
    package_type  = models.CharField(max_length=10, choices=PACKAGE_TYPE)
    price         = models.DecimalField(max_digits=8, decimal_places=2,
                        validators=[MinValueValidator(5)])
    delivery_days = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    revisions     = models.SmallIntegerField(choices=REVISION_CHOICES, default=1)  # 0 = Unlimited
    description   = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('service', 'package_type')
        ordering        = ['price']

    def __str__(self):
        return f"{self.service} [{self.get_package_type_display()}] — ${self.price}"


class ServiceFAQ(models.Model):
    """Create-service.html'dagi FAQ section."""
    service  = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='faqs')
    question = models.CharField(max_length=300)
    answer   = models.TextField()
    order    = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.question


class ServiceImage(models.Model):
    """Create-service.html'dagi Gallery Images upload."""
    service    = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='images')
    image      = models.ImageField(upload_to='services/')
    is_primary = models.BooleanField(default=False)
    order      = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']


class Tag(models.Model):
    """Create-service.html'dagi tag input (up to 5)."""
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


# ──────────────────────────────────────────────
# ORDER
# ──────────────────────────────────────────────

class Order(models.Model):
    """
    Orders.html sahifasidagi barcha tablar (All, Active, Pending, Revision, Completed) shu model.
    """
    STATUS_CHOICES = [
        ('pending',   'Pending'),      # Client buyurtma berdi, freelancer qabul qilmagan
        ('active',    'Active'),       # Freelancer qabul qildi, ish boshlandi
        ('revision',  'Revision'),     # Client qayta ishlash so'radi
        ('completed', 'Completed'),    # Yakunlandi
        ('cancelled', 'Cancelled'),    # Bekor qilindi
    ]

    client      = models.ForeignKey(User, on_delete=models.CASCADE, related_name='client_orders')
    freelancer  = models.ForeignKey(FreelancerProfile, on_delete=models.CASCADE, related_name='orders')
    service     = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='orders')
    package     = models.ForeignKey(ServicePackage, on_delete=models.CASCADE)
    status      = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    amount      = models.DecimalField(max_digits=8, decimal_places=2)
    progress    = models.PositiveSmallIntegerField(default=0,
                      validators=[MaxValueValidator(100)])  # 0-100 foiz
    deadline    = models.DateField()
    notes       = models.TextField(blank=True)              # Client izohi
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"ORD-{self.pk:04d} | {self.service.title[:40]}"

    @property
    def order_id(self):
        """Template'dagi '#ORD-0042' ko'rinishi uchun."""
        return f"#ORD-{self.pk:04d}"


class OrderDelivery(models.Model):
    """Freelancer 'Submit Delivery' bosganida."""
    order      = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='deliveries')
    message    = models.TextField()
    file       = models.FileField(upload_to='deliveries/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Delivery for {self.order}"


# ──────────────────────────────────────────────
# REVIEW
# ──────────────────────────────────────────────

class Review(models.Model):
    """Service detail va dashboard'dagi rating/reviews uchun."""
    service    = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='reviews')
    order      = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='review')
    reviewer   = models.ForeignKey(User, on_delete=models.CASCADE)
    rating     = models.PositiveSmallIntegerField(
                     validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment    = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{'★' * self.rating} — {self.service.title[:30]}"
