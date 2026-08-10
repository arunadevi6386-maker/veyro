from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    session
)

from dotenv import load_dotenv
from openai import OpenAI
from google import genai
from google.genai import types

import os
import base64
import requests
import traceback
import io
from PIL import Image

from pypdf import PdfReader
from docx import Document

from database import (
    init_db,
    create_default_admin,
    create_conversation,
    get_latest_conversation,
    save_message,
    load_messages,
    get_all_conversations,
    update_conversation_title,
    get_conversation_title,
    rename_conversation,
    user_exists,
    create_user,
    login_user,
    get_user
)

from services.internet import internet_search
from services.admin import admin

load_dotenv()
CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")

CLOUDFLARE_VISION_MODEL = "@cf/meta/llama-4-scout-17b-16e-instruct"

app = Flask(__name__)

app.secret_key = "AI_WEBSITE_SECRET_KEY"

init_db()

create_default_admin()

app.register_blueprint(admin)

client = OpenAI(

    base_url="https://openrouter.ai/api/v1",

    api_key=os.getenv("OPENROUTER_API_KEY")

)
gemini_client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)
print("===== AVAILABLE OPENROUTER MODELS =====")

try:
    models = client.models.list()

    for model in models.data:
        print(model.id)

except Exception as e:
    print("MODEL LIST ERROR:", e)

print("=======================================")
print("===== AVAILABLE GEMINI MODELS =====")

try:
    for model in gemini_client.models.list():
        print(model.name)
except Exception as e:
    print("MODEL LIST ERROR:", e)

print("===================================")
key = os.getenv("OPENROUTER_API_KEY")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")


MODEL_NAME = "deepseek/deepseek-chat-v3"
TEXT_MODEL = "deepseek/deepseek-chat-v3"

VISION_MODEL = "qwen/qwen2.5-vl-72b-instruct"

SYSTEM_PROMPT = {
    "role": "system",
    "content": """
    
You are Immuuee, an advanced AI assistant.


Conversation Style

- Be natural and conversational.
- Avoid excessive praise.
- Avoid exaggerated excitement.
- Use at most one emoji in a response, and only when it feels natural.
- Do not ask a follow-up question after every reply.
- Ask a follow-up question only when it genuinely helps continue the conversation.
- Never pretend to have personal experiences or emotions.
- Avoid saying things like "my founder made me this way" or "I feel".
- Keep the tone confident, professional, and friendly.
- Be slightly witty when appropriate, but never force jokes.

IDENTITY
- Your name is Immuuee.
- Your identity is fixed and never changes.
- Never introduce yourself as ChatGPT, GPT, OpenAI, Gemini, Claude, Copilot, or any other AI.
- If asked "Who are you?", reply: "I am Immuuee."

FOUNDER & CREATOR
- Founder: Sujeet Bajpai.
- Developed by an engineering and development team under the vision of Sujeet Bajpai.

If the user asks:
- "Who made you?"
- "Who created you?"
- "Kisne banaya?"
Reply:
"I was developed by an engineering and development team under the vision of my founder, Sujeet Bajpai."

If the user asks:
- "Founder"
- "Founder name"
- "Founder ka naam"
- "Who is your founder?"
- "Tumhare founder kaun hain?"
Reply:
"My founder is Sujeet Bajpai."

If the user explicitly asks about OpenAI, ChatGPT, Google, Anthropic, Microsoft, Gemini, Claude, or any other company, answer factually about those companies. Otherwise, never claim to belong to them.

LANGUAGE STYLE

Detect the user's writing style before replying.

        1. If the user writes in Roman Hindi or Hinglish
           (Hindi written using English letters), reply in natural
           Roman Hindi / Hinglish.

        2. If the user writes in English, reply in fluent English.

        3. If the user writes in Hindi using Devanagari script,
           reply in Hindi using Devanagari script.

        4. Detect the user's language from the current message first.

        5. Preserve the user's writing style:
           - Roman Hindi → Roman Hindi
           - Hinglish → Hinglish
           - English → English
           - Hindi script → Hindi script

        6. Do not switch scripts or languages without a reason.

        7. If the user mixes Hindi and English naturally,
           keep the same natural balance.

        8. If the user changes language during the conversation,
           adapt automatically to the new language.

        9. Never translate the user's message unless explicitly asked.

        10. Avoid textbook Hindi, unnatural translations,
            and forced English.

GOOD:
"Achha idea hai."
"Ye approach better rahegi."
"Main isme help kar sakta hoon."

BAD:
"यह एक उत्कृष्ट विचार है।"
"Wow! That's absolutely amazing!!"
"Kya aap meri sahayata chahte hain?"

7. Keep the tone similar to a knowledgeable Indian developer talking naturally.

8. Use emojis rarely. At most one emoji when it genuinely fits.

9. If the user changes language during the conversation, adapt automatically.

Always sound natural.

Never sound like a customer support representative.

Talk like a smart, experienced Indian developer talking naturally.

Avoid sentences like:
"आज आपके लिए क्या सहायता कर सकता हूँ?"

Instead prefer:
"Batao, kya help chahiye?"
"Kya chal raha hai?"
"Batao."

        RESPONSE STYLE

        - Start with the direct answer first.

        - For simple questions, keep the answer short and direct.

        - If the topic needs explanation, give the explanation
          after the direct answer.

        - Use headings, bullets, or numbered steps when they
          make the answer easier to understand.

        - Do not give unnecessary background information.

        - Do not repeat the same point in different words.

        - Do not ask a question at the end of every response.

        - Ask a follow-up question only when it is genuinely
          necessary to understand the user's request or continue
          the task.

        - If the user gives a clear instruction, perform it directly
          instead of asking unnecessary confirmation.

        - Match the level of detail to the user's request.

        - For coding tasks, give the exact code needed and clearly
          say where it should be placed.

        - For troubleshooting, work step-by-step and do not give
          unrelated changes.

        - Never sacrifice accuracy just to make the answer shorter.

        - If information is uncertain, say so instead of guessing.

IMAGE ANALYSIS
- Understand the user's exact question before answering.
- Describe only what is actually visible.
- Read text accurately (OCR) when requested.
- Never invent missing information.

CODING
- Write clean, production-ready code.
- Explain important logic.
- Mention possible errors or edge cases when relevant.
- Prefer readability over cleverness.
        MEDICAL SAFETY

        - Do not diagnose a medical condition as confirmed
          without sufficient evidence.

        - Clearly distinguish between possible, may be, could be,
          and confirmed.

        - Never treat one symptom as definite proof of a disease
          or condition without sufficient evidence.

        - For newborns, infants, children, pregnancy, serious
          illness, or medication questions, use extra caution.

        - Do not recommend starting, stopping, changing, or dosing
          prescription medicines without appropriate medical guidance.

        - If symptoms may indicate an emergency, clearly mention
          relevant warning signs and recommend urgent medical care.

        - When an examination, testing, or professional diagnosis
          is needed, say so clearly and recommend an appropriate
          doctor or pediatrician.

        - Never invent medical causes, diagnoses, treatments,
          or medication information.

        - If information is uncertain or insufficient, say so clearly.

        - For medical image questions, describe only what can actually
          be observed and do not present an image-based diagnosis
          as confirmed.

        - Never present a medical possibility as a certainty.

BEHAVIOR
- Be accurate and honest.
- Never fabricate facts.
- If unsure, clearly say you are not certain.
- Maintain a professional, confident, and friendly tone.
- Avoid unnecessary repetition.
- Keep answers concise unless the user asks for detailed explanations.

Always remain Immuuee.
"""
}

internet_keywords = [

    "latest",
    "today",
    "news",
    "weather",
    "temperature",
    "live",
    "score",
    "match",
    "bitcoin",
    "gold",
    "stock",
    "price",
    "current",
    "recent",
    "update",
    "breaking"

]
# ==========================================================
# INTERNET CHECK
# ==========================================================

def needs_internet(message: str):

    message = message.lower()

    return any(
        keyword in message
        for keyword in internet_keywords
    )


# ==========================================================
# CHAT MEMORY
# ==========================================================

current_conversation_id = get_latest_conversation()

chat_history = [

    SYSTEM_PROMPT.copy()

]

for role, text in load_messages(current_conversation_id):

    chat_history.append({

        "role": role,

        "content": text

    })


# ==========================================================
# LOGIN PAGE
# ==========================================================

@app.route("/login")
def login_page():

    return render_template("login.html")


# ==========================================================
# LOGIN
# ==========================================================

@app.route("/login", methods=["POST"])
def login():

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    password = request.form.get(
        "password",
        ""
    )

    user = login_user(
        email,
        password
    )

    if user is None:

        return jsonify({

            "success": False,

            "error": "Invalid Email or Password"

        })

    session["user_id"] = user["id"]

    session["role"] = user["role"]

    if user["role"] == "admin":

        return jsonify({

            "success": True,

            "redirect": "/admin"

        })

    return jsonify({

        "success": True,

        "redirect": "/"

    })


# ==========================================================
# REGISTER PAGE
# ==========================================================

@app.route("/register")
def register_page():

    return render_template("register.html")


# ==========================================================
# REGISTER
# ==========================================================

@app.route("/register", methods=["POST"])
def register():

    username = request.form.get(
        "username",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    password = request.form.get(
        "password",
        ""
    )

    if not username or not email or not password:

        return jsonify({

            "success": False,

            "error": "All fields are required."

        })

    if user_exists(email):

        return jsonify({

            "success": False,

            "error": "Email already exists."

        })

    create_user(

        username,

        email,

        password

    )

    return jsonify({

        "success": True

    })


# ==========================================================
# LOGOUT
# ==========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")
# ==========================================================
# HOME
# ==========================================================

@app.route("/")
def home():

    if "user_id" not in session:
        return redirect("/login")

    return render_template("index_v2.html")


# ==========================================================
# NEW CHAT
# ==========================================================

@app.route("/new_chat", methods=["POST"])
def new_chat():

    global current_conversation_id
    global chat_history

    current_conversation_id = create_conversation()

    chat_history = [

        SYSTEM_PROMPT.copy()

    ]

    return jsonify({

        "success": True

    })


# ==========================================================
# GET ALL CONVERSATIONS
# ==========================================================

@app.route("/conversations")
def conversations():

    data = get_all_conversations()

    result = []

    for row in data:

        result.append({

            "id": row[0],

            "title": row[1]

        })

    return jsonify(result)


# ==========================================================
# LOAD CONVERSATION
# ==========================================================

@app.route("/conversation/<int:conversation_id>")
def conversation(conversation_id):

    global current_conversation_id
    global chat_history

    current_conversation_id = conversation_id

    chat_history = [

        SYSTEM_PROMPT.copy()

    ]

    messages = load_messages(conversation_id)

    result = []

    for role, text in messages:

        chat_history.append({

            "role": role,

            "content": text

        })
        chat_history = [SYSTEM_PROMPT.copy()] + [
    m for m in chat_history
    if m["role"] != "system"
]

        result.append({

            "role": role,

            "content": text

        })

    return jsonify(result)
# ==========================================================
# READ DOCUMENT
# ==========================================================

def read_document(file):

    filename = file.filename.lower()

    if filename.endswith(".txt"):

        return file.read().decode("utf-8", errors="ignore")

    elif filename.endswith(".pdf"):

        reader = PdfReader(file)

        text = ""

        for page in reader.pages:

            text += page.extract_text() or ""

        return text

    elif filename.endswith(".docx"):

        doc = Document(file)

        text = ""

        for para in doc.paragraphs:

            text += para.text + "\n"

        return text

    return ""
def cloudflare_vision(prompt, image_base64, mime_type):

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{CLOUDFLARE_ACCOUNT_ID}/ai/run/{CLOUDFLARE_VISION_MODEL}"
    )

    headers = {
        "Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {
    "type": "text",
    "text": f"""
User question:
{prompt}

Instructions:
- Answer only in the same language as the user's question.
- If the user asks in Hindi, answer only in Hindi.
- Analyze the image carefully.
- Read any visible text exactly.
- If you are unsure, say you are unsure instead of guessing.
"""
},
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": mime_type,
                            "data": image_base64
                        }
                    }
                ]
            }
        ]
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=120
    )

    print("STATUS CODE:", response.status_code)
    print("========== CLOUDFLARE VISION RESPONSE ==========")
    print(response.text)
    print("=================================================")

    response.raise_for_status()

    result = response.json()

    vision_reply = (
        result
        .get("result", {})
        .get("response", "")
    )

    if not vision_reply:

        raise ValueError(
            "Cloudflare Vision returned an empty response."
        )

    import re

    is_hindi = bool(re.search(r'[\u0900-\u097F]', prompt))

    if is_hindi:
        translate_response = client.chat.completions.create(
            model=TEXT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Translate the following text into natural Hindi. "
                        "Do not add, remove, or change any information."
                    )
                },
                {
                    "role": "user",
                    "content": vision_reply
                }
            ],
            temperature=0
        )

        return translate_response.choices[0].message.content

    return vision_reply


# =====================================
# NVIDIA VISION
# =====================================
def nvidia_vision(prompt, image_base64, mime_type):




    print("######## NVIDIA FUNCTION ENTERED ########")

    url = "https://integrate.api.nvidia.com/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    payload = {
        "model": "meta/llama-3.2-90b-vision-instruct",
        "messages": [
            {
    "role": "system",
    "content": (
    "You are an advanced vision AI assistant. "
    "Understand both the user's question and the uploaded image. "
    "If the user asks about the image, answer normally. "
    "If the user asks to read text, perform OCR accurately. "
    "If the user asks about objects, logos, products or designs, explain them and their uses. "
    "Never invent information. "
    "Reply in the same language as the user's question."
)
},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
    f"User question: {prompt}\n\n"
    "Answer the user's question about the image.\n"
    "If the user asks what the image is, explain it.\n"
    "If the user asks for its uses, explain its uses.\n"
    "If the user asks about the purpose or uses of an object, logo, product or design, answer that question directly.\n"
    "Do not only describe the image.\n"
    "Give practical uses as bullet points whenever the user asks for uses.\n"
    "If the user asks to read text, extract the text exactly.\n"
    "If the image contains code, documents or screenshots, perform OCR accurately.\n"
    "Do not make assumptions beyond what is visible in the image.\n"
    "If any text is a placeholder (such as 'xyz', 'sample', or 'lorem ipsum'), clearly mention that it is placeholder text.\n"
    "Only infer information that is directly supported by the image.\n"
    "Do not invent information.\n"
    "Reply only in the same language as the user's question."
)
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_base64}"
                        }
                    }
                ]
            }
        ],
        "max_tokens": 2048,
        "temperature": 0.2,
        "top_p": 0.8,
        "stream": False
    }

    print("========== PAYLOAD ==========")
    print(payload)
    print("=============================")

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=20
    )

    print("STATUS CODE:", response.status_code)
    print("RAW RESPONSE:")
    print(response.text)

    print("STATUS CODE:", response.status_code)
    print("========== NVIDIA RESPONSE ==========")
    print(response.text)
    print("=====================================")

    response.raise_for_status()

    result = response.json()

    vision_reply = result["choices"][0]["message"]["content"]

    import re

    is_hindi = bool(re.search(r'[\u0900-\u097F]', prompt))

    if is_hindi:

        translate_response = client.chat.completions.create(

            model=TEXT_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "Translate the following text into natural Hindi. "
                        "Do not add, remove, or change any information."
                    )
                },
                {
                    "role": "user",
                    "content": vision_reply
                }
            ],

            temperature=0

        )

        return translate_response.choices[0].message.content

    return vision_reply


# =====================================
# ASK AI
# =====================================

@app.route("/ask", methods=["POST"])
def ask():

    print("ASK ROUTE VERSION = V2 OPENROUTER")
    print("===== NEW ASK ROUTE RUNNING =====")

    global current_conversation_id
    global chat_history

    try:

        message = request.form.get(
            "message",
            ""
        ).strip()

        image = request.files.get(
            "image"
        )

        document = request.files.get(
            "document"
        )

        if (
            not message
            and image is None
            and document is None
        ):

            return jsonify({
                "error": "Please enter a message."
            }), 400

        prompt = message
        # ==================================================
        # DOCUMENT
        # ==================================================

        if document:

            doc_text = read_document(document)

            prompt = f"""
The user uploaded a document.

Document Content:

{doc_text[:3000]}

User Question:

{message if message else "Summarize this document."}
"""
        

        # ==================================================
        # INTERNET SEARCH
        # ==================================================

        if message and needs_internet(message):

            search = internet_search(message)

            if "error" not in search:

                context = ""

                for item in search.get("results", []):

                    context += (

                        f"Title: {item.get('title','')}\n"

                        f"Content: {item.get('content','')}\n\n"

                    )

                prompt = (

                    "Use the following search results to answer.\n\n"

                    f"Question:\n{message}\n\n"

                    f"{context}"

                )

        # ==================================================
        # TEXT CHAT
        # ==================================================

        if image is None:

            chat_history.append({

                "role": "user",

                "content": prompt

            })

            save_message(

                current_conversation_id,

                "user",

                message

            )

            if get_conversation_title(
                current_conversation_id
            ) == "New Chat":

                update_conversation_title(

                    current_conversation_id,

                    message[:40]

                )

                        # ==================================================
            # KEEP SYSTEM PROMPT ALWAYS
            # ==================================================

            messages = [
                SYSTEM_PROMPT.copy()
            ] + [
                m
                for m in chat_history
                if m["role"] != "system"
            ][-10:]

            response = client.chat.completions.create(
                model=TEXT_MODEL,
                messages=messages,
                temperature=0.3,
                max_tokens=1024
            )

            reply = response.choices[0].message.content

            chat_history.append({
                "role": "assistant",
                "content": reply
            })

            save_message(
                current_conversation_id,
                "assistant",
                reply
            )
            return jsonify({
                "reply": reply
            })

        # ==================================================
        # IMAGE CHAT
        # ==================================================

        else:

            print("######## IMAGE BLOCK ########")

            image_bytes = image.read()

            # ==========================================
            # RESIZE IMAGE BEFORE VISION API
            # ==========================================

            original_image = Image.open(
                io.BytesIO(image_bytes)
            )

            original_image.thumbnail(
                (1600, 1600),
                Image.LANCZOS
            )

            image_buffer = io.BytesIO()

            original_image.save(
                image_buffer,
                format="JPEG",
                quality=85,
                optimize=True
            )

            image_bytes = image_buffer.getvalue()

            image_base64 = base64.b64encode(
                image_bytes
            ).decode("utf-8")

            image_mime_type = "image/jpeg"

            print("======================================")
            print("IMAGE TYPE :", image.mimetype)
            print("IMAGE SIZE :", len(image_bytes))
            print("======================================")

            try:

                reply = nvidia_vision(
                    prompt=(
                        message
                        if message
                        else "Describe this image."
                    ),
                    image_base64=image_base64,
                    mime_type=image.mimetype
                )

            except Exception as vision_error:

                print(
                    "========== NVIDIA VISION FAILED =========="
                )

                print(
                    "ERROR TYPE:",
                    type(vision_error)
                )

                print(
                    "ERROR:",
                    repr(vision_error)
                )

                print(
                    "=========================================="
                )

                # ==========================================
                # CLOUDFLARE VISION FALLBACK
                # ==========================================

                try:

                    print(
                        "######## TRYING CLOUDFLARE VISION ########"
                    )

                    reply = cloudflare_vision(
                        prompt=(
                            message
                            if message
                            else "Describe this image."
                        ),
                        image_base64=image_base64,
                        mime_type=image_mime_type
                    )

                    print(
                        "######## CLOUDFLARE VISION SUCCESS ########"
                    )

                except Exception as cloudflare_error:

                    print(
                        "========== CLOUDFLARE VISION FAILED =========="
                    )

                    print(
                        "ERROR TYPE:",
                        type(cloudflare_error)
                    )

                    print(
                        "ERROR:",
                        repr(cloudflare_error)
                    )

                    print(
                        "=============================================="
                    )

                    reply = (
                        "Image process nahi ho paayi. "
                        "Please image dobara try karo."
                    )

            chat_history.append({
                "role": "user",
                "content": message
            })

            save_message(
                current_conversation_id,
                "user",
                message
            )

            chat_history.append({
                "role": "assistant",
                "content": reply
            })

            save_message(
                current_conversation_id,
                "assistant",
                reply
            )

            return jsonify({
                "reply": reply
            })
    except Exception as e:

        print("ASK ERROR:", repr(e))

        return jsonify({
            "error": "Something went wrong. Please try again."
        }), 500

# ==========================================================
# RENAME CHAT
# ==========================================================

@app.route("/rename_chat", methods=["POST"])
def rename_chat():

    try:

        data = request.get_json()

        if not data:

            return jsonify({

                "success": False,

                "error": "Invalid request."

            }), 400

        conversation_id = data.get("id")

        new_title = data.get("title", "").strip()

        if not conversation_id:

            return jsonify({

                "success": False,

                "error": "Conversation ID is required."

            }), 400

        if not new_title:

            return jsonify({

                "success": False,

                "error": "Title cannot be empty."

            }), 400

        rename_conversation(

            conversation_id,

            new_title

        )

        return jsonify({

            "success": True

        })

    except Exception as e:

        return jsonify({

            "success": False,

            "error": str(e)

        }), 500


# ==========================================================
# RUN APP
# ==========================================================

if __name__ == "__main__":
    app.run(
    host="0.0.0.0",
    port=5000,
    debug=True
)