"""
URLs minimales pour la plateforme de révision intelligente
Projet de soutenance de mémoire - Niveau XXL
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

# URLs principales
urlpatterns = [
    # Interface d'administration Django
    path('admin/', admin.site.urls),
    
    # Application core uniquement
    path('', include('core.urls')),
    
    # Authentification
    path('accounts/', include('django.contrib.auth.urls')),
]

# URLs pour les fichiers média et statiques en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Configuration de l'admin Django
admin.site.site_header = "Plateforme de Révision Intelligente - Administration"
admin.site.site_title = "Admin - Révision Intelligente"
admin.site.index_title = "Tableau de bord de la plateforme"
