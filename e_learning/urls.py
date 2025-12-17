from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # ==================== PAGES PUBLIQUES ====================
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),

    # ==================== AUTHENTIFICATION ====================
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Password Reset
    path('password-reset/',
         auth_views.PasswordResetView.as_view(template_name='auth/password_reset.html'),
         name='password_reset'),
    path('password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(template_name='auth/password_reset_done.html'),
         name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(template_name='auth/password_reset_confirm.html'),
         name='password_reset_confirm'),
    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(template_name='auth/password_reset_complete.html'),
         name='password_reset_complete'),

    # ==================== PROFIL ====================
    path('profile/', views.profile, name='profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
    
    # ==================== COURS (CONSULTATION) ====================
    path('courses/', views.courses_list, name='courses_list'),
    path('courses/<slug:slug>/', views.course_detail, name='course_detail'),
    path('courses/<int:course_id>/enroll/', views.enroll_course, name='enroll_course'),
    path('courses/<int:course_id>/comment/', views.add_comment, name='add_comment'),
    path('documents/<int:document_id>/download/', views.download_document, name='download_document'),
    
    # ==================== DASHBOARD ÉTUDIANT ====================
    path('dashboard/', views.dashboard, name='dashboard'),
    path('my-courses/', views.my_courses, name='my_courses'),
    path('enrollments/<int:enrollment_id>/update-progress/', views.update_progress, name='update_progress'),
    
    # ==================== DASHBOARD ENSEIGNANT ====================
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/courses/', views.teacher_courses, name='teacher_courses'),
    path('teacher/courses/create/', views.teacher_course_create, name='teacher_course_create'),
    path('teacher/courses/<int:course_id>/edit/', views.teacher_course_edit, name='teacher_course_edit'),
    path('teacher/courses/<int:course_id>/delete/', views.teacher_course_delete, name='teacher_course_delete'),
    path('teacher/courses/<int:course_id>/add-document/', views.teacher_add_document, name='teacher_add_document'),
    path('teacher/documents/<int:document_id>/delete/', views.teacher_delete_document, name='teacher_delete_document'),
    path('teacher/comments/', views.teacher_comments, name='teacher_comments'),
    path('teacher/comments/<int:comment_id>/toggle/', views.teacher_toggle_comment, name='teacher_toggle_comment'),
    
    # ==================== FORUM ====================
    path('forum/', views.forum_list, name='forum_list'),
    path('forum/create/', views.forum_topic_create, name='forum_topic_create'),
    path('forum/<slug:slug>/', views.forum_topic_detail, name='forum_topic_detail'),
    
    # ==================== NOTIFICATIONS ====================
    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/<int:notification_id>/mark-read/', views.mark_notification_read, name='mark_notification_read'),
    
    # ==================== DASHBOARD ADMIN ====================
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/statistics/', views.admin_statistics, name='admin_statistics'),
    
    # Gestion des utilisateurs
    path('admin-panel/users/', views.admin_users_list, name='admin_users_list'),
    path('admin-panel/users/create/', views.admin_user_create, name='admin_user_create'),
    path('admin-panel/users/<int:user_id>/edit/', views.admin_user_edit, name='admin_user_edit'),
    path('admin-panel/users/<int:user_id>/delete/', views.admin_user_delete, name='admin_user_delete'),
    
    # Gestion des cours
    path('admin-panel/courses/', views.admin_courses_list, name='admin_courses_list'),
    path('admin-panel/courses/<int:course_id>/assign/', views.admin_assign_course, name='admin_assign_course'),
    
    # Gestion des catégories
    path('admin-panel/categories/', views.admin_categories_list, name='admin_categories_list'),
    path('admin-panel/categories/create/', views.admin_category_create, name='admin_category_create'),
    path('admin-panel/categories/<int:category_id>/edit/', views.admin_category_edit, name='admin_category_edit'),
    path('admin-panel/categories/<int:category_id>/delete/', views.admin_category_delete, name='admin_category_delete'),
    
    # ==================== API ENDPOINTS (AJAX) ====================
    path('api/notifications/count/', views.api_unread_notifications_count, name='api_notifications_count'),
    path('api/courses/search/', views.api_search_courses, name='api_search_courses'),
    path('api/courses/<int:course_id>/statistics/', views.api_course_statistics, name='api_course_statistics'),
]