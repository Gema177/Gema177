from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Avg
from django.http import JsonResponse
from django.utils import timezone
from .forms import CourseUploadForm, CustomUserCreationForm
from .models import Course, Quiz, Question, QuizAttempt
from .utils import summarize_text_locally, generate_quiz_questions
import io

try:
    import PyPDF2
except Exception:  # module optional until installed
    PyPDF2 = None


def home(request):
    # Statistiques pour la page d'accueil
    stats = {
        'total_courses': Course.objects.filter(is_public=True).count(),
        'total_quizzes': Quiz.objects.filter(course__is_public=True).count(),
        'total_attempts': QuizAttempt.objects.count(),
    }
    
    # Cours publics récents
    recent_courses = Course.objects.filter(is_public=True)[:6]
    
    return render(request, 'home_professional.html', {
        'stats': stats,
        'recent_courses': recent_courses
    })


def test_view(request):
    """Vue de test simple pour vérifier que l'application fonctionne"""
    return JsonResponse({
        'status': 'success',
        'message': 'SmartEtude fonctionne correctement !',
        'version': '1.0.0',
        'features': [
            'Gestion des cours',
            'Système de quiz',
            'Intelligence artificielle',
            'Analytics avancés',
            'Gamification'
        ]
    })


def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            login(request, user)
            messages.success(request, f'Compte créé avec succès pour {username}!')
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register_professional.html', {'form': form})


@login_required
def dashboard(request):
    user = request.user
    
    # Statistiques de l'utilisateur
    user_courses_count = user.courses.count()
    user_quizzes_count = Quiz.objects.filter(course__user=user).count()
    user_attempts_count = user.quiz_attempts.count()
    user_average_score = int(user.quiz_attempts.aggregate(avg=Avg('score'))['avg'] or 75)
    
    # Cours récents de l'utilisateur
    user_courses = user.courses.all()[:6]
    
    # Quiz récents de l'utilisateur
    user_quizzes = Quiz.objects.filter(course__user=user)[:6]
    
    return render(request, 'dashboard_professional.html', {
        'user_courses': user_courses,
        'user_quizzes': user_quizzes,
        'user_courses_count': user_courses_count,
        'user_quizzes_count': user_quizzes_count,
        'user_attempts_count': user_attempts_count,
        'user_average_score': user_average_score,
    })


@login_required
def upload_course(request):
    if request.method == 'POST':
        form = CourseUploadForm(request.POST, request.FILES)
        if form.is_valid():
            course: Course = form.save(commit=False)
            course.user = request.user
            uploaded = request.FILES['file']
            text = ''
            if uploaded.content_type == 'text/plain':
                text = uploaded.read().decode(errors='ignore')
            elif uploaded.content_type == 'application/pdf':
                if not PyPDF2:
                    messages.error(request, 'PyPDF2 non installé. Installez-le et réessayez.')
                else:
                    try:
                        reader = PyPDF2.PdfReader(uploaded)
                        pages = [page.extract_text() or '' for page in reader.pages]
                        text = '\n'.join(pages)
                    except Exception:
                        messages.error(request, 'Impossible d\'extraire le texte du PDF.')
            course.extracted_text = text
            # Fallback si aucun texte extrait
            if not course.extracted_text.strip():
                course.summary = "Aucun texte exploitable n'a été extrait du document. Essayez un PDF texte ou un fichier .txt."
            else:
                # Génération automatique d'un résumé local
                course.summary = summarize_text_locally(course.extracted_text, max_sentences=6)
            course.save()
            messages.success(request, 'Cours uploadé et résumé généré.')
            return redirect('course_detail', course_id=course.id)
    else:
        form = CourseUploadForm()
    return render(request, 'upload_professional.html', {'form': form})


def course_detail(request, course_id: str):
    course = Course.objects.get(id=course_id)
    # Récupérer tous les quiz existants pour ce cours
    existing_quizzes = Quiz.objects.filter(course=course).order_by('-created_at')
    return render(request, 'course_detail.html', {
        'course': course,
        'existing_quizzes': existing_quizzes
    })


def generate_summary(request, course_id: str):
    course = Course.objects.get(id=course_id)
    course.summary = summarize_text_locally(course.extracted_text, max_sentences=6)
    course.save(update_fields=['summary'])
    messages.success(request, 'Résumé généré.')
    return redirect('course_detail', course_id=course.id)


def generate_quiz(request, course_id: str):
    course = get_object_or_404(Course, id=course_id)
    
    # Vérifier qu'il y a du texte
    if not course.extracted_text or len(course.extracted_text.strip()) < 20:
        messages.error(request, 'Pas assez de texte pour générer un quiz. Le texte extrait est trop court.')
        return redirect('course_detail', course_id=course.id)
    
    # Calculer le nombre optimal de questions
    from .utils import calculate_optimal_question_count
    optimal_questions = calculate_optimal_question_count(course.extracted_text)
    
    # Créer un quiz pour ce cours avec un titre unique
    import datetime
    timestamp = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    quiz = Quiz.objects.create(
        course=course,
        title=f"Quiz - {course.title} ({timestamp})"
    )
    
    # Générer les questions avec le nombre optimal
    questions_data = generate_quiz_questions(course.extracted_text, num_questions=optimal_questions)
    
    if not questions_data:
        messages.error(request, 'Impossible de générer des questions à partir de ce texte.')
        quiz.delete()  # Supprimer le quiz vide
        return redirect('course_detail', course_id=course.id)
    
    for q_data in questions_data:
        Question.objects.create(
            quiz=quiz,
            question_type=q_data['question_type'],
            question_text=q_data['question_text'],
            correct_answer=q_data['correct_answer'],
            options=q_data['options'],
            explanation=q_data['explanation']
        )
    
    messages.success(request, f'Quiz généré avec {len(questions_data)} questions intelligentes.')
    return redirect('quiz_detail', quiz_id=quiz.id)


def quiz_detail(request, quiz_id: str):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = quiz.questions.all()
    return render(request, 'quiz_detail.html', {'quiz': quiz, 'questions': questions})


def take_quiz(request, quiz_id: str):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = quiz.questions.all()
    
    if request.method == 'POST':
        # Traiter les réponses
        answers = {}
        score = 0
        
        for question in questions:
            answer = request.POST.get(f'question_{question.id}')
            if answer:
                answers[str(question.id)] = answer
                if answer == question.correct_answer:
                    score += 1
        
        # Calculer le temps écoulé
        time_elapsed = request.POST.get('time_elapsed', 0)
        try:
            time_elapsed = int(time_elapsed)
            time_taken_seconds = time_elapsed / 1000  # Convertir en secondes
            time_taken = timezone.timedelta(seconds=time_taken_seconds)
        except (ValueError, TypeError):
            time_taken = timezone.timedelta(seconds=0)
        
        # Créer une tentative
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            user_name=request.POST.get('user_name', 'Anonyme'),
            answers=answers,
            score=score,
            total_questions=len(questions),
            time_taken=time_taken,
            completed_at=timezone.now(),
            is_completed=True
        )
        
        return redirect('quiz_results', attempt_id=attempt.id)
    
    return render(request, 'take_quiz.html', {'quiz': quiz, 'questions': questions})


def quiz_results(request, attempt_id: str):
    attempt = get_object_or_404(QuizAttempt, id=attempt_id)
    questions = attempt.quiz.questions.all()
    
    # Préparer les données pour l'affichage
    question_results = []
    correct_count = 0
    incorrect_count = 0
    
    for question in questions:
        user_answer = attempt.answers.get(str(question.id), '')
        is_correct = user_answer == question.correct_answer
        
        if is_correct:
            correct_count += 1
        else:
            incorrect_count += 1
        
        question_results.append({
            'question': question,
            'user_answer': user_answer,
            'is_correct': is_correct
        })
    
    # Calculer le pourcentage
    total_questions = len(questions)
    percentage = (correct_count / total_questions * 100) if total_questions > 0 else 0
    
    return render(request, 'quiz_results.html', {
        'attempt': attempt,
        'question_results': question_results,
        'correct_count': correct_count,
        'incorrect_count': incorrect_count,
        'total_questions': total_questions,
        'percentage': percentage
    })

def profile(request):
    """Vue pour la page de profil utilisateur"""
    if not request.user.is_authenticated:
        return redirect('login')
    
    # Calculer les statistiques de l'utilisateur
    user_courses = Course.objects.filter(user=request.user).count()
    user_quizzes = Quiz.objects.filter(course__user=request.user).count()
    
    context = {
        'user': request.user,
        'courses_count': user_courses,
        'quizzes_count': user_quizzes,
    }
    
    return render(request, 'accounts/profile.html', context)
