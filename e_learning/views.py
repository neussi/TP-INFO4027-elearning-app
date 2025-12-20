from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.http import JsonResponse, HttpResponseForbidden, FileResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.db.models.functions import TruncDate
from datetime import timedelta
import mimetypes

from .models import (
    User, Course, CourseDocument, Comment, Category,
    Enrollment, Notification, ForumTopic, ForumPost, UserActivity
)
from .forms import (
    UserRegistrationForm, UserLoginForm, UserProfileForm, CustomPasswordChangeForm,
    
    CourseForm, CourseDocumentForm, CommentForm, ForumTopicForm, ForumPostForm,
    AdminUserCreationForm, CategoryForm, CourseSearchForm
)


# ==================== HELPERS ET DÉCORATEURS ====================
def is_teacher(user):
    """Vérifie si l'utilisateur est enseignant"""
    return user.is_authenticated and user.user_type == 'TEACHER'

def is_admin(user):
    """Vérifie si l'utilisateur est super admin"""
    return user.is_authenticated and user.user_type == 'ADMIN'

def is_student(user):
    """Vérifie si l'utilisateur est étudiant"""
    return user.is_authenticated and user.user_type == 'STUDENT'

def log_activity(user, action, course=None, request=None):
    """Enregistre l'activité de l'utilisateur"""
    activity = UserActivity.objects.create(
        user=user,
        action=action,
        course=course,
    )
    if request:
        activity.ip_address = request.META.get('REMOTE_ADDR')
        activity.user_agent = request.META.get('HTTP_USER_AGENT', '')[:255]
        activity.save()
    return activity


# ==================== VUES PUBLIQUES ====================
def home(request):
    """Page d'accueil"""
    # Statistiques générales
    total_courses = Course.objects.filter(status='PUBLISHED').count()
    total_students = User.objects.filter(user_type='STUDENT').count()
    total_teachers = User.objects.filter(user_type='TEACHER').count()
    
    # Cours populaires
    popular_courses = Course.objects.filter(
        status='PUBLISHED'
    ).order_by('-views_count')[:6]
    
    # Cours récents
    recent_courses = Course.objects.filter(
        status='PUBLISHED'
    ).order_by('-created_at')[:6]
    
    # Catégories actives
    categories = Category.objects.filter(is_active=True).annotate(
        course_count=Count('courses', filter=Q(courses__status='PUBLISHED'))
    )[:8]
    
    context = {
        'total_courses': total_courses,
        'total_students': total_students,
        'total_teachers': total_teachers,
        'popular_courses': popular_courses,
        'recent_courses': recent_courses,
        'categories': categories,
    }
    return render(request, 'home.html', context)


def about(request):
    """Page à propos"""
    return render(request, 'about.html')


def contact(request):
    """Page contact"""
    if request.method == 'POST':
        # Logique d'envoi de message (à implémenter)
        messages.success(request, 'Votre message a été envoyé avec succès!')
        return redirect('contact')
    return render(request, 'contact.html')


# ==================== AUTHENTIFICATION ====================
def register(request):
    """Inscription d'un nouvel étudiant"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Bienvenue {user.first_name} ! Votre compte a été créé avec succès.')
            log_activity(user, 'LOGIN', request=request)
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'auth/register.html', {'form': form})


def user_login(request):
    """Connexion utilisateur"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                log_activity(user, 'LOGIN', request=request)
                messages.success(request, f'Bienvenue {user.first_name} !')
                
                # Redirection selon le type d'utilisateur
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                elif user.user_type == 'ADMIN':
                    return redirect('admin_dashboard')
                elif user.user_type == 'TEACHER':
                    return redirect('teacher_dashboard')
                else:
                    return redirect('dashboard')
    else:
        form = UserLoginForm()
    
    return render(request, 'auth/login.html', {'form': form})


@login_required
def user_logout(request):
    """Déconnexion utilisateur"""
    logout(request)
    messages.info(request, 'Vous avez été déconnecté avec succès.')
    return redirect('home')


# ==================== DASHBOARD ÉTUDIANT ====================
@login_required
@user_passes_test(is_student)
def dashboard(request):
    """Dashboard étudiant"""
    user = request.user

    # Récupérer tous les enrollments pour les IDs
    all_enrollments = Enrollment.objects.filter(student=user)
    enrolled_course_ids = all_enrollments.values_list('course_id', flat=True)

    # Cours inscrits (limité à 5 pour l'affichage)
    enrollments = all_enrollments.select_related('course')[:5]

    # Cours recommandés selon le niveau
    recommended_courses = Course.objects.filter(
        status='PUBLISHED',
        level=user.level
    ).exclude(
        id__in=enrolled_course_ids
    )[:6]

    # Notifications non lues
    notifications = Notification.objects.filter(
        recipient=user,
        is_read=False
    ).order_by('-created_at')[:5]

    # Statistiques
    total_enrollments = all_enrollments.count()
    completed_courses = all_enrollments.filter(completed=True).count()

    context = {
        'enrollments': enrollments,
        'recommended_courses': recommended_courses,
        'notifications': notifications,
        'total_enrollments': total_enrollments,
        'completed_courses': completed_courses,
    }
    return render(request, 'student/dashboard.html', context)


@login_required
def profile(request):
    """Profil utilisateur"""
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Votre profil a été mis à jour avec succès.')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=request.user)
    
    return render(request, 'profile.html', {'form': form})


@login_required
def change_password(request):
    """Changement de mot de passe"""
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Votre mot de passe a été modifié avec succès.')
            return redirect('profile')
    else:
        form = CustomPasswordChangeForm(request.user)
    
    return render(request, 'auth/change_password.html', {'form': form})


# ==================== COURS (CONSULTATION) ====================
def courses_list(request):
    """Liste des cours avec filtres et recherche"""
    courses = Course.objects.filter(status='PUBLISHED').select_related(
        'teacher', 'category'
    ).order_by('-created_at')
    
    # Filtres
    level = request.GET.get('level')
    category_id = request.GET.get('category')
    search_query = request.GET.get('q')
    
    if level:
        courses = courses.filter(level=level)
    
    if category_id:
        courses = courses.filter(category_id=category_id)
    
    if search_query:
        courses = courses.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(teacher__first_name__icontains=search_query) |
            Q(teacher__last_name__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(courses, 12)
    page = request.GET.get('page', 1)
    
    try:
        courses = paginator.page(page)
    except PageNotAnInteger:
        courses = paginator.page(1)
    except EmptyPage:
        courses = paginator.page(paginator.num_pages)
    
    # Catégories pour le filtre
    categories = Category.objects.filter(is_active=True)
    
    context = {
        'courses': courses,
        'categories': categories,
        'current_level': level,
        'current_category': category_id,
        'search_query': search_query,
    }
    return render(request, 'courses/list.html', context)


def course_detail(request, slug):
    """Détails d'un cours"""
    course = get_object_or_404(
        Course.objects.select_related('teacher', 'category'),
        slug=slug,
        status='PUBLISHED'
    )
    
    # Incrémenter les vues
    course.increment_views()
    
    # Log l'activité si utilisateur connecté
    if request.user.is_authenticated:
        log_activity(request.user, 'VIEW_COURSE', course, request)
    
    # Vérifier si l'utilisateur est inscrit
    is_enrolled = False
    enrollment = None
    if request.user.is_authenticated and request.user.is_student:
        enrollment = Enrollment.objects.filter(
            student=request.user,
            course=course
        ).first()
        is_enrolled = enrollment is not None
    
    # Documents du cours
    documents = course.documents.all()
    
    # Commentaires approuvés
    comments = course.comments.filter(
        is_approved=True,
        parent__isnull=True
    ).select_related('user').prefetch_related('replies')
    
    # Formulaire de commentaire
    comment_form = CommentForm()
    
    # Cours similaires
    similar_courses = Course.objects.filter(
        status='PUBLISHED',
        level=course.level
    ).exclude(id=course.id)[:4]
    
    context = {
        'course': course,
        'is_enrolled': is_enrolled,
        'enrollment': enrollment,
        'documents': documents,
        'comments': comments,
        'comment_form': comment_form,
        'similar_courses': similar_courses,
    }
    return render(request, 'courses/detail.html', context)


@login_required
@user_passes_test(is_student)
def enroll_course(request, course_id):
    """Inscription à un cours"""
    course = get_object_or_404(Course, id=course_id, status='PUBLISHED')
    
    # Vérifier si déjà inscrit
    enrollment, created = Enrollment.objects.get_or_create(
        student=request.user,
        course=course
    )
    
    if created:
        # Incrémenter le compteur d'inscrits
        course.enrolled_count += 1
        course.save(update_fields=['enrolled_count'])
        
        # Log l'activité
        log_activity(request.user, 'ENROLL', course, request)
        
        # Notification pour l'enseignant
        Notification.objects.create(
            recipient=course.teacher,
            notification_type='COURSE_NEW',
            title='Nouvelle inscription',
            message=f'{request.user.get_full_name()} s\'est inscrit au cours "{course.title}"',
            link=f'/teacher/courses/{course.id}/'
        )
        
        messages.success(request, f'Vous êtes maintenant inscrit au cours "{course.title}"!')
    else:
        messages.info(request, 'Vous êtes déjà inscrit à ce cours.')
    
    return redirect('course_detail', slug=course.slug)


@login_required
def download_document(request, document_id):
    """Téléchargement d'un document"""
    document = get_object_or_404(CourseDocument, id=document_id)
    
    # Vérifier les permissions (inscrit au cours ou enseignant)
    if request.user.is_student:
        if not Enrollment.objects.filter(student=request.user, course=document.course).exists():
            messages.error(request, 'Vous devez être inscrit au cours pour télécharger ce document.')
            return redirect('course_detail', slug=document.course.slug)
    
    # Incrémenter le compteur de téléchargements
    document.download_count += 1
    document.save(update_fields=['download_count'])
    
    # Log l'activité
    log_activity(request.user, 'DOWNLOAD', document.course, request)
    
    # Retourner le fichier
    response = FileResponse(document.file.open('rb'))
    response['Content-Disposition'] = f'attachment; filename="{document.file.name.split("/")[-1]}"'
    return response


@login_required
@require_POST
def add_comment(request, course_id):
    """Ajouter un commentaire"""
    course = get_object_or_404(Course, id=course_id)
    form = CommentForm(request.POST)
    
    if form.is_valid():
        comment = form.save(commit=False)
        comment.course = course
        comment.user = request.user
        
        # Si c'est une réponse
        parent_id = request.POST.get('parent_id')
        if parent_id:
            comment.parent_id = parent_id
        
        comment.save()
        
        # Log l'activité
        log_activity(request.user, 'COMMENT', course, request)
        
        # Notification pour l'enseignant
        Notification.objects.create(
            recipient=course.teacher,
            notification_type='COMMENT_NEW',
            title='Nouveau commentaire',
            message=f'{request.user.get_full_name()} a commenté sur "{course.title}"',
            link=f'/courses/{course.slug}/#comment-{comment.id}'
        )
        
        messages.success(request, 'Votre commentaire a été ajouté avec succès.')
    
    return redirect('course_detail', slug=course.slug)


# ==================== DASHBOARD ENSEIGNANT ====================
@login_required
@user_passes_test(is_teacher)
def teacher_dashboard(request):
    """Dashboard enseignant"""
    teacher = request.user
    
    # Cours de l'enseignant
    courses = Course.objects.filter(teacher=teacher).annotate(
        enrollments_count=Count('enrollments')
    )
    
    # Statistiques
    total_courses = courses.count()
    published_courses = courses.filter(status='PUBLISHED').count()
    total_students = Enrollment.objects.filter(course__teacher=teacher).values('student').distinct().count()
    
    # Commentaires récents sur ses cours
    recent_comments = Comment.objects.filter(
        course__teacher=teacher
    ).select_related('user', 'course').order_by('-created_at')[:5]
    
    # Activités récentes sur ses cours
    recent_activities = UserActivity.objects.filter(
        course__teacher=teacher
    ).select_related('user', 'course').order_by('-timestamp')[:10]
    
    context = {
        'courses': courses[:6],
        'total_courses': total_courses,
        'published_courses': published_courses,
        'total_students': total_students,
        'recent_comments': recent_comments,
        'recent_activities': recent_activities,
    }
    return render(request, 'teacher/dashboard.html', context)


@login_required
@user_passes_test(is_teacher)
def teacher_courses(request):
    """Liste des cours de l'enseignant"""
    courses = Course.objects.filter(
        teacher=request.user
    ).annotate(
        enrollments_count=Count('enrollments'),
        comments_count=Count('comments')
    ).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(courses, 10)
    page = request.GET.get('page')
    courses = paginator.get_page(page)
    
    return render(request, 'teacher/courses_list.html', {'courses': courses})


@login_required
@user_passes_test(is_teacher)
def teacher_course_create(request):
    """Créer un nouveau cours"""
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES)
        if form.is_valid():
            course = form.save(commit=False)
            course.teacher = request.user
            course.save()
            messages.success(request, f'Le cours "{course.title}" a été créé avec succès.')
            return redirect('teacher_course_edit', course_id=course.id)
    else:
        form = CourseForm()
    
    return render(request, 'teacher/course_form.html', {'form': form, 'action': 'Créer'})


@login_required
@user_passes_test(is_teacher)
def teacher_course_edit(request, course_id):
    """Modifier un cours"""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, f'Le cours "{course.title}" a été mis à jour.')
            return redirect('teacher_courses')
    else:
        form = CourseForm(instance=course)
    
    # Documents du cours
    documents = course.documents.all()
    document_form = CourseDocumentForm()
    
    context = {
        'form': form,
        'course': course,
        'documents': documents,
        'document_form': document_form,
        'action': 'Modifier'
    }
    return render(request, 'teacher/course_edit.html', context)


@login_required
@user_passes_test(is_teacher)
@require_POST
def teacher_course_delete(request, course_id):
    """Supprimer un cours"""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    course_title = course.title
    course.delete()
    messages.success(request, f'Le cours "{course_title}" a été supprimé.')
    return redirect('teacher_courses')


@login_required
@user_passes_test(is_teacher)
@require_POST
def teacher_add_document(request, course_id):
    """Ajouter un document à un cours"""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    form = CourseDocumentForm(request.POST, request.FILES)
    
    if form.is_valid():
        document = form.save(commit=False)
        document.course = course
        document.save()
        messages.success(request, 'Document ajouté avec succès.')
    else:
        messages.error(request, 'Erreur lors de l\'ajout du document.')
    
    return redirect('teacher_course_edit', course_id=course.id)


@login_required
@user_passes_test(is_teacher)
@require_POST
def teacher_delete_document(request, document_id):
    """Supprimer un document"""
    document = get_object_or_404(CourseDocument, id=document_id)
    
    # Vérifier que le document appartient à un cours de l'enseignant
    if document.course.teacher != request.user:
        return HttpResponseForbidden()
    
    course_id = document.course.id
    document.delete()
    messages.success(request, 'Document supprimé avec succès.')
    return redirect('teacher_course_edit', course_id=course_id)


@login_required
@user_passes_test(is_teacher)
def teacher_comments(request):
    """Gestion des commentaires"""
    comments = Comment.objects.filter(
        course__teacher=request.user
    ).select_related('user', 'course').order_by('-created_at')
    
    # Pagination
    paginator = Paginator(comments, 20)
    page = request.GET.get('page')
    comments = paginator.get_page(page)
    
    return render(request, 'teacher/comments.html', {'comments': comments})


@login_required
@user_passes_test(is_teacher)
@require_POST
def teacher_toggle_comment(request, comment_id):
    """Approuver/Désapprouver un commentaire"""
    comment = get_object_or_404(Comment, id=comment_id)
    
    # Vérifier les permissions
    if comment.course.teacher != request.user:
        return HttpResponseForbidden()
    
    comment.is_approved = not comment.is_approved
    comment.save()
    
    status = 'approuvé' if comment.is_approved else 'désapprouvé'
    messages.success(request, f'Commentaire {status}.')
    
    return redirect('teacher_comments')


# ==================== FORUM ====================
@login_required
def forum_list(request):
    """Liste des sujets du forum"""
    topics = ForumTopic.objects.all().select_related('author').annotate(
        posts_count=Count('posts')
    ).order_by('-is_pinned', '-updated_at')
    
    # Pagination
    paginator = Paginator(topics, 15)
    page = request.GET.get('page')
    topics = paginator.get_page(page)
    
    return render(request, 'forum/list.html', {'topics': topics})


@login_required
def forum_topic_detail(request, slug):
    """Détails d'un sujet de forum"""
    topic = get_object_or_404(ForumTopic, slug=slug)
    
    # Incrémenter les vues
    topic.views_count += 1
    topic.save(update_fields=['views_count'])
    
    # Posts du sujet
    posts = topic.posts.select_related('author').order_by('created_at')
    
    # Formulaire de réponse
    if request.method == 'POST' and not topic.is_locked:
        form = ForumPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.topic = topic
            post.author = request.user
            post.save()
            
            # Mettre à jour la date du topic
            topic.updated_at = timezone.now()
            topic.save(update_fields=['updated_at'])
            
            messages.success(request, 'Votre réponse a été ajoutée.')
            return redirect('forum_topic_detail', slug=topic.slug)
    else:
        form = ForumPostForm()
    
    context = {
        'topic': topic,
        'posts': posts,
        'form': form,
    }
    return render(request, 'forum/detail.html', context)


@login_required
def forum_topic_create(request):
    """Créer un nouveau sujet de forum"""
    if request.method == 'POST':
        form = ForumTopicForm(request.POST)
        if form.is_valid():
            topic = form.save(commit=False)
            topic.author = request.user
            topic.save()
            messages.success(request, 'Votre sujet a été créé avec succès.')
            return redirect('forum_topic_detail', slug=topic.slug)
    else:
        form = ForumTopicForm()
    
    return render(request, 'forum/create.html', {'form': form})


# ==================== NOTIFICATIONS ====================
@login_required
def notifications_list(request):
    """Liste des notifications"""
    notifications = Notification.objects.filter(
        recipient=request.user
    ).order_by('-created_at')
    
    # Marquer comme lues
    notifications.filter(is_read=False).update(is_read=True)
    
    # Pagination
    paginator = Paginator(notifications, 20)
    page = request.GET.get('page')
    notifications = paginator.get_page(page)
    
    return render(request, 'notifications.html', {'notifications': notifications})


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    """Marquer une notification comme lue"""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.is_read = True
    notification.save()
    return JsonResponse({'status': 'success'})


# ==================== DASHBOARD ADMIN ====================
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """Dashboard super administrateur"""
    # Statistiques générales
    total_users = User.objects.count()
    total_students = User.objects.filter(user_type='STUDENT').count()
    total_teachers = User.objects.filter(user_type='TEACHER').count()
    total_courses = Course.objects.count()
    
    # Activités récentes
    recent_activities = UserActivity.objects.select_related(
        'user', 'course'
    ).order_by('-timestamp')[:20]
    
    # Nouveaux utilisateurs (7 derniers jours)
    week_ago = timezone.now() - timedelta(days=7)
    new_users = User.objects.filter(date_joined__gte=week_ago).count()
    
    context = {
        'total_users': total_users,
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_courses': total_courses,
        'new_users': new_users,
        'recent_activities': recent_activities,
    }
    return render(request, 'admin_panel/dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def admin_users_list(request):
    """Liste des utilisateurs"""
    users = User.objects.all().order_by('-date_joined')
    
    # Filtres
    user_type = request.GET.get('type')
    if user_type:
        users = users.filter(user_type=user_type)
    
    # Pagination
    paginator = Paginator(users, 20)
    page = request.GET.get('page')
    users = paginator.get_page(page)
    
    return render(request, 'admin_panel/users_list.html', {'users': users})


@login_required
@user_passes_test(is_admin)
def admin_user_create(request):
    """Créer un utilisateur"""
    if request.method == 'POST':
        form = AdminUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Utilisateur {user.username} créé avec succès.')
            return redirect('admin_users_list')
    else:
        form = AdminUserCreationForm()
    
    return render(request, 'admin_panel/user_form.html', {'form': form, 'action': 'Créer'})


@login_required
@user_passes_test(is_admin)
def admin_user_edit(request, user_id):
    """Modifier un utilisateur"""
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Utilisateur {user.username} modifié avec succès.')
            return redirect('admin_users_list')
    else:
        form = UserProfileForm(instance=user)
    
    return render(request, 'admin_panel/user_form.html', {'form': form, 'action': 'Modifier', 'edit_user': user})


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_user_delete(request, user_id):
    """Supprimer un utilisateur"""
    user = get_object_or_404(User, id=user_id)
    
    if user == request.user:
        messages.error(request, 'Vous ne pouvez pas supprimer votre propre compte.')
    else:
        username = user.username
        user.delete()
        messages.success(request, f'Utilisateur {username} supprimé.')
    
    return redirect('admin_users_list')


@login_required
@user_passes_test(is_admin)
def admin_courses_list(request):
    """Liste des cours (admin)"""
    courses = Course.objects.select_related('teacher').order_by('-created_at')
    
    # Pagination
    paginator = Paginator(courses, 20)
    page = request.GET.get('page')
    courses = paginator.get_page(page)
    
    return render(request, 'admin_panel/courses_list.html', {'courses': courses})


@login_required
@user_passes_test(is_admin)
def admin_assign_course(request, course_id):
    """Assigner un cours à un enseignant"""
    course = get_object_or_404(Course, id=course_id)
    
    if request.method == 'POST':
        teacher_id = request.POST.get('teacher_id')
        if teacher_id:
            teacher = get_object_or_404(User, id=teacher_id, user_type='TEACHER')
            course.teacher = teacher
            course.save()
            messages.success(request, f'Cours assigné à {teacher.get_full_name()}.')
            return redirect('admin_courses_list')
    
    teachers = User.objects.filter(user_type='TEACHER')
    return render(request, 'admin_panel/assign_course.html', {'course': course, 'teachers': teachers})


@login_required
@user_passes_test(is_admin)
def admin_statistics(request):
    """Statistiques détaillées"""
    from django.db.models import Count, Q
    from datetime import datetime, timedelta
    
    # Statistiques par niveau
    stats_by_level = Course.objects.values('level').annotate(
        count=Count('id'),
        published=Count('id', filter=Q(status='PUBLISHED'))
    )
    
    # Activités par type (7 derniers jours)
    week_ago = timezone.now() - timedelta(days=7)
    activities_by_type = UserActivity.objects.filter(
        timestamp__gte=week_ago
    ).values('action').annotate(count=Count('id'))
    
    # Inscriptions par mois (6 derniers mois)
    six_months_ago = timezone.now() - timedelta(days=180)
    enrollments_by_month = Enrollment.objects.filter(
        enrolled_at__gte=six_months_ago
    ).extra(
        select={'month': "strftime('%%Y-%%m', enrolled_at)"}
    ).values('month').annotate(count=Count('id')).order_by('month')
    
    # Top 10 cours les plus vus
    top_courses = Course.objects.filter(
        status='PUBLISHED'
    ).order_by('-views_count')[:10]
    
    # Enseignants les plus actifs
    top_teachers = User.objects.filter(
        user_type='TEACHER'
    ).annotate(
        courses_count=Count('courses_taught')
    ).order_by('-courses_count')[:10]
    
    context = {
        'stats_by_level': stats_by_level,
        'activities_by_type': activities_by_type,
        'enrollments_by_month': enrollments_by_month,
        'top_courses': top_courses,
        'top_teachers': top_teachers,
    }
    return render(request, 'admin_panel/statistics.html', context)


# ==================== CATÉGORIES ====================
@login_required
@user_passes_test(is_admin)
def admin_categories_list(request):
    """Liste des catégories"""
    categories = Category.objects.annotate(
        courses_count=Count('courses')
    ).order_by('name')
    
    return render(request, 'admin_panel/categories_list.html', {'categories': categories})


@login_required
@user_passes_test(is_admin)
def admin_category_create(request):
    """Créer une catégorie"""
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Catégorie "{category.name}" créée avec succès.')
            return redirect('admin_categories_list')
    else:
        form = CategoryForm()
    
    return render(request, 'admin_panel/category_form.html', {'form': form, 'action': 'Créer'})


@login_required
@user_passes_test(is_admin)
def admin_category_edit(request, category_id):
    """Modifier une catégorie"""
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f'Catégorie "{category.name}" modifiée avec succès.')
            return redirect('admin_categories_list')
    else:
        form = CategoryForm(instance=category)
    
    return render(request, 'admin_panel/category_form.html', {'form': form, 'action': 'Modifier', 'category': category})


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_category_delete(request, category_id):
    """Supprimer une catégorie"""
    category = get_object_or_404(Category, id=category_id)
    
    if category.courses.exists():
        messages.error(request, f'Impossible de supprimer la catégorie "{category.name}" car elle contient des cours.')
    else:
        category_name = category.name
        category.delete()
        messages.success(request, f'Catégorie "{category_name}" supprimée.')
    
    return redirect('admin_categories_list')


# ==================== MY COURSES (ÉTUDIANT) ====================
@login_required
@user_passes_test(is_student)
def my_courses(request):
    """Mes cours (étudiant)"""
    enrollments = Enrollment.objects.filter(
        student=request.user
    ).select_related('course', 'course__teacher').order_by('-enrolled_at')
    
    # Pagination
    paginator = Paginator(enrollments, 12)
    page = request.GET.get('page')
    enrollments = paginator.get_page(page)
    
    return render(request, 'student/my_courses.html', {'enrollments': enrollments})


@login_required
@user_passes_test(is_student)
@require_POST
def update_progress(request, enrollment_id):
    """Mettre à jour la progression d'un cours"""
    enrollment = get_object_or_404(Enrollment, id=enrollment_id, student=request.user)
    
    progress = int(request.POST.get('progress', 0))
    if 0 <= progress <= 100:
        enrollment.progress = progress
        
        # Si 100%, marquer comme complété
        if progress == 100 and not enrollment.completed:
            enrollment.completed = True
            enrollment.completed_at = timezone.now()
            messages.success(request, f'Félicitations ! Vous avez terminé le cours "{enrollment.course.title}".')
        
        enrollment.save()
        return JsonResponse({'status': 'success', 'progress': progress})
    
    return JsonResponse({'status': 'error'}, status=400)


# ==================== API ENDPOINTS (AJAX) ====================
@login_required
def api_unread_notifications_count(request):
    """Nombre de notifications non lues"""
    count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).count()
    return JsonResponse({'count': count})


@login_required
def api_search_courses(request):
    """Recherche de cours (autocomplete)"""
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    courses = Course.objects.filter(
        Q(title__icontains=query) | Q(description__icontains=query),
        status='PUBLISHED'
    ).values('id', 'title', 'slug', 'level')[:10]
    
    return JsonResponse({'results': list(courses)})


@login_required
@user_passes_test(is_teacher)
def api_course_statistics(request, course_id):
    """Statistiques d'un cours (pour l'enseignant)"""
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    # Statistiques d'inscription
    enrollments = Enrollment.objects.filter(course=course)
    total_enrolled = enrollments.count()
    completed = enrollments.filter(completed=True).count()
    in_progress = total_enrolled - completed
    
    # Progression moyenne
    avg_progress = enrollments.aggregate(Avg('progress'))['progress__avg'] or 0
    
    # Vues par jour (7 derniers jours)
    week_ago = timezone.now() - timedelta(days=7)
    views_by_day = UserActivity.objects.filter(
        course=course,
        action='VIEW_COURSE',
        timestamp__gte=week_ago
    ).extra(
        select={'day': "date(timestamp)"}
    ).values('day').annotate(count=Count('id')).order_by('day')
    
    data = {
        'total_enrolled': total_enrolled,
        'completed': completed,
        'in_progress': in_progress,
        'avg_progress': round(avg_progress, 2),
        'views_by_day': list(views_by_day),
        'total_views': course.views_count,
        'total_comments': course.comments.count(),
    }
    
    return JsonResponse(data)


# ==================== ERREURS ====================
def error_404(request, exception):
    """Page 404"""
    return render(request, 'errors/404.html', status=404)


def error_500(request):
    """Page 500"""
    return render(request, 'errors/500.html', status=500)


def error_403(request, exception):
    """Page 403"""
    return render(request, 'errors/403.html', status=403)