#!/usr/bin/env python
"""
Script de gestion Django avec configuration simplifiée
Pour le développement et les tests de SmartEtude
"""

import os
import sys
import warnings
from pathlib import Path

# Configuration de l'environnement
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fiches_revision.settings_simple')

def setup_environment():
    """Configure l'environnement Django"""
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    
    try:
        import django
    except ImportError:
        print("❌ Erreur: Django n'est pas installé.")
        print("💡 Installez Django avec: pip install django")
        sys.exit(1)
    
    if sys.version_info < (3, 8):
        print("❌ Erreur: Python 3.8+ est requis.")
        print(f"💡 Version actuelle: {sys.version}")
        sys.exit(1)
    
    project_root = Path(__file__).resolve().parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

def main():
    """Fonction principale du script manage.py simplifié"""
    try:
        setup_environment()
        
        from django.core.management import execute_from_command_line
        
        # Ajout d'un message informatif
        if len(sys.argv) > 1 and sys.argv[1] == 'runserver':
            print("🚀 Démarrage du serveur avec configuration simplifiée...")
            print("📁 Fichier de configuration: fiches_revision/settings_simple.py")
            print("🔧 Mode: Développement (sans fonctionnalités avancées)")
            print()
        
        execute_from_command_line(sys.argv)
        
    except ImportError as e:
        print(f"❌ Erreur d'import: {e}")
        print("💡 Vérifiez que toutes les dépendances sont installées:")
        print("   pip install -r requirements.txt")
        sys.exit(1)
        
    except Exception as e:
        print(f"❌ Erreur inattendue: {e}")
        print("💡 Vérifiez la configuration du projet")
        sys.exit(1)

if __name__ == '__main__':
    main()
