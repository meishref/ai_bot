from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import base64

from .ai_agent import nutrition_chat


def home(request):
    return render(request, "index.html")


@csrf_exempt
def api(request):

    if request.method != "POST":
        return JsonResponse({"error": "POST only"})

    text = request.POST.get("message")
    image_file = request.FILES.get("image")

    image_base64 = None

    if image_file:
        image_base64 = base64.b64encode(image_file.read()).decode("utf-8")

    if not request.session.session_key:
        request.session.create()

    thread_id = request.session.session_key

    result = nutrition_chat(text, image_base64, thread_id)

    return JsonResponse({"response": result})