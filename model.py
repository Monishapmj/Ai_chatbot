
"""
model.py
Enhanced AI-powered processing using Llama via Ollama for better results.
Install: pip install ollama
Setup: Install Ollama from https://ollama.ai and run: ollama pull llama3.2
"""

import re
import random
import json
from collections import Counter

try:
    import ollama
    LLAMA_AVAILABLE = True
except ImportError:
    LLAMA_AVAILABLE = False
    print("Warning: ollama not installed. Using fallback mode.")

generation_counters = {"summary": 0, "qa": 0, "flashcards": 0}
PASTEL_COLORS = ["#E3F2FD", "#FFF3E0", "#F3E5F5", "#E8F5E9", "#FFEBEE", "#FFF8E1"]

def clean_llama_response(response):
    """Clean Llama response by removing stars and extra formatting for neat output"""
    if not response:
        return ""
    # Remove all stars (bold, italic markdown)
    response = re.sub(r'\*+', '', response)
    # Strip leading/trailing whitespace
    response = response.strip()
    # Remove extra newlines and replace with single newline
    response = re.sub(r'\n+', '\n', response)
    return response

def _call_llama(prompt, model="llama3.2"):
    """Call Llama model via Ollama"""
    if not LLAMA_AVAILABLE:
        return None
    try:
        response = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.7}
        )
        content = response['message']['content']
        return clean_llama_response(content)
    except Exception as e:
        print(f"Llama error: {e}")
        return None

def _split_sentences(text):
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if len(s.strip()) > 10] or [text.strip()]

def _extract_keywords(text, n=8):
    words = re.findall(r'\b\w+\b', text.lower())
    stopwords = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'let', 'put', 'say', 'she', 'too', 'use', 'with', 'this', 'that', 'from', 'they', 'been', 'have', 'will', 'what', 'when', 'make', 'than', 'them'}
    words = [w for w in words if len(w) > 3 and w not in stopwords]
    return [k for k, _ in Counter(words).most_common(n)]

def process_text(content, difficulty='Beginner'):
    """Generate attractive, structured summary using Llama"""
    global generation_counters
    generation_counters["summary"] += 1
    
    # Truncate content if too long
    content_preview = content[:3000] if len(content) > 3000 else content
    
    title_map = {
        "Beginner": "Foundational Overview",
        "Intermediate": "Detailed Analysis",
        "Advanced": "Comprehensive Review"
    }
    title = title_map.get(difficulty, "Executive Summary")
    
    prompt = f"""You are an expert educational content summarizer. Create a well-structured summary for {difficulty} level learners.

Content to summarize:
{content_preview}

Generate a summary with these sections:
1. Overview (2-3 engaging sentences)
2. Key Concepts (list 5-8 main concepts)
3. Practical Examples (1-2 sentences)
4. Key Takeaways (3 actionable points)

Make it clear, engaging, and educational. Use simple language for Beginner, moderate detail for Intermediate, and comprehensive analysis for Advanced."""

    llama_response = _call_llama(prompt)
    
    if llama_response:
        # Parse Llama response into structured HTML
        sections = llama_response.split('\n\n')
        overview = ""
        key_concepts = []
        examples = ""
        takeaways = []
        
        current_section = None
        for section in sections:
            section = section.strip()
            if not section:
                continue
                
            if 'overview' in section.lower()[:30]:
                current_section = 'overview'
                overview = section.split(':', 1)[1].strip() if ':' in section else section
            elif 'key concept' in section.lower()[:30]:
                current_section = 'concepts'
            elif 'example' in section.lower()[:30]:
                current_section = 'examples'
                examples = section.split(':', 1)[1].strip() if ':' in section else section
            elif 'takeaway' in section.lower()[:30]:
                current_section = 'takeaways'
            elif current_section == 'concepts':
                # Extract bullet points or numbered items
                lines = section.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and (line[0].isdigit() or line.startswith('-') or line.startswith('•')):
                        concept = re.sub(r'^[\d\-•.\s]+', '', line).strip()
                        if concept:
                            key_concepts.append(concept)
            elif current_section == 'takeaways':
                lines = section.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and (line[0].isdigit() or line.startswith('-') or line.startswith('•')):
                        takeaway = re.sub(r'^[\d\-•.\s]+', '', line).strip()
                        if takeaway:
                            takeaways.append(takeaway)
        
        # Fallback if parsing failed
        if not overview:
            overview = sections[0] if sections else "This content provides valuable insights."
        if not key_concepts:
            key_concepts = _extract_keywords(content_preview, n=6)
            key_concepts = [k.title() for k in key_concepts]
        if not examples:
            examples = "The material includes practical examples to reinforce understanding."
        if not takeaways:
            takeaways = ["Review the key concepts regularly", "Practice with examples", "Discuss with peers for deeper learning"]
    else:
        # Fallback to basic extraction
        overview = "This content covers important educational topics with practical applications."
        key_concepts = [k.title() for k in _extract_keywords(content_preview, n=6)]
        examples = "Practical examples illustrate the concepts in real-world scenarios."
        takeaways = ["Master the fundamentals", "Apply concepts through practice", "Engage in continuous learning"]
    
    # Build attractive HTML
    html = f"""
    <div class="summary-block">
      <h4 class="mb-2" style="color:#5b8def;">📖 {title}</h4>
      <h6 style="color:#6c757d;margin-top:16px;">Overview</h6>
      <p style="text-align:justify;line-height:1.8;color:#2c3e50;">{overview}</p>
      <h6 style="color:#6c757d;margin-top:16px;">🎯 Key Concepts</h6>
      <ul style="line-height:1.8;">
    """
    for k in key_concepts[:8]:
        html += f'<li style="margin-bottom:8px;"><strong style="color:#5b8def;">{k}</strong></li>'
    html += f"""
      </ul>
      <h6 style="color:#6c757d;margin-top:16px;"> Examples</h6>
      <p style="text-align:justify;line-height:1.8;color:#2c3e50;">{examples}</p>
      <h6 style="color:#6c757d;margin-top:16px;">Key Takeaways</h6>
      <ol style="line-height:1.8;">
    """
    for t in takeaways[:3]:
        html += f'<li style="margin-bottom:8px;color:#2c3e50;">{t}</li>'
    html += "</ol></div>"
    
    return html

def generate_questions(content, difficulty='Beginner', num=5):
    """Generate engaging multiple-choice questions using Llama"""
    global generation_counters
    generation_counters["qa"] += 1
    
    content_preview = content[:2500] if len(content) > 2500 else content
    
    prompt = f"""You are an expert quiz creator. Generate {num} multiple-choice questions for {difficulty} level learners based on this content:

{content_preview}

For each question, provide:
- An engaging, clear question
- 4 options (A, B, C, D)
- Indicate the correct answer

Format each question as:
Q: [question text]
A) [option 1]
B) [option 2]
C) [option 3]
D) [option 4]
Correct: [A/B/C/D]

Make questions thought-provoking and educational. For Beginner: focus on definitions and basics. For Intermediate: application questions. For Advanced: analysis and synthesis."""

    llama_response = _call_llama(prompt)
    
    questions = []
    
    if llama_response:
        # Parse Llama's response
        q_blocks = re.split(r'\n(?=Q:|\d+\.)', llama_response)
        
        for block in q_blocks:
            block = block.strip()
            if not block or 'Q:' not in block and not re.match(r'^\d+\.', block):
                continue
            
            # Extract question
            q_match = re.search(r'Q:?\s*(.+?)(?=\n[A-D\)])', block, re.DOTALL)
            if not q_match:
                q_match = re.search(r'^\d+\.\s*(.+?)(?=\n[A-D\)])', block, re.DOTALL)
            
            if not q_match:
                continue
                
            question_text = q_match.group(1).strip()
            
            # Extract options
            options = []
            for letter in ['A', 'B', 'C', 'D']:
                opt_match = re.search(rf'{letter}[\):\.]?\s*(.+?)(?=\n[A-D\)]|\nCorrect:|$)', block, re.DOTALL)
                if opt_match:
                    options.append(opt_match.group(1).strip())
            
            # Extract correct answer
            correct_match = re.search(r'Correct:?\s*([A-D])', block, re.IGNORECASE)
            correct_idx = 0
            if correct_match:
                correct_letter = correct_match.group(1).upper()
                correct_idx = ord(correct_letter) - ord('A')
            
            if len(options) == 4:
                questions.append({
                    "question": question_text,
                    "options": options,
                    "correct": correct_idx
                })
                
            if len(questions) >= num:
                break
    
    # Fallback if parsing failed
    if len(questions) < num:
        keywords = _extract_keywords(content_preview, n=max(5, num))
        for i in range(num - len(questions)):
            k = keywords[i % len(keywords)] if keywords else f"Topic {i+1}"
            k_title = k.title()
            
            if difficulty == 'Beginner':
                q_text = f"What is {k_title}?"
                correct = f"{k_title} is a fundamental concept covered in the material."
            elif difficulty == 'Intermediate':
                q_text = f"How is {k_title} applied in practice?"
                correct = f"{k_title} is applied through practical implementation and real-world scenarios."
            else:
                q_text = f"What are advanced implications of {k_title}?"
                correct = f"{k_title} has complex implications requiring deep analytical thinking."
            
            options = [correct]
            for j in range(3):
                options.append(f"Alternative explanation {j+1} regarding {k_title}.")
            random.shuffle(options)
            
            questions.append({
                "question": q_text,
                "options": options,
                "correct": options.index(correct)
            })
    
    return questions[:num]

def generate_flashcards(content, difficulty='Beginner'):
    """Generate attractive flashcards using Llama"""
    global generation_counters
    generation_counters["flashcards"] += 1
    
    n_cards = 6 if difficulty == 'Beginner' else 8 if difficulty == 'Intermediate' else 10
    content_preview = content[:2500] if len(content) > 2500 else content
    
    prompt = f"""You are an expert flashcard creator. Generate {n_cards} educational flashcards for {difficulty} level learners from this content:

{content_preview}

For each flashcard provide:
Term: [concise term or concept]
Definition: [clear, engaging definition in 1-2 sentences]

Make definitions memorable and educational. For Beginner: simple explanations. For Intermediate: detailed context. For Advanced: nuanced understanding."""

    llama_response = _call_llama(prompt)
    
    cards = []
    
    if llama_response:
        # Parse flashcards
        card_blocks = re.split(r'\n(?=Term:|\\d+\\.)', llama_response)
        
        for block in card_blocks:
            block = block.strip()
            if not block:
                continue
            
            # Extract term
            term_match = re.search(r'Term:?\s*(.+?)(?=\nDefinition:|\n|$)', block, re.IGNORECASE)
            if not term_match:
                term_match = re.search(r'^\d+\.\s*(.+?)(?=\nDefinition:|\n|$)', block)
            
            # Extract definition
            def_match = re.search(r'Definition:?\s*(.+?)(?=\n(?:Term:|\\d+\\.)|\Z)', block, re.IGNORECASE | re.DOTALL)
            
            if term_match and def_match:
                term = term_match.group(1).strip()
                definition = def_match.group(1).strip()
                
                cards.append({
                    "term": term,
                    "definition": definition,
                    "color": random.choice(PASTEL_COLORS)
                })
                
            if len(cards) >= n_cards:
                break
    
    # Fallback if parsing failed
    if len(cards) < n_cards:
        keywords = _extract_keywords(content_preview, n=n_cards)
        for k in keywords[:n_cards - len(cards)]:
            cards.append({
                "term": k.title(),
                "definition": f"An important concept from the material: {k}. Essential for understanding the topic.",
                "color": random.choice(PASTEL_COLORS)
            })
    
    return cards[:n_cards]

def answer_question(content, question):
    """Answer questions contextually using Llama"""
    content_preview = content[:3000] if len(content) > 3000 else content
    
    prompt = f"""You are a helpful educational assistant. Answer this question based on the provided content. Be clear, concise, and educational.

Content:
{content_preview}

Question: {question}

Provide a helpful answer in 2-4 sentences. If the content doesn't fully address the question, provide what information is available and suggest related concepts."""

    llama_response = _call_llama(prompt)
    
    if llama_response:
        return llama_response.strip()
    else:
        # Fallback to basic sentence matching
        sentences = _split_sentences(content)
        question_words = set(re.findall(r'\b\w+\b', question.lower()))
        
        scored_sentences = []
        for sent in sentences[:20]:
            sent_words = set(re.findall(r'\b\w+\b', sent.lower()))
            score = len(question_words & sent_words)
            if score > 0:
                scored_sentences.append((score, sent))
        
        scored_sentences.sort(reverse=True)
        
        if scored_sentences:
            return f"Based on the material: {scored_sentences[0][1]}"
        else:
            return "The content doesn't directly address this question, but exploring related concepts in the material may be helpful."

