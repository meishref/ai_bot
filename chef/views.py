from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

from .ai_chef import chef_chat


def home(request):
    return render(request, "index.html")


@csrf_exempt
def chef_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)

    body = json.loads(request.body)

    user_input = body.get("message")
    image = body.get("image")

    if not request.session.session_key:
        request.session.create()

    thread_id = request.session.session_key

    result = chef_chat(user_input, image, thread_id)

    return JsonResponse(result)