from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.db.models import Count, Q
from .models import (
    User, Category, Course, CourseDocument, Comment, 
    Enrollment, Notification, ForumTopic, ForumPost, UserActivity
)


# ==================== CONFIGURATION ADMIN SITE ====================
admin.site.site_header = "E-Learning - Administration"
admin.site.site_title = "E-Learning Admin"
admin.site.index_title = "Tableau de bord de gestion"


# ==================== ADMIN UTILISATEUR ====================
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Administration complète des utilisateurs
    """
    list_display = ['username', 'email', 'get_full_name_display', 'user_type_badge', 
                   'level', 'phone', 'is_active', 'date_joined']
    list_filter = ['user_type', 'level', 'is_active', 'is_staff', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'phone']
    ordering = ['-date_joined']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('user_type', 'phone', 'level', 'avatar', 'bio', 
                      'date_of_birth', 'address')
        }),
        ('Statistiques', {
            'fields': ('last_login_ip', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'last_login_ip']
    
    def get_full_name_display(self, obj):
        return obj.get_full_name()
    get_full_name_display.short_description = 'Nom complet'
    
    def user_type_badge(self, obj):
        colors = {
            'ADMIN': 'red',
            'TEACHER': 'blue',
            'STUDENT': 'green'
        }
        color = colors.get(obj.user_type, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color, obj.get_user_type_display()
        )
    user_type_badge.short_description = 'Type'
    
    actions = ['make_teacher', 'make_student', 'activate_users', 'deactivate_users']
    
    def make_teacher(self, request, queryset):
        queryset.update(user_type='TEACHER')
        self.message_user(request, f"{queryset.count()} utilisateur(s) défini(s) comme enseignant(s).")
    make_teacher.short_description = "Définir comme enseignant"
    
    def make_student(self, request, queryset):
        queryset.update(user_type='STUDENT')
        self.message_user(request, f"{queryset.count()} utilisateur(s) défini(s) comme étudiant(s).")
    make_student.short_description = "Définir comme étudiant"
    
    def activate_users(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f"{queryset.count()} utilisateur(s) activé(s).")
    activate_users.short_description = "Activer les utilisateurs sélectionnés"
    
    def deactivate_users(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"{queryset.count()} utilisateur(s) désactivé(s).")
    deactivate_users.short_description = "Désactiver les utilisateurs sélectionnés"


# ==================== ADMIN CATÉGORIE ====================
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """
    Administration des catégories
    """
    list_display = ['name', 'slug', 'color_preview', 'courses_count', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'courses_count']
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('name', 'slug', 'description')
        }),
        ('Apparence', {
            'fields': ('icon', 'color', 'is_active')
        }),
        ('Statistiques', {
            'fields': ('courses_count', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def color_preview(self, obj):
        return format_html(
            '<div style="width: 50px; height: 20px; background-color: {}; '
            'border: 1px solid #ccc; border-radius: 3px;"></div>',
            obj.color
        )
    color_preview.short_description = 'Couleur'
    
    def courses_count(self, obj):
        count = obj.courses.count()
        url = reverse('admin:e_learning_course_changelist') + f'?category__id__exact={obj.id}'
        return format_html('<a href="{}">{} cours</a>', url, count)
    courses_count.short_description = 'Nombre de cours'


# ==================== INLINE POUR DOCUMENTS ====================
class CourseDocumentInline(admin.TabularInline):
    model = CourseDocument
    extra = 1
    fields = ['title', 'file', 'description', 'download_count']
    readonly_fields = ['download_count']


# ==================== INLINE POUR COMMENTAIRES ====================
class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    fields = ['user', 'content', 'is_approved', 'created_at']
    readonly_fields = ['created_at']
    can_delete = True


# ==================== ADMIN COURS ====================
@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """
    Administration complète des cours
    """
    list_display = ['title', 'level', 'category', 'teacher_link', 'status_badge', 
                   'views_count', 'enrolled_count', 'documents_count', 'created_at']
    list_filter = ['level', 'status', 'category', 'difficulty', 'created_at']
    search_fields = ['title', 'description', 'teacher__username', 'teacher__first_name', 
                    'teacher__last_name']
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    inlines = [CourseDocumentInline, CommentInline]
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('title', 'slug', 'description', 'level', 'category', 'teacher')
        }),
        ('Contenu multimédia', {
            'fields': ('thumbnail', 'video_url')
        }),
        ('Métadonnées', {
            'fields': ('status', 'duration', 'difficulty')
        }),
        ('Statistiques', {
            'fields': ('views_count', 'enrolled_count', 'created_at', 'updated_at', 'published_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['views_count', 'enrolled_count', 'created_at', 'updated_at']
    
    def teacher_link(self, obj):
        url = reverse('admin:e_learning_user_change', args=[obj.teacher.id])
        return format_html('<a href="{}">{}</a>', url, obj.teacher.get_full_name())
    teacher_link.short_description = 'Enseignant'
    
    def status_badge(self, obj):
        colors = {
            'DRAFT': '#FFA500',
            'PUBLISHED': '#28A745',
            'ARCHIVED': '#6C757D'
        }
        color = colors.get(obj.status, '#6C757D')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Statut'
    
    def documents_count(self, obj):
        count = obj.documents.count()
        return format_html('<strong>{}</strong> document(s)', count)
    documents_count.short_description = 'Documents'
    
    actions = ['publish_courses', 'archive_courses', 'draft_courses']
    
    def publish_courses(self, request, queryset):
        from django.utils import timezone
        for course in queryset:
            course.status = 'PUBLISHED'
            if not course.published_at:
                course.published_at = timezone.now()
            course.save()
        self.message_user(request, f"{queryset.count()} cours publié(s).")
    publish_courses.short_description = "Publier les cours sélectionnés"
    
    def archive_courses(self, request, queryset):
        queryset.update(status='ARCHIVED')
        self.message_user(request, f"{queryset.count()} cours archivé(s).")
    archive_courses.short_description = "Archiver les cours sélectionnés"
    
    def draft_courses(self, request, queryset):
        queryset.update(status='DRAFT')
        self.message_user(request, f"{queryset.count()} cours mis en brouillon.")
    draft_courses.short_description = "Mettre en brouillon"


# ==================== ADMIN DOCUMENT ====================
@admin.register(CourseDocument)
class CourseDocumentAdmin(admin.ModelAdmin):
    """
    Administration des documents
    """
    list_display = ['title', 'course_link', 'file_extension_badge', 'file_size_display', 
                   'download_count', 'uploaded_at']
    list_filter = ['uploaded_at']
    search_fields = ['title', 'course__title', 'description']
    date_hierarchy = 'uploaded_at'
    readonly_fields = ['file_size', 'download_count', 'uploaded_at']
    
    def course_link(self, obj):
        url = reverse('admin:e_learning_course_change', args=[obj.course.id])
        return format_html('<a href="{}">{}</a>', url, obj.course.title)
    course_link.short_description = 'Cours'
    
    def file_extension_badge(self, obj):
        ext = obj.get_file_extension()
        colors = {
            'PDF': '#DC3545',
            'DOC': '#007BFF',
            'DOCX': '#007BFF',
            'PPT': '#FFA500',
            'PPTX': '#FFA500'
        }
        color = colors.get(ext, '#6C757D')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 3px; font-size: 11px;">{}</span>',
            color, ext
        )
    file_extension_badge.short_description = 'Type'
    
    def file_size_display(self, obj):
        return f"{obj.get_file_size_mb()} MB"
    file_size_display.short_description = 'Taille'


# ==================== ADMIN COMMENTAIRE ====================
@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """
    Administration des commentaires
    """
    list_display = ['user', 'course', 'content_preview', 'is_approved_badge', 
                   'is_reply', 'created_at']
    list_filter = ['is_approved', 'created_at']
    search_fields = ['content', 'user__username', 'course__title']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'updated_at']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Contenu'
    
    def is_approved_badge(self, obj):
        if obj.is_approved:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Approuvé</span>'
            )
        return format_html(
            '<span style="color: red; font-weight: bold;">✗ En attente</span>'
        )
    is_approved_badge.short_description = 'Statut'
    
    actions = ['approve_comments', 'disapprove_comments', 'delete_selected']
    
    def approve_comments(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f"{queryset.count()} commentaire(s) approuvé(s).")
    approve_comments.short_description = "Approuver les commentaires"
    
    def disapprove_comments(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f"{queryset.count()} commentaire(s) désapprouvé(s).")
    disapprove_comments.short_description = "Désapprouver les commentaires"


# ==================== ADMIN INSCRIPTION ====================
@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    """
    Administration des inscriptions
    """
    list_display = ['student', 'course', 'progress_bar', 'completed_badge', 
                   'enrolled_at', 'completed_at']
    list_filter = ['completed', 'enrolled_at']
    search_fields = ['student__username', 'course__title']
    date_hierarchy = 'enrolled_at'
    readonly_fields = ['enrolled_at', 'completed_at']
    
    def progress_bar(self, obj):
        color = '#28A745' if obj.progress >= 80 else '#FFC107' if obj.progress >= 50 else '#DC3545'
        return format_html(
            '<div style="width: 100px; background-color: #f0f0f0; border-radius: 10px;">'
            '<div style="width: {}%; background-color: {}; padding: 2px 0; text-align: center; '
            'border-radius: 10px; color: white; font-size: 11px;">{}</div></div>',
            obj.progress, color, f'{obj.progress}%'
        )
    progress_bar.short_description = 'Progression'
    
    def completed_badge(self, obj):
        if obj.completed:
            return format_html('<span style="color: green; font-weight: bold;">✓ Terminé</span>')
        return format_html('<span style="color: orange;">En cours</span>')
    completed_badge.short_description = 'État'


# ==================== ADMIN NOTIFICATION ====================
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """
    Administration des notifications
    """
    list_display = ['recipient', 'notification_type', 'title', 'is_read_badge', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['recipient__username', 'title', 'message']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at']
    
    def is_read_badge(self, obj):
        if obj.is_read:
            return format_html('<span style="color: green;">✓ Lu</span>')
        return format_html('<span style="color: orange; font-weight: bold;">● Non lu</span>')
    is_read_badge.short_description = 'Statut'
    
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f"{queryset.count()} notification(s) marquée(s) comme lue(s).")
    mark_as_read.short_description = "Marquer comme lu"
    
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
        self.message_user(request, f"{queryset.count()} notification(s) marquée(s) comme non lue(s).")
    mark_as_unread.short_description = "Marquer comme non lu"


# ==================== ADMIN FORUM ====================
class ForumPostInline(admin.TabularInline):
    model = ForumPost
    extra = 0
    fields = ['author', 'content', 'created_at']
    readonly_fields = ['created_at']


@admin.register(ForumTopic)
class ForumTopicAdmin(admin.ModelAdmin):
    """
    Administration des sujets de forum
    """
    list_display = ['title', 'author', 'course', 'posts_count', 'is_pinned', 
                   'is_locked', 'views_count', 'created_at']
    list_filter = ['is_pinned', 'is_locked', 'created_at']
    search_fields = ['title', 'content', 'author__username']
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_at'
    readonly_fields = ['views_count', 'created_at', 'updated_at']
    
    inlines = [ForumPostInline]
    
    def posts_count(self, obj):
        return obj.posts.count()
    posts_count.short_description = 'Réponses'
    
    actions = ['pin_topics', 'unpin_topics', 'lock_topics', 'unlock_topics']
    
    def pin_topics(self, request, queryset):
        queryset.update(is_pinned=True)
        self.message_user(request, f"{queryset.count()} sujet(s) épinglé(s).")
    pin_topics.short_description = "Épingler les sujets"
    
    def unpin_topics(self, request, queryset):
        queryset.update(is_pinned=False)
        self.message_user(request, f"{queryset.count()} sujet(s) désépinglé(s).")
    unpin_topics.short_description = "Désépingler les sujets"
    
    def lock_topics(self, request, queryset):
        queryset.update(is_locked=True)
        self.message_user(request, f"{queryset.count()} sujet(s) verrouillé(s).")
    lock_topics.short_description = "Verrouiller les sujets"
    
    def unlock_topics(self, request, queryset):
        queryset.update(is_locked=False)
        self.message_user(request, f"{queryset.count()} sujet(s) déverrouillé(s).")
    unlock_topics.short_description = "Déverrouiller les sujets"


@admin.register(ForumPost)
class ForumPostAdmin(admin.ModelAdmin):
    """
    Administration des posts de forum
    """
    list_display = ['author', 'topic', 'content_preview', 'created_at']
    list_filter = ['created_at']
    search_fields = ['content', 'author__username', 'topic__title']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'updated_at']
    
    def content_preview(self, obj):
        return obj.content[:60] + '...' if len(obj.content) > 60 else obj.content
    content_preview.short_description = 'Contenu'


# ==================== ADMIN ACTIVITÉ UTILISATEUR ====================
@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    """
    Administration des activités utilisateurs (statistiques)
    """
    list_display = ['user', 'action', 'course', 'ip_address', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['user__username', 'course__title', 'ip_address']
    date_hierarchy = 'timestamp'
    readonly_fields = ['user', 'action', 'course', 'ip_address', 'user_agent', 'timestamp']
    
    def has_add_permission(self, request):
        return False  # Les activités sont créées automatiquement
    
    def has_change_permission(self, request, obj=None):
        return False  # Les activités ne sont pas modifiables