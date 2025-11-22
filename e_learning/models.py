from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator
from django.utils.text import slugify
import os


# ==================== MODÈLE UTILISATEUR PERSONNALISÉ ====================
class User(AbstractUser):
    """
    Modèle utilisateur étendu pour gérer les différents types d'utilisateurs
    """
    USER_TYPE_CHOICES = (
        ('ADMIN', 'Super Administrateur'),
        ('TEACHER', 'Enseignant'),
        ('STUDENT', 'Étudiant'),
    )
    
    LEVEL_CHOICES = (
        ('L1', 'Licence 1'),
        ('L2', 'Licence 2'),
        ('L3', 'Licence 3'),
    )
    
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='STUDENT')
    phone = models.CharField(max_length=20, blank=True, null=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    level = models.CharField(max_length=2, choices=LEVEL_CHOICES, blank=True, null=True, 
                            help_text="Niveau d'étude (pour les étudiants)")
    bio = models.TextField(blank=True, null=True, help_text="Biographie/Description")
    date_of_birth = models.DateField(blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    
    # Dates de suivi
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login_ip = models.GenericIPAddressField(blank=True, null=True)
    
    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ['-date_joined']
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.get_user_type_display()})"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}" if self.first_name else self.username
    
    @property
    def is_teacher(self):
        return self.user_type == 'TEACHER'
    
    @property
    def is_student(self):
        return self.user_type == 'STUDENT'
    
    @property
    def is_super_admin(self):
        return self.user_type == 'ADMIN'


# ==================== MODÈLE CATÉGORIE ====================
class Category(models.Model):
    """
    Catégorie de cours (ex: Programmation, Base de données, Réseaux, etc.)
    """
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True, null=True)
    icon = models.CharField(max_length=50, blank=True, null=True, 
                           help_text="Nom de l'icône (ex: 'code', 'database')")
    color = models.CharField(max_length=7, default='#3B82F6', 
                            help_text="Code couleur hexadécimal")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['name']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name


# ==================== MODÈLE COURS ====================
class Course(models.Model):
    """
    Modèle principal pour les cours
    """
    LEVEL_CHOICES = (
        ('L1', 'Licence 1'),
        ('L2', 'Licence 2'),
        ('L3', 'Licence 3'),
    )
    
    STATUS_CHOICES = (
        ('DRAFT', 'Brouillon'),
        ('PUBLISHED', 'Publié'),
        ('ARCHIVED', 'Archivé'),
    )
    
    title = models.CharField(max_length=200, verbose_name="Titre du cours")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    description = models.TextField(verbose_name="Description")
    level = models.CharField(max_length=2, choices=LEVEL_CHOICES, verbose_name="Niveau")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, 
                                 related_name='courses', verbose_name="Catégorie")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, 
                               related_name='courses_taught', 
                               limit_choices_to={'user_type': 'TEACHER'},
                               verbose_name="Enseignant")
    
    # Contenu
    thumbnail = models.ImageField(upload_to='courses/thumbnails/', blank=True, null=True,
                                 verbose_name="Image de couverture")
    video_url = models.URLField(blank=True, null=True, 
                               help_text="URL de la vidéo (YouTube, Vimeo, etc.)")
    
    # Métadonnées
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    duration = models.IntegerField(blank=True, null=True, 
                                   help_text="Durée en heures")
    difficulty = models.CharField(max_length=20, 
                                 choices=[('BEGINNER', 'Débutant'), 
                                         ('INTERMEDIATE', 'Intermédiaire'), 
                                         ('ADVANCED', 'Avancé')],
                                 default='BEGINNER')
    
    # Statistiques
    views_count = models.IntegerField(default=0, verbose_name="Nombre de vues")
    enrolled_count = models.IntegerField(default=0, verbose_name="Nombre d'inscrits")
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name = "Cours"
        verbose_name_plural = "Cours"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['level', 'status']),
            models.Index(fields=['teacher', 'status']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.title} - {self.get_level_display()}"
    
    def increment_views(self):
        """Incrémenter le compteur de vues"""
        self.views_count += 1
        self.save(update_fields=['views_count'])


# ==================== MODÈLE DOCUMENT (PDF/Fichiers) ====================
class CourseDocument(models.Model):
    """
    Documents attachés aux cours (PDF, etc.)
    """
    course = models.ForeignKey(Course, on_delete=models.CASCADE, 
                              related_name='documents')
    title = models.CharField(max_length=200)
    file = models.FileField(
        upload_to='courses/documents/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx', 'ppt', 'pptx'])]
    )
    file_size = models.IntegerField(blank=True, null=True, help_text="Taille en octets")
    description = models.TextField(blank=True, null=True)
    download_count = models.IntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Document"
        verbose_name_plural = "Documents"
        ordering = ['-uploaded_at']
    
    def save(self, *args, **kwargs):
        if self.file:
            self.file_size = self.file.size
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.title} - {self.course.title}"
    
    def get_file_extension(self):
        return os.path.splitext(self.file.name)[1][1:].upper()
    
    def get_file_size_mb(self):
        return round(self.file_size / (1024 * 1024), 2) if self.file_size else 0


# ==================== MODÈLE COMMENTAIRE ====================
class Comment(models.Model):
    """
    Commentaires sur les cours
    """
    course = models.ForeignKey(Course, on_delete=models.CASCADE, 
                              related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE, 
                            related_name='comments')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, 
                              blank=True, null=True, related_name='replies',
                              help_text="Commentaire parent pour les réponses")
    content = models.TextField(verbose_name="Contenu du commentaire")
    is_approved = models.BooleanField(default=True, 
                                     verbose_name="Approuvé")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Commentaire"
        verbose_name_plural = "Commentaires"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['course', 'is_approved']),
        ]
    
    def __str__(self):
        return f"Commentaire de {self.user.username} sur {self.course.title}"
    
    @property
    def is_reply(self):
        return self.parent is not None


# ==================== MODÈLE INSCRIPTION ====================
class Enrollment(models.Model):
    """
    Inscription d'un étudiant à un cours
    """
    student = models.ForeignKey(User, on_delete=models.CASCADE, 
                               related_name='enrollments',
                               limit_choices_to={'user_type': 'STUDENT'})
    course = models.ForeignKey(Course, on_delete=models.CASCADE, 
                              related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    progress = models.IntegerField(default=0, 
                                  help_text="Progression en pourcentage (0-100)")
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name = "Inscription"
        verbose_name_plural = "Inscriptions"
        unique_together = ['student', 'course']
        ordering = ['-enrolled_at']
    
    def __str__(self):
        return f"{self.student.username} - {self.course.title}"


# ==================== MODÈLE NOTIFICATION ====================
class Notification(models.Model):
    """
    Notifications pour les utilisateurs
    """
    NOTIFICATION_TYPES = (
        ('COURSE_NEW', 'Nouveau cours'),
        ('COURSE_UPDATE', 'Cours mis à jour'),
        ('COMMENT_NEW', 'Nouveau commentaire'),
        ('COMMENT_REPLY', 'Réponse à un commentaire'),
        ('SYSTEM', 'Notification système'),
    )
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, 
                                 related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True, null=True,
                           help_text="Lien relatif vers la ressource concernée")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.recipient.username}"


# ==================== MODÈLE FORUM ====================
class ForumTopic(models.Model):
    """
    Sujet de discussion dans le forum
    """
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE, 
                              related_name='forum_topics')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, 
                              related_name='forum_topics', 
                              blank=True, null=True,
                              help_text="Cours lié (optionnel)")
    is_pinned = models.BooleanField(default=False, verbose_name="Épinglé")
    is_locked = models.BooleanField(default=False, verbose_name="Verrouillé")
    views_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Sujet de forum"
        verbose_name_plural = "Sujets de forum"
        ordering = ['-is_pinned', '-updated_at']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.title


class ForumPost(models.Model):
    """
    Réponse/Post dans un sujet de forum
    """
    topic = models.ForeignKey(ForumTopic, on_delete=models.CASCADE, 
                             related_name='posts')
    author = models.ForeignKey(User, on_delete=models.CASCADE, 
                              related_name='forum_posts')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Message de forum"
        verbose_name_plural = "Messages de forum"
        ordering = ['created_at']
    
    def __str__(self):
        return f"Post par {self.author.username} dans {self.topic.title}"


# ==================== MODÈLE STATISTIQUES ====================
class UserActivity(models.Model):
    """
    Suivi de l'activité des utilisateurs pour les statistiques
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, 
                            related_name='activities')
    action = models.CharField(max_length=50, 
                             choices=[
                                 ('LOGIN', 'Connexion'),
                                 ('VIEW_COURSE', 'Consultation cours'),
                                 ('DOWNLOAD', 'Téléchargement'),
                                 ('COMMENT', 'Commentaire'),
                                 ('ENROLL', 'Inscription cours'),
                             ])
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, 
                              blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.CharField(max_length=255, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Activité utilisateur"
        verbose_name_plural = "Activités utilisateurs"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.action} - {self.timestamp}"