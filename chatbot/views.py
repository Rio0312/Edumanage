from django.contrib import messages
from django.shortcuts import render,redirect
from accounts.models import Profile
from chatbot.forms import DocumentForm
from .models import Document
from .pdf_processor import process_document
from .rag_pipeline import get_rag_response
from .vector_store import delete_document_chunks
from django.shortcuts import get_object_or_404
from .models import Document, DocumentChunk, ChatHistory
from django.http import JsonResponse
def upload_document(request):
    profile=Profile.objects.filter(user=request.user).first()
    if not request.user.is_superuser:
        if profile is None or profile.role != 'teacher':
            return redirect('login')

    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.uploaded_by = request.user
            document.save()
            process_document(document)
            messages.success(request, 'Document uploaded successfully.')
            return redirect('upload_document')
    else:
        form = DocumentForm()
    documents = Document.objects.all().order_by('-uploaded_at')
    context = {
            'form': form,
            'documents': documents,
        }
    return render(request, 'chatbot/upload_document.html', context)

def chat_view(request):
    profile=Profile.objects.filter(user=request.user).first()
    if request.user.is_superuser:
        dashboard_url = '/admin/'
    elif profile and profile.role == 'teacher':
        dashboard_url = 'teacher_dashboard'
    elif profile and profile.role == 'student':
        dashboard_url = 'student_dashboard'
    else:
        return redirect('login')
    answer=None
    question=""
    if request.method == 'POST':
        question = request.POST.get('question','').strip()
        if question:
            response= get_rag_response(question)
            answer=response['answer']
            source=response['source']
            ChatHistory.objects.create(user=request.user, question=question, answer=answer)
    history = ChatHistory.objects.filter(user=request.user).order_by('created_at')
    context = {
        'question': question,
        'answer': answer,
        'source': source if answer else None,
        'dashboard_url': dashboard_url,
        'history': history,
    }
    return render(request, 'chatbot/chat.html', context)

def delete_document(request, document_id):
    profile=Profile.objects.filter(user=request.user).first()
    if not request.user.is_superuser:
        if profile is None or profile.role != 'teacher':
            return redirect('login')

    if request.method == 'POST':
        document=get_object_or_404(Document, id=document_id) 
        if not request.user.is_superuser:
            if document.uploaded_by != request.user:
                messages.error(request, 'You do not have permission to delete this document.') 
                return redirect('upload_document') 
        delete_document_chunks(document.id)
        document.delete()
        messages.success(request, 'Document deleted successfully.')
    return redirect('upload_document') 


def chatbot_api(request):

    if request.method not in ['GET', 'POST']:
        return JsonResponse(
            {'error': 'Invalid request method.'},
            status=405
        )

    profile = Profile.objects.filter(user=request.user).first()

    if not request.user.is_superuser:
        if profile is None or profile.role not in ['teacher', 'student']:
            return JsonResponse(
                {'error': 'Unauthorized access.'},
                status=403
            )

    # GET: Load previous chat history
    if request.method == 'GET':

        history = ChatHistory.objects.filter(
            user=request.user
        ).order_by('-created_at')[:50]

        return JsonResponse({
            'history': [
                {
                    'question': item.question,
                    'answer': item.answer
                }
                for item in reversed(list(history))
            ]
        })

    # POST: Process a new question
    question = request.POST.get('question', '').strip()

    if not question:
        return JsonResponse(
            {'error': 'Question is required.'},
            status=400
        )

    rag_result = get_rag_response(question)

    answer = rag_result['answer']
    source = rag_result['source']

    ChatHistory.objects.create(
        user=request.user,
        question=question,
        answer=answer
    )

    return JsonResponse({
        'answer': answer,
        'source': source,
        'question': question
    })
