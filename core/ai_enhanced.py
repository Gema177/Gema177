"""
Système IA avancé pour SmartEtude
Intégration ChatGPT pour des résumés intelligents et des quiz pratiques
"""

import openai
import json
import re
from typing import List, Dict, Any, Optional
from django.conf import settings
from django.core.cache import cache
from django.utils.html import strip_tags

# Configuration OpenAI
OPENAI_API_KEY = getattr(settings, 'OPENAI_API_KEY', '')
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY

# Modèles disponibles
GPT_MODELS = {
    'gpt-4': 'GPT-4 (Plus intelligent, plus cher)',
    'gpt-3.5-turbo': 'GPT-3.5 Turbo (Rapide et efficace)',
    'gpt-4o': 'GPT-4o (Optimisé et rapide)',
    'gpt-4-turbo': 'GPT-4 Turbo (Équilibré)'
}

class SmartEtudeAI:
    """Classe principale pour les fonctionnalités IA avancées"""
    
    def __init__(self, model: str = 'gpt-3.5-turbo'):
        self.model = model
        self.client = None
        if OPENAI_API_KEY:
            self.client = openai.OpenAI(api_key=OPENAI_API_KEY)
    
    def generate_intelligent_summary(self, text: str, level: str = 'intermediate', 
                                   language: str = 'french', max_length: int = 500) -> Dict[str, Any]:
        """
        Génère un résumé intelligent et structuré avec ChatGPT
        """
        if not self.client:
            return {
                'success': False,
                'error': 'OpenAI API non configurée. Veuillez configurer OPENAI_API_KEY dans vos variables d\'environnement.',
                'fallback_summary': self._fallback_summary(text)
            }
        
        try:
            # Nettoyer le texte
            clean_text = self._clean_text(text)
            
            # Créer le prompt pour le résumé
            prompt = self._create_summary_prompt(clean_text, level, language, max_length)
            
            # Appeler ChatGPT
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Tu es un expert en pédagogie et en création de résumés éducatifs. Tu crées des résumés clairs, structurés et adaptés au niveau de l'utilisateur."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            summary_text = response.choices[0].message.content
            
            # Structurer le résumé
            structured_summary = self._structure_summary(summary_text)
            
            return {
                'success': True,
                'summary': structured_summary,
                'key_points': self._extract_key_points(clean_text),
                'difficulty_level': level,
                'word_count': len(clean_text.split()),
                'summary_length': len(summary_text.split())
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'fallback_summary': self._fallback_summary(text)
            }
    
    def generate_practical_quiz(self, text: str, num_questions: int = 5, 
                              difficulty: str = 'medium', question_types: List[str] = None) -> Dict[str, Any]:
        """
        Génère un quiz pratique et contextuel avec ChatGPT
        """
        if not self.client:
            return {
                'success': False,
                'error': 'OpenAI API non configurée. Veuillez configurer OPENAI_API_KEY dans vos variables d\'environnement.',
                'fallback_questions': self._fallback_quiz(text, num_questions)
            }
        
        try:
            if question_types is None:
                question_types = ['multiple_choice', 'true_false', 'fill_blank']
            
            clean_text = self._clean_text(text)
            
            # Créer le prompt pour le quiz
            prompt = self._create_quiz_prompt(clean_text, num_questions, difficulty, question_types)
            
            # Appeler ChatGPT
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Tu es un expert en création de quiz éducatifs. Tu crées des questions pratiques, claires et adaptées au niveau de difficulté demandé."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.4
            )
            
            quiz_content = response.choices[0].message.content
            
            # Parser les questions
            questions = self._parse_quiz_questions(quiz_content)
            
            return {
                'success': True,
                'questions': questions,
                'difficulty': difficulty,
                'total_questions': len(questions),
                'question_types': question_types
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'fallback_questions': self._fallback_quiz(text, num_questions)
            }
    
    def chat_with_content(self, text: str, user_question: str) -> Dict[str, Any]:
        """
        Chat interactif avec le contenu du cours
        """
        if not self.client:
            return {
                'success': False,
                'error': 'OpenAI API non configurée. Veuillez configurer OPENAI_API_KEY dans vos variables d\'environnement.',
                'fallback_answer': "Désolé, l'assistant IA n'est pas disponible pour le moment."
            }
        
        try:
            clean_text = self._clean_text(text)
            
            prompt = f"""
            Tu es un assistant pédagogique spécialisé dans ce contenu :
            
            CONTENU DU COURS :
            {clean_text[:2000]}...
            
            QUESTION DE L'ÉTUDIANT :
            {user_question}
            
            Réponds de manière claire, pédagogique et en te basant sur le contenu fourni.
            Si la question n'est pas directement liée au contenu, indique-le poliment.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Tu es un assistant pédagogique intelligent qui aide les étudiants à comprendre le contenu de leurs cours."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.5
            )
            
            answer = response.choices[0].message.content
            
            return {
                'success': True,
                'answer': answer,
                'related_content': self._find_related_content(clean_text, user_question)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'fallback_answer': "Désolé, je ne peux pas répondre à votre question pour le moment."
            }
    
    def generate_study_plan(self, text: str, study_time: int = 60) -> Dict[str, Any]:
        """
        Génère un plan d'étude personnalisé
        """
        if not self.client:
            return {
                'success': False,
                'error': 'OpenAI API non configurée. Veuillez configurer OPENAI_API_KEY dans vos variables d\'environnement.',
                'fallback_plan': self._fallback_study_plan(study_time)
            }
        
        try:
            clean_text = self._clean_text(text)
            
            prompt = f"""
            Crée un plan d'étude structuré pour ce contenu :
            
            CONTENU :
            {clean_text[:1500]}...
            
            TEMPS DISPONIBLE : {study_time} minutes
            
            Crée un plan avec :
            1. Objectifs d'apprentissage
            2. Étapes d'étude (lecture, résumé, quiz, révision)
            3. Temps alloué à chaque étape
            4. Conseils d'étude
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Tu es un expert en méthodologie d'apprentissage. Tu crées des plans d'étude efficaces et personnalisés."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=800,
                temperature=0.3
            )
            
            study_plan = response.choices[0].message.content
            
            return {
                'success': True,
                'study_plan': study_plan,
                'estimated_time': study_time,
                'difficulty_assessment': self._assess_difficulty(clean_text)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'fallback_plan': self._fallback_study_plan(study_time)
            }
    
    def _clean_text(self, text: str) -> str:
        """Nettoie le texte pour l'analyse"""
        # Supprimer les balises HTML
        clean_text = strip_tags(text)
        # Supprimer les caractères spéciaux
        clean_text = re.sub(r'[^\w\s\.\,\!\?\-]', ' ', clean_text)
        # Normaliser les espaces
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        return clean_text
    
    def _create_summary_prompt(self, text: str, level: str, language: str, max_length: int) -> str:
        """Crée le prompt pour le résumé"""
        level_instructions = {
            'beginner': 'Utilise un vocabulaire simple et des phrases courtes',
            'intermediate': 'Utilise un vocabulaire standard avec des explications claires',
            'advanced': 'Utilise un vocabulaire technique et des concepts approfondis'
        }
        
        return f"""
        Crée un résumé intelligent et structuré de ce texte :
        
        TEXTE :
        {text[:3000]}...
        
        NIVEAU : {level_instructions.get(level, 'intermediate')}
        LANGUE : {language}
        LONGUEUR MAXIMALE : {max_length} mots
        
        Structure le résumé avec :
        1. Introduction (contexte et objectif)
        2. Points clés (3-5 points principaux)
        3. Détails importants
        4. Conclusion (synthèse et applications)
        
        Assure-toi que le résumé soit :
        - Clair et compréhensible
        - Structuré logiquement
        - Adapté au niveau demandé
        - Fidèle au contenu original
        """
    
    def _create_quiz_prompt(self, text: str, num_questions: int, difficulty: str, question_types: List[str]) -> str:
        """Crée le prompt pour le quiz"""
        difficulty_instructions = {
            'easy': 'Questions simples et directes',
            'medium': 'Questions nécessitant une compréhension',
            'hard': 'Questions analytiques et de synthèse'
        }
        
        return f"""
        Crée un quiz pratique de {num_questions} questions basé sur ce texte :
        
        TEXTE :
        {text[:2500]}...
        
        DIFFICULTÉ : {difficulty_instructions.get(difficulty, 'medium')}
        TYPES DE QUESTIONS : {', '.join(question_types)}
        
        Pour chaque question, fournis :
        1. Le type de question
        2. La question claire et précise
        3. Les options (pour QCM)
        4. La réponse correcte
        5. Une explication détaillée
        
        Format de réponse (JSON) :
        {{
            "questions": [
                {{
                    "type": "multiple_choice",
                    "question": "Question ici",
                    "options": ["A", "B", "C", "D"],
                    "correct_answer": "A",
                    "explanation": "Explication détaillée"
                }}
            ]
        }}
        """
    
    def _structure_summary(self, summary_text: str) -> Dict[str, str]:
        """Structure le résumé en sections"""
        sections = {
            'introduction': '',
            'key_points': '',
            'details': '',
            'conclusion': ''
        }
        
        # Essayer de parser le résumé structuré
        lines = summary_text.split('\n')
        current_section = 'introduction'
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            if 'introduction' in line.lower() or 'contexte' in line.lower():
                current_section = 'introduction'
            elif 'point' in line.lower() or 'clé' in line.lower():
                current_section = 'key_points'
            elif 'détail' in line.lower() or 'explication' in line.lower():
                current_section = 'details'
            elif 'conclusion' in line.lower() or 'synthèse' in line.lower():
                current_section = 'conclusion'
            else:
                sections[current_section] += line + '\n'
        
        return sections
    
    def _extract_key_points(self, text: str) -> List[str]:
        """Extrait les points clés du texte"""
        # Utiliser des mots-clés pour identifier les points importants
        keywords = ['important', 'essentiel', 'clé', 'principal', 'définition', 'concept']
        sentences = text.split('.')
        key_points = []
        
        for sentence in sentences:
            if any(keyword in sentence.lower() for keyword in keywords):
                if len(sentence.strip()) > 20:
                    key_points.append(sentence.strip())
        
        return key_points[:5]  # Limiter à 5 points clés
    
    def _parse_quiz_questions(self, quiz_content: str) -> List[Dict[str, Any]]:
        """Parse les questions du quiz depuis la réponse ChatGPT"""
        questions = []
        
        try:
            # Essayer de parser le JSON
            if '```json' in quiz_content:
                json_start = quiz_content.find('```json') + 7
                json_end = quiz_content.find('```', json_start)
                json_str = quiz_content[json_start:json_end].strip()
                data = json.loads(json_str)
                return data.get('questions', [])
        except:
            pass
        
        # Fallback: parser manuellement
        lines = quiz_content.split('\n')
        current_question = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            if line.startswith('Question') or line.startswith('Q:'):
                if current_question:
                    questions.append(current_question)
                current_question = {
                    'question_type': 'multiple_choice',
                    'question_text': line,
                    'options': [],
                    'correct_answer': '',
                    'explanation': ''
                }
            elif line.startswith('A)') or line.startswith('B)') or line.startswith('C)') or line.startswith('D)'):
                current_question['options'].append(line)
            elif line.startswith('Réponse:') or line.startswith('Correct:'):
                current_question['correct_answer'] = line.split(':')[1].strip()
            elif line.startswith('Explication:'):
                current_question['explanation'] = line.split(':', 1)[1].strip()
        
        if current_question:
            questions.append(current_question)
        
        return questions
    
    def _find_related_content(self, text: str, question: str) -> str:
        """Trouve le contenu lié à la question"""
        # Recherche simple de mots-clés
        question_words = question.lower().split()
        sentences = text.split('.')
        
        for sentence in sentences:
            if any(word in sentence.lower() for word in question_words if len(word) > 3):
                return sentence.strip()
        
        return ""
    
    def _assess_difficulty(self, text: str) -> str:
        """Évalue la difficulté du contenu"""
        # Analyse simple basée sur la longueur des mots et phrases
        words = text.split()
        avg_word_length = sum(len(word) for word in words) / len(words) if words else 0
        
        sentences = text.split('.')
        avg_sentence_length = sum(len(sentence.split()) for sentence in sentences) / len(sentences) if sentences else 0
        
        if avg_word_length > 6 and avg_sentence_length > 15:
            return 'advanced'
        elif avg_word_length > 4 and avg_sentence_length > 10:
            return 'intermediate'
        else:
            return 'beginner'
    
    def _fallback_summary(self, text: str) -> str:
        """Résumé de fallback si ChatGPT échoue"""
        sentences = text.split('.')[:5]
        return '. '.join(sentences) + '.'
    
    def _fallback_quiz(self, text: str, num_questions: int) -> List[Dict[str, Any]]:
        """Quiz de fallback si ChatGPT échoue"""
        from .utils import generate_quiz_questions
        return generate_quiz_questions(text, num_questions)
    
    def _fallback_study_plan(self, study_time: int) -> str:
        """Plan d'étude de fallback"""
        return f"""
        Plan d'étude ({study_time} minutes) :
        
        1. Lecture (30% du temps) - {study_time * 0.3:.0f} min
        2. Prise de notes (20% du temps) - {study_time * 0.2:.0f} min
        3. Résumé (25% du temps) - {study_time * 0.25:.0f} min
        4. Quiz (15% du temps) - {study_time * 0.15:.0f} min
        5. Révision (10% du temps) - {study_time * 0.1:.0f} min
        """
    
    def _translate_text(self, text: str, target_language: str) -> str:
        """
        Traduit un texte vers la langue cible en utilisant ChatGPT
        """
        if not self.client:
            return text
        
        # Codes de langue pour ChatGPT
        language_codes = {
            'english': 'English',
            'spanish': 'Spanish',
            'german': 'German',
            'italian': 'Italian',
            'portuguese': 'Portuguese',
            'arabic': 'Arabic',
            'chinese': 'Chinese',
            'japanese': 'Japanese',
            'korean': 'Korean',
            'russian': 'Russian',
            'dutch': 'Dutch',
            'french': 'French'
        }
        
        target_lang = language_codes.get(target_language, 'English')
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"Tu es un traducteur professionnel. Traduis le texte suivant en {target_lang}. Réponds uniquement avec la traduction, sans explications ni commentaires."
                    },
                    {
                        "role": "user",
                        "content": text
                    }
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"Erreur de traduction: {e}")
            return text  # Retourner le texte original en cas d'erreur


# Fonctions utilitaires pour l'intégration
def get_ai_summary(text: str, level: str = 'intermediate', model: str = 'gpt-3.5-turbo') -> Dict[str, Any]:
    """Fonction utilitaire pour obtenir un résumé IA"""
    ai = SmartEtudeAI(model=model)
    return ai.generate_intelligent_summary(text, level)


def get_ai_summary_with_translation(text: str, level: str = 'intermediate', 
                                   model: str = 'gpt-3.5-turbo', 
                                   language: str = 'french', 
                                   max_length: int = 500) -> Dict[str, Any]:
    """
    Fonction pour générer un résumé IA avec traduction dans la langue demandée
    """
    ai = SmartEtudeAI(model=model)
    
    # D'abord générer le résumé en français
    result = ai.generate_intelligent_summary(text, level, 'french', max_length)
    
    if not result.get('success'):
        return result
    
    # Si la langue demandée n'est pas le français, traduire
    if language != 'french':
        try:
            # Traduire le résumé principal
            if result.get('summary_data', {}).get('summary'):
                translated_summary = ai._translate_text(
                    result['summary_data']['summary'], 
                    language
                )
                result['summary_data']['summary'] = translated_summary
            
            # Traduire les points clés
            if result.get('summary_data', {}).get('key_points'):
                translated_points = []
                for point in result['summary_data']['key_points']:
                    translated_point = ai._translate_text(point, language)
                    translated_points.append(translated_point)
                result['summary_data']['key_points'] = translated_points
            
            # Traduire les concepts importants
            if result.get('summary_data', {}).get('important_concepts'):
                translated_concepts = []
                for concept in result['summary_data']['important_concepts']:
                    translated_concept = ai._translate_text(concept, language)
                    translated_concepts.append(translated_concept)
                result['summary_data']['important_concepts'] = translated_concepts
            
            # Mettre à jour la langue dans les métadonnées
            result['summary_data']['language'] = language
            
        except Exception as e:
            # En cas d'erreur de traduction, retourner le résumé en français
            result['warning'] = f'Traduction échouée, résumé en français: {str(e)}'
    
    return result

def get_ai_quiz(text: str, num_questions: int = 5, difficulty: str = 'medium', model: str = 'gpt-3.5-turbo') -> Dict[str, Any]:
    """Fonction utilitaire pour obtenir un quiz IA"""
    ai = SmartEtudeAI(model=model)
    return ai.generate_practical_quiz(text, num_questions, difficulty)

def chat_with_ai(text: str, question: str, model: str = 'gpt-3.5-turbo') -> Dict[str, Any]:
    """Fonction utilitaire pour le chat IA"""
    ai = SmartEtudeAI(model=model)
    return ai.chat_with_content(text, question)

def get_study_plan(text: str, study_time: int = 60, model: str = 'gpt-3.5-turbo') -> Dict[str, Any]:
    """Fonction utilitaire pour obtenir un plan d'étude"""
    ai = SmartEtudeAI(model=model)
    return ai.generate_study_plan(text, study_time)
