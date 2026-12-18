
import re

ACADEMIC_KEYWORDS = [
    "study", "subject", "course", "exam", "attendance",
    "marks", "grade", "college", "university",
    "assignment", "project", "programming", "python",
    "computer", "software", "database", "network",
    "artificial intelligence", "machine learning",
    "deep learning", "nlp", "rag", "algorithm",
    "mathematics", "science", "education", "academic",
    "student", "teacher", "syllabus", "regulation",
    "semester", "fee", "admission","natural language processing","operating system",
    "data structure","computer science","web development","software development",
    "cloud computing","cyber security","computer network","class","classes",
    "attend","attended","attendance requirement","number of classes",
    "examination hall", "hall ticke","plagiarism","assignment","assignments","academic misconduct","java","c++","c#","javascript","html","css","sql","database management system",
    "data analysis","data visualization","data mining","data science","data engineering",
]


def is_academic_question(question):

    question = question.lower()

    for keyword in ACADEMIC_KEYWORDS:
        if re.search(r'\b' + re.escape(keyword) + r'\b', question):
            return True

    return False
COLLEGE_SPECIFIC_KEYWORDS = [
    "our college",
    "college rules",
    "college regulations",
    "minimum attendance",
    "attendance percentage",
    "attendance requirement",
    "exam rules",
    "examination rules",
    "exam regulations",
    "semester rules",
    "fee structure",
    "college fees",
    "admission rules",
    "academic regulations",
    "university regulations",
    "leave rules",
    "internal marks",
    "passing marks",
    "eligibility criteria",
]


def is_college_specific_question(question):
    question = question.lower()

    for keyword in COLLEGE_SPECIFIC_KEYWORDS:
        if keyword in question:
            return True

    return False