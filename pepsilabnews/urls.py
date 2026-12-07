"""
URL configuration for pepsilabnews project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from news.media_views import serve_media
from django.views.generic import TemplateView
from news import urls
from screen import urls as screen_urls

urlpatterns = [
    path('admin/', admin.site.urls),
    path('game/', TemplateView.as_view(template_name='screen/game.html'), name='game'),
    path('', include(urls)),
    path('screen/', include(screen_urls)),
    # Serve uploaded media with HTTP Range support (iOS video needs 206).
    re_path(r'^media/(?P<path>.*)$', serve_media),
]
