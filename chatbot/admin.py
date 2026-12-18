from .models import Document,DocumentChunk,ChatHistory
from django.contrib import admin

# Register your models here.
admin.site.register(Document)
admin.site.register(DocumentChunk)
admin.site.register(ChatHistory)