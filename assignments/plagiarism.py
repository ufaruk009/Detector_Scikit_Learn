import hashlib
import os
import zipfile

import pdfplumber
from docx import Document
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_NLTK_READY = False


def _ensure_nltk_data():
    global _NLTK_READY
    if _NLTK_READY:
        return
    import nltk

    for resource in ('punkt', 'punkt_tab', 'stopwords'):
        try:
            if resource == 'punkt':
                nltk.data.find('tokenizers/punkt')
            elif resource == 'punkt_tab':
                nltk.data.find('tokenizers/punkt_tab')
            else:
                nltk.data.find(f'corpora/{resource}')
        except LookupError:
            nltk.download(resource, quiet=True)
    _NLTK_READY = True


def calculate_file_hash(file_obj):
    sha256 = hashlib.sha256()
    for chunk in file_obj.chunks():
        sha256.update(chunk)
    if hasattr(file_obj, 'seek'):
        file_obj.seek(0)
    return sha256.hexdigest()


def calculate_file_hash_from_path(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(8192), b''):
            sha256.update(chunk)
    return sha256.hexdigest()


def preprocess_text(text):
    _ensure_nltk_data()
    text = text.lower()
    tokens = word_tokenize(text)
    stop_words = set(stopwords.words('english'))
    words = [
        word for word in tokens
        if word.isalnum() and word not in stop_words
    ]
    return ' '.join(words)


def extract_pdf_text(file_path):
    text = ''
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + '\n'
    return text


def extract_docx_text(file_path):
    document = Document(file_path)
    return '\n'.join(paragraph.text for paragraph in document.paragraphs)


def extract_zip_text(file_path):
    text_parts = []
    with zipfile.ZipFile(file_path, 'r') as archive:
        for name in archive.namelist():
            lower = name.lower()
            if lower.endswith('.txt'):
                with archive.open(name) as handle:
                    text_parts.append(handle.read().decode('utf-8', errors='ignore'))
            elif lower.endswith('.docx'):
                temp_path = file_path + '_extract.docx'
                with archive.open(name) as source, open(temp_path, 'wb') as target:
                    target.write(source.read())
                text_parts.append(extract_docx_text(temp_path))
                os.remove(temp_path)
    return '\n'.join(text_parts)


def extract_text_from_file(file_path):
    extension = os.path.splitext(file_path)[1].lower()
    if extension == '.pdf':
        return extract_pdf_text(file_path)
    if extension == '.docx':
        return extract_docx_text(file_path)
    if extension == '.zip':
        return extract_zip_text(file_path)
    return ''


def calculate_similarity(text1, text2):
    if not text1.strip() or not text2.strip():
        return 0.0

    processed1 = preprocess_text(text1)
    processed2 = preprocess_text(text2)
    if not processed1.strip() or not processed2.strip():
        return 0.0

    documents = [processed1, processed2]
    vectorizer = TfidfVectorizer()
    matrix = vectorizer.fit_transform(documents)
    similarity = cosine_similarity(matrix[0:1], matrix[1:2])
    return round(float(similarity[0][0]) * 100, 2)


def analyze_submission(submission, previous_submissions):
    file_path = submission.file.path
    submission.file_hash = calculate_file_hash_from_path(file_path)
    submission.extracted_text = extract_text_from_file(file_path)

    max_similarity = 0.0
    matched = None
    is_duplicate = False

    for other in previous_submissions:
        if other.file_hash and submission.file_hash == other.file_hash:
            is_duplicate = True
            max_similarity = 100.0
            matched = other
            break

        if submission.extracted_text and other.extracted_text:
            score = calculate_similarity(
                submission.extracted_text,
                other.extracted_text,
            )
            if score > max_similarity:
                max_similarity = score
                matched = other

    submission.similarity_score = max_similarity
    submission.matched_submission = matched
    submission.is_duplicate = is_duplicate
    return submission
