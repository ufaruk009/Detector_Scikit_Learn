# Web-Based Assignment Portal Management System

A Django web application for managing academic assignments with integrated plagiarism detection using **SHA-256**, **TF-IDF**, and **Cosine Similarity**.

## Features

- **Role-based access** for students, lecturers, and administrators
- **Assignment management** — create, edit, publish, and delete assignments
- **Online submission** — PDF, DOCX, and ZIP file uploads
- **Deadline enforcement** with late submission tracking
- **Plagiarism detection** — SHA-256 duplicate detection + TF-IDF text similarity
- **Grading & feedback** — lecturers can grade submissions and leave comments
- **Reports** — submission statistics, plagiarism flags, and performance metrics
- **Django Admin** — full administrative panel for system management

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, Django |
| Database | SQLite |
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5 |
| NLP/ML | NLTK, Scikit-learn |
| Document Processing | pdfplumber, python-docx |

## Setup

### 1. Install dependencies

```bash
py -m pip install -r requirements.txt
```

### 2. Run migrations

```bash
py manage.py migrate
```

### 3. Create a superuser (admin)

```bash
py manage.py createsuperuser
```

### 4. Start the development server

```bash
py manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser.

## Usage

1. **Register** as a Student or Lecturer
2. **Students** — view assignments, submit work, check grades
3. **Lecturers** — create assignments, review submissions, grade work, view plagiarism reports
4. **Administrators** — access `/admin/` to manage all users and records

## Project Structure

```
assignment_portal/     # Django project settings
assignments/           # Main application
  models.py            # Assignment, Submission, Feedback, UserProfile
  views.py             # Role-based views
  forms.py             # Registration, assignment, submission forms
  plagiarism.py        # SHA-256, TF-IDF, cosine similarity
  admin.py             # Django admin configuration
templates/             # HTML templates (Bootstrap 5)
static/                # CSS and static assets
media/                 # Uploaded assignment files
```

## Plagiarism Detection

On each submission, the system:

1. Computes a **SHA-256 hash** of the uploaded file for exact duplicate detection
2. Extracts text from PDF/DOCX/ZIP files
3. Preprocesses text using NLTK (tokenization, stop-word removal)
4. Calculates **TF-IDF vectors** and **cosine similarity** against prior submissions
5. Stores the highest similarity score and flags potential plagiarism
