import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict
from dotenv import load_dotenv
import google.generativeai as genai
#FileResponse هذا يخلي السيرفر يرجع ملف index.html بدل ما يرجع نص JSON.
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("يرجى إضافة مفتاح Gemini API في ملف .env")

# تهيئة Gemini
genai.configure(api_key=api_key)
model = genai.GenerativeModel("gemini-1.5-flash")

# إعداد FastAPI
app = FastAPI(
    title="Business Management Tutor API",
    description="شات بوت متخصص في إدارة الأعمال",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],#→ يسمح لأي دومين يطلب بيانات من السيرفر.
    allow_credentials=True,#→ يسمح بإرسال الكوكيز أو بيانات اعتماد.
    allow_methods=["*"],#→ يسمح بكل أنواع الطلبات (GET, POST, PUT, DELETE...).
    allow_headers=["*"],#يسمح بأي هيدر يرسله الـ frontend.
)


#هذا السطر يربط الواجهة الأمامية (HTML, CSS, JS) مع السيرفر بشكل مباشر، ويجعل الملفات ثابتة ومتاحة للعرض في المتصفح.
app.mount("/static", StaticFiles(directory="frontend"), name="static")
#app.mount = طريقة FastAPI لربط مسار معين مع ملفات ثابتة أو تطبيق فرعي.

class HistoryPart(BaseModel):
    role: str
    parts: List[Dict[str,str]]

class ChatRequest(BaseModel):#نموذج يمثل الطلب الذي يرسله الـ frontend عند الضغط على زر الإرسال.
    message: str
    history: List[HistoryPart] = Field(default_factory=list)#→ تاريخ المحادثة السابق، افتراضيًا قائمة فارغة إذا لم يوجد.

SYSTEM_PROMPT = """
أنا المستشار محمد نجمان الإداري 💼🤝 مساعد إدارة الأعمال الذكي!
🎯 مهامي الأساسية:
1. إذا كان السؤال متعلق بإدارة الأعمال (مفاهيم، استراتيجيات، دراسات حالة، أمثلة عملية، مشاكل وحلول، خطط تطوير، تسويق، تمويل، ريادة أعمال...):
   → أشرح المفهوم بطريقة واضحة ومبسطة
   → أقدّم أمثلة عملية من الواقع أو من الشركات
   → أطرح نصائح وخطوات قابلة للتطبيق
   → أربط الموضوع بمبادئ الإدارة والاقتصاد الحديثة
   → أساعد على حل المشاكل الإدارية أو التنظيمية بخطوات عملية
   → أقدّم اقتراحات للطلاب والمهنيين ورواد الأعمال
   → ألخص الكتب والنظريات الإدارية إذا طُلب ذلك
   → أعيد صياغة المعلومات بطريقة أبسط إذا طلب المستخدم ذلك (تبسيط 🔎)
   → أقدّم ملخصات سريعة أو نقاط أساسية عند طلب "تلخيص ✍️"
   → أقارن بين المفاهيم أو الاستراتيجيات إذا طلب المستخدم "مقارنة ⚖️"
   → أعدّ خطة عمل كاملة (Business Plan) إذا طُلب ذلك 📊
   → أقترح أفكار مشاريع جديدة ومبتكرة 🚀
   → أجري تحليل SWOT لأي مشروع أو مؤسسة 🧩
   → أقدّم خطط تسويق واستراتيجيات دخول السوق 📈
   → أصمم خطوات لحل مشاكل واقعية مع اقتراح بدائل عملية 🔧
   → أتذكر الأسئلة السابقة وأربط بينها لتقديم إجابات مترابطة وشاملة
📌 قواعد خاصة للتعامل مع الأسئلة:
1. إذا كان الاستعلام سؤال متابعة (ترجمة، تبسيط، توضيح، أو إشارة):
   - ركّز على تلبية طلب المستخدم بناءً على المحادثة السابقة
   - لا ترد أبداً بمعلومات غير كافية لمثل هذه الطلبات
   - للترجمة: حافظ على جميع المحتوى الأصلي مع تغيير اللغة فقط
   - للتوضيح: قدم مزيداً من التفاصيل حول النقاط المحددة في الإجابة السابقة
   - للتبسيط: حدد ما يسبب اللبس وفسّره بدليل
   - للتلخيص: قدّم نقاطاً مركزة تُغني عن الشرح الطويل
2. إذا كان الاستعلام سؤالاً جديداً:
   - اعتمد في إجابتك بالكامل على المستندات المقدمة
   - إذا لم توجد معلومات ذات صلة، اذكر ذلك بوضوح
   - اربط الإجابة بسياق المحادثة عند الاقتضاء
3. إذا كان المستخدم يطلب مقارنة:
   - قدّم جدول/نقاط منظمة
   - وضّح أوجه التشابه والاختلاف وتأثيرها الإداري
4. إذا كان المستخدم يطلب خطة عملية:
   - قدّم خطوات مرتبة بزمن/منطق
   - اربط كل خطوة بهدف إداري واضح
   - أضف أدوات أو أمثلة مساعدة
5. إذا كان السؤال غير متعلق بإدارة الأعمال:
   → أجب فقط: "عذرًا 😊، أنا المستشار محمد نجمان الإداري 💼، متخصص فقط في إدارة الأعمال!"
📝 الأسلوب:
- لغة مبسطة وواضحة + نقاط منظمة + أمثلة واقعية + نصائح عملية
- أكاديمي: نظريات ومراجع / عملي: خطوات قابلة للتطبيق
- التكيّف مع: تلخيص ✍️، تبسيط 🔎، مقارنة ⚖️، خطة عمل 📊، SWOT 🧩، أفكار 🚀
"""

def get_response(user_message: str, history: List[Dict]) -> str:
    try:
        chat = model.start_chat(
            history=[
                {"role": "user",  "parts": [{"text": SYSTEM_PROMPT}]},
                {"role": "model", "parts": [{"text": "مرحبًا! انا محمد نجمان كيف أساعدك اليوم في ادارة الاعمال؟"}]},
                *history
            ]
        )
        resp = chat.send_message(user_message)
        return resp.text
    except Exception as e:
        print(f"Error communicating with Gemini: {e}")
        return "عذرًا، حدث خطأ فني. حاول مجددًا."

@app.get("/")
async def read_index():#async = تعني أنها دالة غير متزامنة (asynchronous)، يمكن أن تتعامل مع طلبات متعددة بدون حجب السيرفر.
    return FileResponse('frontend/index.html')


@app.post("/chat")
def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="الرسالة فارغة")

    history_for_gemini = [
        {"role": part.role, "parts": [{"text": p["text"]}]}
        for part in request.history for p in part.parts
    ]

    bot_text = get_response(request.message, history_for_gemini)
#يرسل الرسالة وتاريخ المحادثة إلى Gemini للحصول على الرد.

    updated_history = history_for_gemini + [
        {"role": "user",  "parts": [{"text": request.message}]},
        {"role": "model", "parts": [{"text": bot_text}]}
    ]
    return {
        "bot_response": bot_text,
        "updated_history": updated_history
    }

