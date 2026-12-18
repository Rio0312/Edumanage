from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_document, name='upload_document'),
    path('chat/', views.chat_view, name='chat_view'),
    path('delete/<int:document_id>/', views.delete_document, name='delete_document'),
    path('api/', views.chatbot_api, name='chatbot_api'),
]