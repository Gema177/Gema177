from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('test/', views.test_view, name='test'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='login_professional.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('upload/', views.upload_course, name='upload'),
    path('course/<uuid:course_id>/', views.course_detail, name='course_detail'),
    path('course/<uuid:course_id>/summary/', views.generate_summary, name='generate_summary'),
    path('course/<uuid:course_id>/quiz/', views.generate_quiz, name='generate_quiz'),
    path('quiz/<uuid:quiz_id>/', views.quiz_detail, name='quiz_detail'),
    path('quiz/<uuid:quiz_id>/take/', views.take_quiz, name='take_quiz'),
    path('quiz/attempt/<uuid:attempt_id>/results/', views.quiz_results, name='quiz_results'),
    path('accounts/profile/', views.profile, name='profile'),
]


