from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('auth/login/', views.login_view, name='login'),
    path('auth/register/', views.register_view, name='register'),
    path('auth/logout/', views.logout_view, name='logout'),

    # Main
    path('', views.home, name='home'),
    path('chat/<int:conversation_id>/', views.conversation_view, name='conversation'),
    path('chat/new/', views.new_chat_view, name='new_chat'),
    path('chat/new-group/', views.new_group_view, name='new_group'),
    path('chat/start/<int:user_id>/', views.start_private_chat, name='start_private_chat'),
    path('chat/<int:conversation_id>/info/', views.group_info_view, name='group_info'),

    # Profile
    path('profile/', views.profile_view, name='profile'),

    # AJAX
    path('api/chat/<int:conversation_id>/mark-read/', views.mark_read, name='mark_read'),
    path('api/last-seen/', views.update_last_seen, name='update_last_seen'),
    path('api/search-users/', views.search_users, name='search_users'),
    path('api/unread/', views.unread_count, name='unread_count'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
