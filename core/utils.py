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


def generate_quiz_questions(text: str, num_questions: int = 5) -> List[Dict[str, Any]]:
    """Génère des questions Vrai/Faux et QCM à partir du texte"""
    if not text or len(text.strip()) < 20:
        return []
    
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
    if len(sentences) < 1:
        return []
    
    # Générer des questions Vrai/Faux (plus simple)
    for i in range(min(3, num_questions, len(sentences))):
        sentence = sentences[i]
        if len(sentence) < 10:
            continue
            
        # Toujours créer une affirmation vraie pour simplifier
        question_text = f"Selon le texte: {sentence}"
        correct_answer = "true"
        explanation = "Cette affirmation est correcte selon le texte."
        
        questions.append({
            'question_type': 'true_false',
            'question_text': question_text,
            'correct_answer': correct_answer,
            'options': [],
            'explanation': explanation
        })
    
    # Générer des questions QCM simples
    remaining = num_questions - len(questions)
    for i in range(min(remaining, 2)):
        if i < len(sentences):
            sentence = sentences[i]
            words = sentence.split()
            if len(words) > 3:
                # Extraire un mot clé
                key_word = words[random.randint(0, min(2, len(words)-1))]
                question_text = f"Dans le texte, que signifie '{key_word}' ?"
                
                # Créer des options simples
                options = [
                    f"Un concept lié à {key_word}",
                    f"Un exemple de {key_word}",
                    f"Une définition de {key_word}",
                    f"Un synonyme de {key_word}"
                ]
                correct_answer = "1"
                explanation = f"La réponse correcte concerne '{key_word}' dans le contexte du texte."
                
                questions.append({
                    'question_type': 'multiple_choice',
                    'question_text': question_text,
                    'correct_answer': correct_answer,
                    'options': options,
                    'explanation': explanation
                })
    
    print(f"DEBUG: {len(questions)} questions générées")
    return questions[:num_questions]


