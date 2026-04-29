from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login_page'),
    path('logout/', views.logout_view, name='logout_view'),
    path('students/', views.students_list, name='students_list'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('groups/', views.groups_list, name='groups_list'),
    path('attendance/', views.attendance_list, name='attendance_list'),
    path('grades/', views.grades_list, name='grades_list'),
    path('subjects/', views.subjects_list, name='subjects_list'),
    path('reviews/', views.reviews_dashboard, name='reviews_dashboard'),
    path('reviews/list/', views.reviews_list, name='reviews_list'),
]
