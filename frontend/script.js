const container = document.querySelector(".container");
const chatsContainer = document.querySelector(".chats-container");
const promptForm = document.querySelector(".prompt-form");
const promptInput = promptForm.querySelector(".prompt-input");
const fileInput = promptForm.querySelector("#file-input");
const fileUploadWrapper = promptForm.querySelector(".file-upload-wrapper");
const themeToggleBtn = document.querySelector("#theme-toggle-btn");
const stopResponseBtn = document.querySelector("#stop-response-btn");
const deleteChatsBtn = document.querySelector("#delete-chats-btn");

// عنوان الخادم المحلي لـ FastAPI
//const API_URL = "http://127.0.0.1:8000/chat";
const API_URL = "/chat";
let controller; // للتحكم في إيقاف الطلب
let typingInterval;
let chatHistory = []; // لتخزين سجل المحادثة
const userData = { message: "", file: {} }; // بيانات المستخدم (رسالة + ملف )

// تحميل الثيم من التخزين المحلي
const isLightTheme = localStorage.getItem("themeColor") === "light_mode";
document.body.classList.toggle("light-theme", isLightTheme);
themeToggleBtn.textContent = isLightTheme ? "dark_mode" : "light_mode";

// دالة لإنشاء عناصر الرسائل
const createMessageElement = (content, ...classes) => {
  const div = document.createElement("div");
  div.classList.add("message", ...classes);
  div.innerHTML = content;
  return div;
};

// التمرير إلى أسفل الحاوية
const scrollToBottom = () => {
  container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
};

// تأثير الكتابة لردود البوت
const typingEffect = (text, textElement, botMsgDiv) => {
  textElement.textContent = "";
  const words = text.split(" ");
  let wordIndex = 0;
  typingInterval = setInterval(() => {
    if (wordIndex < words.length) {
      textElement.textContent += (wordIndex === 0 ? "" : " ") + words[wordIndex++];
      scrollToBottom();
    } else {
      clearInterval(typingInterval);
      botMsgDiv.classList.remove("loading");
      document.body.classList.remove("bot-responding");
    }
  }, 40); // سرعة الكتابة
};

// إرسال الطلب إلى الواجهة الخلفية والحصول على الرد
const generateResponse = async (botMsgDiv) => {
  const textElement = botMsgDiv.querySelector(".message-text");
  controller = new AbortController();

  try {
    // إرسال رسالة المستخدم وسجل المحادثة إلى الخادم
    const response = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: userData.message,
        history: chatHistory,
      }),
      signal: controller.signal,
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || "حدث خطأ في الشبكة");
    }

    const data = await response.json();
    const responseText = data.bot_response;

    // عرض الرد مع تأثير الكتابة
    typingEffect(responseText, textElement, botMsgDiv);

    // تحديث سجل المحادثة بالبيانات الواردة من الخادم
    chatHistory = data.updated_history;
  } catch (error) {
    textElement.textContent =
      error.name === "AbortError"
        ? "تم إيقاف إنشاء الرد."
        : `عذرًا، حدث خطأ: ${error.message}`;
    textElement.style.color = "#d62939"; // لون الخطأ
    botMsgDiv.classList.remove("loading");
    document.body.classList.remove("bot-responding");
    scrollToBottom();
  } finally {
    userData.file = {}; // إعادة تعيين الملف بعد الإرسال
  }
};

// التعامل مع إرسال النموذج
const handleFormSubmit = (e) => {
  e.preventDefault();
  const userMessage = promptInput.value.trim();
  if (!userMessage || document.body.classList.contains("bot-responding")) return;

  userData.message = userMessage;
  promptInput.value = "";
  document.body.classList.add("chats-active", "bot-responding");
  fileUploadWrapper.classList.remove("file-attached", "img-attached", "active");

  // إنشاء رسالة المستخدم في الواجهة
  const userMsgHTML = `<p class="message-text"></p>`;
  const userMsgDiv = createMessageElement(userMsgHTML, "user-message");
  userMsgDiv.querySelector(".message-text").textContent = userData.message;
  chatsContainer.appendChild(userMsgDiv);
  scrollToBottom();

  setTimeout(() => {
    // إنشاء رسالة البوت (مؤقتة) وبدء طلب الرد
    const botMsgHTML = `<img class="avatar" src="https://www.gstatic.com/lamda/images/gemini_sparkle_v002_d47353b6ff62a586e122.svg" />
    <p class="message-text">لحظة من فضلك...</p>`;
    const botMsgDiv = createMessageElement(botMsgHTML, "bot-message", "loading" );
    chatsContainer.appendChild(botMsgDiv);
    scrollToBottom();
    generateResponse(botMsgDiv);
  }, 600);
};

// إيقاف استجابة البوت
stopResponseBtn.addEventListener("click", () => {
  if (controller) {
    controller.abort(); // إيقاف طلب fetch
  }
  clearInterval(typingInterval);
  const loadingMsg = chatsContainer.querySelector(".bot-message.loading");
  if (loadingMsg) loadingMsg.classList.remove("loading");
  document.body.classList.remove("bot-responding");
});

// تبديل الثيم (داكن/فاتح)
themeToggleBtn.addEventListener("click", () => {
  const isLightTheme = document.body.classList.toggle("light-theme");
  localStorage.setItem("themeColor", isLightTheme ? "light_mode" : "dark_mode");
  themeToggleBtn.textContent = isLightTheme ? "dark_mode" : "light_mode";
});

// حذف جميع المحادثات
deleteChatsBtn.addEventListener("click", () => {
  if (confirm("هل أنت متأكد من رغبتك في حذف جميع المحادثات؟")) {
    chatHistory = []; // مسح السجل
    chatsContainer.innerHTML = "";
    document.body.classList.remove("chats-active", "bot-responding");
  }
});

// التعامل مع النقر على الاقتراحات
document.querySelectorAll(".suggestions-item").forEach((suggestion) => {
  suggestion.addEventListener("click", () => {
    promptInput.value = suggestion.querySelector(".text").textContent;
    promptForm.dispatchEvent(new Event("submit"));
  });
});

// إضافة المستمعين للأحداث
promptForm.addEventListener("submit", handleFormSubmit);

// ملاحظة: تم تبسيط التعامل مع الملفات لأنه لم يكن جزءًا من الواجهة الخلفية
document.querySelector("#add-file-btn").addEventListener("click", () => {
  alert("ميزة رفع الملفات غير مدعومة في هذه النسخة.");
});
document.querySelector("#cancel-file-btn").addEventListener("click", () => {
  fileUploadWrapper.classList.remove("file-attached", "img-attached", "active");
});
