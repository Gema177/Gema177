"""
Vues pour les fonctionnalités IA avancées de SmartEtude
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.core.cache import cache
import json
from .models import Course, Quiz, Question
from .ai_enhanced import SmartEtudeAI, get_ai_summary, get_ai_quiz, chat_with_ai, get_study_plan, get_ai_summary_with_translation


@login_required
def ai_summary_view(request, course_id):
    """Vue unifiée pour générer un résumé (simple ou IA) d'un cours"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    
    if request.method == 'POST':
        try:
            # Gérer les données JSON
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
            
            summary_type = data.get('summary_type', 'simple')
            
            if summary_type == 'simple':
                # Résumé simple sans IA
                from .utils import summarize_text_locally
                summary_text = summarize_text_locally(course.extracted_text)
                
                result = {
                    'success': True,
                    'summary': summary_text,
                    'summary_data': {
                        'word_count': len(summary_text.split()),
                        'reading_time': max(1, len(summary_text.split()) // 200),
                        'difficulty': 'intermediate',
                        'language': 'french',
                        'type': 'simple'
                    }
                }
            else:
                # Résumé IA avec ChatGPT
                level = data.get('level', 'intermediate')
                model = data.get('model', 'gpt-3.5-turbo')
                language = data.get('language', 'french')
                max_length = int(data.get('max_length', 500))
                
                # Vérifier le cache
                cache_key = f"ai_summary_{course_id}_{level}_{model}_{language}_{max_length}"
                cached_result = cache.get(cache_key)
                
                if cached_result:
                    result = cached_result
                else:
                    # Générer le résumé IA avec traduction
                    result = get_ai_summary_with_translation(
                        course.extracted_text, 
                        level, 
                        model, 
                        language, 
                        max_length
                    )
                    
                    # Mettre en cache pour 1 heure
                    if result.get('success'):
                        cache.set(cache_key, result, 3600)
            
            # Retourner JSON pour AJAX
            if request.content_type == 'application/json':
                return JsonResponse(result)
            
            # Retourner template pour POST classique
            if result.get('success'):
                messages.success(request, 'Résumé généré avec succès !')
                return render(request, 'ai_summary_result.html', {
                    'course': course,
                    'result': result,
                    'success': True,
                    'summary_data': result.get('summary_data', {}),
                    'model_used': data.get('model', 'simple')
                })
            else:
                messages.error(request, f'Erreur : {result.get("error", "Erreur inconnue")}')
                
        except Exception as e:
            error_result = {'success': False, 'error': str(e)}
            if request.content_type == 'application/json':
                return JsonResponse(error_result)
            messages.error(request, f'Erreur : {str(e)}')
    
    return render(request, 'ai_summary_unified.html', {
        'course': course
    })


@login_required
def ai_quiz_view(request, course_id):
    """Vue pour générer un quiz IA pratique"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    
    if request.method == 'POST':
        num_questions = int(request.POST.get('num_questions', 5))
        difficulty = request.POST.get('difficulty', 'medium')
        model = request.POST.get('model', 'gpt-3.5-turbo')
        question_types = request.POST.getlist('question_types')
        
        if not question_types:
            question_types = ['multiple_choice', 'true_false']
        
        # Vérifier le cache
        cache_key = f"ai_quiz_{course_id}_{num_questions}_{difficulty}_{model}"
        cached_result = cache.get(cache_key)
        
        if cached_result:
            result = cached_result
        else:
            # Générer le quiz IA
            result = get_ai_quiz(course.extracted_text, num_questions, difficulty, model)
            
            # Mettre en cache pour 2 heures
            if result.get('success'):
                cache.set(cache_key, result, 7200)
        
        if result.get('success'):
            # Créer le quiz dans la base de données
            quiz = Quiz.objects.create(
                title=f"Quiz IA - {course.title}",
                description=f"Quiz généré par IA ({difficulty})",
                course=course,
                user=request.user
            )
            
            # Créer les questions
            for i, q_data in enumerate(result['questions']):
                question = Question.objects.create(
                    quiz=quiz,
                    question_text=q_data.get('question_text', q_data.get('question', '')),
                    question_type=q_data.get('question_type', 'multiple_choice'),
                    correct_answer=q_data.get('correct_answer', ''),
                    explanation=q_data.get('explanation', ''),
                    order=i + 1
                )
                
                # Ajouter les options si c'est un QCM
                if q_data.get('question_type') == 'multiple_choice' and q_data.get('options'):
                    question.options = q_data['options']
                    question.save()
            
            messages.success(request, f'Quiz IA généré avec succès ! {len(result["questions"])} questions créées.')
            return redirect('quiz_detail', quiz_id=quiz.id)
        else:
            messages.error(request, f'Erreur lors de la génération du quiz : {result.get("error", "Erreur inconnue")}')
    
    return render(request, 'ai_quiz_form.html', {
        'course': course,
        'models': SmartEtudeAI.GPT_MODELS if hasattr(SmartEtudeAI, 'GPT_MODELS') else {}
    })


@login_required
def ai_chat_view(request, course_id):
    """Vue pour le chat IA avec le contenu du cours"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    
    if request.method == 'POST':
        question = request.POST.get('question', '').strip()
        model = request.POST.get('model', 'gpt-3.5-turbo')
        
        if not question:
            return JsonResponse({'success': False, 'error': 'Veuillez poser une question'})
        
        # Générer la réponse IA
        result = chat_with_ai(course.extracted_text, question, model)
        
        return JsonResponse(result)
    
    return render(request, 'ai_chat.html', {
        'course': course,
        'models': SmartEtudeAI.GPT_MODELS if hasattr(SmartEtudeAI, 'GPT_MODELS') else {}
    })


@login_required
def ai_study_plan_view(request, course_id):
    """Vue pour générer un plan d'étude personnalisé"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    
    if request.method == 'POST':
        study_time = int(request.POST.get('study_time', 60))
        model = request.POST.get('model', 'gpt-3.5-turbo')
        
        # Vérifier le cache
        cache_key = f"study_plan_{course_id}_{study_time}_{model}"
        cached_result = cache.get(cache_key)
        
        if cached_result:
            result = cached_result
        else:
            # Générer le plan d'étude IA
            result = get_study_plan(course.extracted_text, study_time, model)
            
            # Mettre en cache pour 1 heure
            if result.get('success'):
                cache.set(cache_key, result, 3600)
        
        if result.get('success'):
            messages.success(request, 'Plan d\'étude généré avec succès !')
            return render(request, 'ai_study_plan_result.html', {
                'course': course,
                'result': result,
                'study_time': study_time,
                'model': model
            })
        else:
            messages.error(request, f'Erreur lors de la génération du plan : {result.get("error", "Erreur inconnue")}')
    
    return render(request, 'ai_study_plan_form.html', {
        'course': course,
        'models': SmartEtudeAI.GPT_MODELS if hasattr(SmartEtudeAI, 'GPT_MODELS') else {}
    })


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def ai_quick_summary(request, course_id):
    """API pour générer un résumé rapide"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    
    try:
        data = json.loads(request.body)
        level = data.get('level', 'intermediate')
        model = data.get('model', 'gpt-3.5-turbo')
        
        result = get_ai_summary(course.extracted_text, level, model)
        
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def ai_quick_quiz(request, course_id):
    """API pour générer un quiz rapide"""
    course = get_object_or_404(Course, id=course_id, user=request.user)
    
    try:
        data = json.loads(request.body)
        num_questions = data.get('num_questions', 5)
        difficulty = data.get('difficulty', 'medium')
        model = data.get('model', 'gpt-3.5-turbo')
        
        result = get_ai_quiz(course.extracted_text, num_questions, difficulty, model)
        
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
def ai_dashboard(request):
    """Tableau de bord IA avec toutes les fonctionnalités"""
    user_courses = Course.objects.filter(user=request.user).order_by('-created_at')[:10]
    
    # Statistiques IA
    ai_stats = {
        'total_courses': user_courses.count(),
        'courses_with_ai_summary': user_courses.filter(ai_summary__isnull=False).count(),
        'total_ai_quizzes': Quiz.objects.filter(course__user=request.user, title__icontains='IA').count(),
        'recent_ai_activity': []
    }
    
    return render(request, 'ai_dashboard.html', {
        'courses': user_courses,
        'ai_stats': ai_stats,
        'models': SmartEtudeAI.GPT_MODELS if hasattr(SmartEtudeAI, 'GPT_MODELS') else {}
    })


@login_required
def ai_settings(request):
    """Paramètres IA de l'utilisateur"""
    if request.method == 'POST':
        # Sauvegarder les préférences IA
        user_profile = request.user.profile if hasattr(request.user, 'profile') else None
        
        if user_profile:
            user_profile.ai_model_preference = request.POST.get('ai_model', 'gpt-3.5-turbo')
            user_profile.ai_difficulty_preference = request.POST.get('ai_difficulty', 'medium')
            user_profile.ai_language_preference = request.POST.get('ai_language', 'french')
            user_profile.save()
        
        messages.success(request, 'Paramètres IA sauvegardés !')
        return redirect('ai_dashboard')
    
    return render(request, 'ai_settings.html', {
        'models': SmartEtudeAI.GPT_MODELS if hasattr(SmartEtudeAI, 'GPT_MODELS') else {}
    })
