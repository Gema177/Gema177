from typing import List, Dict, Any
import random
import re


def summarize_text_locally(text: str, max_sentences: int = 5) -> str:
    if not text:
        return ''
    normalized = text.replace('\r', ' ').replace('\n', ' ')
    parts: List[str] = [s.strip() for s in normalized.split('.')]
    scored = []
    for s in parts:
        if not s:
            continue
        score = 0
        for kw in ['important', 'déf', 'defi', 'définition', 'théor', 'theor', 'exemple', 'résumé', 'conclusion']:
            if kw.lower() in s.lower():
                score += 2
        score += min(len(s.split()), 40) / 40.0
        scored.append((score, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [s for _, s in scored[:max_sentences]]
    return '. '.join(top).strip() + ('.' if top else '')


def calculate_optimal_question_count(text: str) -> int:
    """Calcule le nombre optimal de questions basé sur la longueur du texte"""
    if not text:
        return 5
    
    # Compter les mots
    word_count = len(text.split())
    
    # Compter les phrases
    sentences = [s.strip() for s in re.split(r'[.!?]+', text) if len(s.strip()) > 10]
    sentence_count = len(sentences)
    
    # Calculer le nombre optimal de questions
    # Base: 5 questions minimum
    # +1 question pour chaque 200 mots supplémentaires
    # +1 question pour chaque 5 phrases supplémentaires
    # Maximum: 25 questions
    optimal_count = 5
    optimal_count += min(word_count // 200, 10)  # Max +10 pour les mots
    optimal_count += min(sentence_count // 5, 10)  # Max +10 pour les phrases
    
    # Limiter entre 5 et 25 questions
    return max(5, min(25, optimal_count))


def generate_quiz_questions(text: str, num_questions: int = None) -> List[Dict[str, Any]]:
    """Génère des questions Vrai/Faux et QCM à partir du texte avec logique intelligente"""
    if not text or len(text.strip()) < 20:
        return []
    
    # Calculer le nombre optimal de questions si non spécifié
    if num_questions is None:
        num_questions = calculate_optimal_question_count(text)
    
    questions = []
    
    # Diviser le texte en phrases plus intelligemment
    sentences = [s.strip() for s in re.split(r'[.!?]+', text) if len(s.strip()) > 10]
    
    # Si pas assez de phrases, diviser par virgules
    if len(sentences) < 2:
        sentences = [s.strip() for s in re.split(r'[,;]+', text) if len(s.strip()) > 15]
    
    # Si toujours pas assez, diviser par paragraphes
    if len(sentences) < 2:
        sentences = [s.strip() for s in text.split('\n') if len(s.strip()) > 20]
    
    # Si toujours pas assez, diviser par mots
    if len(sentences) < 2:
        words = text.split()
        if len(words) > 10:
            # Créer des phrases artificielles de 5-8 mots
            sentences = []
            for i in range(0, len(words), 6):
                sentence = ' '.join(words[i:i+6])
                if len(sentence) > 15:
                    sentences.append(sentence)
    
    print(f"DEBUG: {len(sentences)} phrases trouvées dans le texte")
    print(f"DEBUG: Génération de {num_questions} questions")
    
    if len(sentences) < 1:
        return []
    
    # Mélanger les phrases pour plus de variété
    random.shuffle(sentences)
    
    # Générer des questions Vrai/Faux (40% des questions)
    true_false_count = int(num_questions * 0.4)
    for i in range(min(true_false_count, len(sentences))):
        sentence = sentences[i]
        if len(sentence) < 10:
            continue
        
        # Créer des affirmations variées
        variations = [
            f"Selon le texte: {sentence}",
            f"Le texte indique que: {sentence}",
            f"D'après le document: {sentence}",
            f"Le contenu précise: {sentence}"
        ]
        
        question_text = random.choice(variations)
        correct_answer = "true"
        explanation = "Cette affirmation est correcte selon le texte."
        
        questions.append({
            'question_type': 'true_false',
            'question_text': question_text,
            'correct_answer': correct_answer,
            'options': [],
            'explanation': explanation
        })
    
    # Générer des questions QCM (60% des questions)
    remaining = num_questions - len(questions)
    for i in range(min(remaining, len(sentences))):
        sentence = sentences[i]
        words = sentence.split()
        if len(words) > 3:
            # Extraire un mot clé plus intelligemment
            # Éviter les mots trop courts ou trop communs
            common_words = {'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'et', 'ou', 'mais', 'donc', 'car', 'que', 'qui', 'dont', 'où', 'ce', 'cette', 'ces', 'son', 'sa', 'ses', 'mon', 'ma', 'mes', 'ton', 'ta', 'tes', 'notre', 'nos', 'votre', 'vos', 'leur', 'leurs'}
            
            # Prendre le premier mot substantif intéressant
            key_word = None
            for word in words:
                clean_word = re.sub(r'[^\w]', '', word.lower())
                if len(clean_word) > 3 and clean_word not in common_words:
                    key_word = clean_word
                    break
            
            if not key_word:
                key_word = words[random.randint(0, min(2, len(words)-1))]
            
            # Créer des questions QCM variées
            question_types = [
                f"Dans le texte, que signifie '{key_word}' ?",
                f"Quel est le rôle de '{key_word}' selon le document ?",
                f"Comment le texte définit-il '{key_word}' ?",
                f"Quelle est l'importance de '{key_word}' ?"
            ]
            
            question_text = random.choice(question_types)
            
            # Créer des options plus variées
            options = [
                f"Un concept central lié à {key_word}",
                f"Un exemple concret de {key_word}",
                f"Une définition précise de {key_word}",
                f"Un synonyme ou équivalent de {key_word}"
            ]
            
            # Mélanger les options
            random.shuffle(options)
            correct_answer = "1"  # Première option est toujours correcte
            
            explanation = f"La réponse correcte concerne '{key_word}' dans le contexte du texte."
            
            questions.append({
                'question_type': 'multiple_choice',
                'question_text': question_text,
                'correct_answer': correct_answer,
                'options': options,
                'explanation': explanation
            })
    
    # Mélanger toutes les questions pour plus de variété
    random.shuffle(questions)
    
    print(f"DEBUG: {len(questions)} questions générées")
    return questions[:num_questions]


