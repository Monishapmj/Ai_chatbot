from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import os
from model import process_text, generate_questions, generate_flashcards, answer_question
import PyPDF2
from docx import Document
import pytesseract
from PIL import Image
import csv
import io
from flask import session
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
import markdown

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.secret_key = 'your-secret-key'  # For session
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Use Flask session for caching
# session_data = {"content": "", "history": [], "counters": {"summary": 0, "qa": 0, "flashcards": 0}}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    """
    Handle uploaded file, simulated extraction, and generate output based on outputType.
    Expects multipart/form-data with: file, outputType, difficulty, (optional) numQuestions
    """
    file = request.files.get('file')
    output_type = request.form.get('outputType', 'All')
    difficulty = request.form.get('difficulty', 'Beginner')
    try:
        num_questions = int(request.form.get('numQuestions', 5))
    except (TypeError, ValueError):
        num_questions = 5

    if not file:
        return jsonify({"error": "No file uploaded."}), 400

    # Check file size (limit to 10MB)
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)
    if file_size > 10 * 1024 * 1024:
        return jsonify({"error": "File too large. Maximum size is 10MB."}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    # Extract content dynamically based on file type
    file.seek(0)
    content = ""
    try:
        if filename.lower().endswith('.txt'):
            content = file.read().decode('utf-8', errors='ignore')
        elif filename.lower().endswith('.pdf'):
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                content += page.extract_text() + "\n"
        elif filename.lower().endswith('.docx'):
            doc = Document(file)
            for para in doc.paragraphs:
                content += para.text + "\n"
        elif filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff')):
            image = Image.open(file)
            content = pytesseract.image_to_string(image)
        elif filename.lower().endswith('.csv'):
            file_content = file.read().decode('utf-8', errors='ignore')
            reader = csv.reader(io.StringIO(file_content))
            for row in reader:
                content += " ".join(row) + "\n"
        else:
            content = "Unsupported file type. Please upload a TXT, PDF, DOCX, CSV, or image file."
    except Exception as e:
        content = f"Error extracting content: {str(e)}. Using simulated content."
        # Fallback to simulated content
        if filename.lower().endswith('.pdf'):
            content += " Simulated PDF educational content extracted (text)."
        elif filename.lower().endswith('.csv'):
            content += " Simulated CSV educational content parsed into paragraphs and topics."
        else:
            content += " Simulated content for unsupported file type."

    # Store content in session for chat/contextual QA
    session['content'] = content
    session['results'] = {}  # Cache results

    # Generate outputs with caching
    resp = {}
    if output_type == 'Summary':
        if 'summary' not in session['results']:
            session['results']['summary'] = process_text(content, difficulty)
        resp["summary"] = session['results']['summary']
    elif output_type == 'Q&A':
        if 'qa' not in session['results']:
            session['results']['qa'] = generate_questions(content, difficulty, num_questions)
        resp["qa"] = session['results']['qa']
    elif output_type == 'Flashcards':
        if 'flashcards' not in session['results']:
            session['results']['flashcards'] = generate_flashcards(content, difficulty)
        resp["flashcards"] = session['results']['flashcards']
    else:  # All
        if 'summary' not in session['results']:
            session['results']['summary'] = process_text(content, difficulty)
        if 'qa' not in session['results']:
            session['results']['qa'] = generate_questions(content, difficulty, num_questions)
        if 'flashcards' not in session['results']:
            session['results']['flashcards'] = generate_flashcards(content, difficulty)
        resp["summary"] = session['results']['summary']
        resp["qa"] = session['results']['qa']
        resp["flashcards"] = session['results']['flashcards']

    # Add to session history
    if 'history' not in session:
        session['history'] = []
    session['history'].append({
        "type": "action",
        "action": output_type,
        "difficulty": difficulty,
        "meta": {"numQuestions": num_questions}
    })

    return jsonify(resp)

@app.route('/chat', methods=['POST'])
def chat():
    """
    Accepts JSON { question: "..." } and returns { answer: "..." }.
    Uses uploaded content to produce contextual answers with AI.
    """
    data = request.get_json() or {}
    question = data.get('question', '').strip()
    if not question:
        return jsonify({"answer": "Please provide a question."})

    content = session.get("content", "")
    if not content:
        answer = "Please upload a file first so I can answer based on its content."
    else:
        answer = answer_question(content, question)

    # Record in session history
    if 'history' not in session:
        session['history'] = []
    session['history'].append({
        "type": "qa",
        "question": question,
        "answer": answer
    })

    return jsonify({"answer": answer})

@app.route('/history', methods=['GET'])
def history():
    """
    Return server-side session history (actions + QA).
    Frontend also stores local history in localStorage for persistence across reloads.
    """
    return jsonify(session.get("history", []))

@app.route('/export/<format>', methods=['GET'])
def export(format):
    """
    Export results in specified format: pdf, markdown, flashcards (json)
    """
    results = session.get('results', {})
    if not results:
        return jsonify({"error": "No results to export. Please generate some first."}), 400

    if format == 'pdf':
        # Generate PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        if 'summary' in results:
            story.append(Paragraph("Summary", styles['Heading1']))
            # Clean HTML for PDF
            clean_summary = results['summary'].replace('<strong>', '').replace('</strong>', '').replace('<h6>', '').replace('</h6>', '').replace('<ol>', '').replace('</ol>', '').replace('<li>', '- ').replace('</li>', '\n').replace('<ul>', '').replace('</ul>', '').replace('<p>', '').replace('</p>', '\n').replace('<div class="summary-block">', '').replace('</div>', '').replace('<h4 class="mb-2">', '').replace('</h4>', '').replace('<br/>', '\n')
            story.append(Paragraph(clean_summary, styles['Normal']))
            story.append(Spacer(1, 12))

        if 'qa' in results:
            story.append(Paragraph("Q&A", styles['Heading1']))
            for item in results['qa']:
                story.append(Paragraph(f"Q: {item['question']}", styles['Heading2']))
                for idx, opt in enumerate(item['options']):
                    story.append(Paragraph(f"{idx+1}. {opt}", styles['Normal']))
                story.append(Paragraph(f"Correct: {item['options'][item['correct']]}", styles['Normal']))
                story.append(Spacer(1, 6))

        if 'flashcards' in results:
            story.append(Paragraph("Flashcards", styles['Heading1']))
            for card in results['flashcards']:
                story.append(Paragraph(f"Term: {card['term']}", styles['Heading3']))
                story.append(Paragraph(f"Definition: {card['definition']}", styles['Normal']))
                story.append(Spacer(1, 6))

        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue(), 200, {'Content-Type': 'application/pdf', 'Content-Disposition': 'attachment; filename=study_guide.pdf'}

    elif format == 'markdown':
        md = "# Study Guide\n\n"
        if 'summary' in results:
            md += "## Summary\n\n" + markdown.html_to_markdown(results['summary']) + "\n\n"
        if 'qa' in results:
            md += "## Q&A\n\n"
            for item in results['qa']:
                md += f"**Q:** {item['question']}\n\n"
                md += "**Options:**\n"
                for idx, opt in enumerate(item['options']):
                    md += f"{idx+1}. {opt}\n"
                md += f"**Correct Answer:** {item['options'][item['correct']]}\n\n"
        if 'flashcards' in results:
            md += "## Flashcards\n\n"
            for card in results['flashcards']:
                md += f"- **{card['term']}**: {card['definition']}\n"
        return md, 200, {'Content-Type': 'text/markdown', 'Content-Disposition': 'attachment; filename=study_guide.md'}

    elif format == 'flashcards':
        flashcards = results.get('flashcards', [])
        return jsonify(flashcards), 200, {'Content-Disposition': 'attachment; filename=flashcards.json'}

    else:
        return jsonify({"error": "Invalid export format."}), 400

if __name__ == '__main__':
    # debug True for development; set to False for production
    app.run(debug=True, port=5000)

