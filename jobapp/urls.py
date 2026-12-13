from django.urls import path
from . import views

urlpatterns = [

    # USER ROUTES
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('recommendations/', views.recommend_jobs, name='recommend_jobs'),

    # USER JOB ROUTES
    path('save-job/<int:job_id>/', views.save_job, name='save_job'),

    path(
        'saved-jobs/',
        views.saved_jobs,
        name='saved_jobs'
    ),

    path(
        'remove-saved-job/<int:saved_job_id>/',
        views.remove_saved_job,
        name='remove_saved_job'
    ),

    path('apply-job/<int:job_id>/', views.apply_job, name='apply_job'),
    path('my-applications/', views.my_applications, name='my_applications'),

    # COMPANY ROUTES
    path('company/register/', views.company_register, name='company_register'),
    path('company/login/', views.company_login, name='company_login'),
    path('company/dashboard/', views.company_dashboard, name='company_dashboard'),
    path('company/profile/', views.company_profile, name='company_profile'),
    path('company/post-job/', views.company_post_job, name='company_post_job'),

    path(
        'company/jobs/<int:job_id>/applicants/',
        views.company_job_applicants,
        name='company_job_applicants'
    ),

    path(
        'company/applications/<int:application_id>/status/',
        views.company_update_application,
        name='company_update_application'
    ),

    # REST API ROUTES
    path('api/jobs/', views.job_list_api, name='job_list_api'),

    path('api/jobs/<int:id>/', views.job_detail_api, name='job_detail_api'),

    path('api/jobs/create/', views.create_job_api, name='create_job_api'),

    path('api/jobs/update/<int:id>/', views.update_job_api, name='update_job_api'),

    path(
        'api/jobs/partial-update/<int:id>/',
        views.partial_update_job_api,
        name='partial_update_job_api'
    ),

    path('api/jobs/delete/<int:id>/', views.delete_job_api, name='delete_job_api'),

    # TOKEN LOGIN
    path('api/login/', views.login_api, name='login_api'),
    path('api/logout/', views.logout_api, name='logout_api'),

    path(
    'company/edit-job/<int:job_id>/',
    views.company_edit_job,
    name='company_edit_job'
),

path(
    'company/delete-job/<int:job_id>/',
    views.company_delete_job,
    name='company_delete_job'
),

]