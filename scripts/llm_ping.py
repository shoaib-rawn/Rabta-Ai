from app.services.chatbot import client, model_options

try:
    response = client.responses.create(**model_options(), input="Say OK")
    print("OK:", response.output_text)
    print("tokens:", response.usage.total_tokens if response.usage else "n/a")
except Exception as error:
    print(type(error).__name__)
    print(error)
