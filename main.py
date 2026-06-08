import os
import json
import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest
from quart import Quart, request, Response

# ==================== التهيئة الأساسية ====================
# توكن البوت الذي حصلت عليه من BotFather
BOT_TOKEN = "8613169917:AAEm7vlevG4gRFkhzvgenr3G5cjnyqW_law"

# معرفات الملفات الثابتة من Google Drive (ضعها هنا كما هي)
TEMPLATE_DOC_ID = "1v-krmY88tywd56uoueJaSEZ_VKnRmCuNwvyFcwiElEo"
OUTPUT_FOLDER_ID = "1W5tvc41D8am2saOSuB53NpxKqawTeY4S"

# تطبيق Quart لاستقبال الـ Webhooks
app_quart = Quart(__name__)

# إعدادات البوت (طلب HTTP غير متزامن)
request_context = HTTPXRequest(http_version="1.1")
application = Application.builder().token(BOT_TOKEN).request(request_context).build()

# ==================== دوال البوت الأساسية ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "مرحبًا! أنا بوت PDF. أرسل لي البيانات بهذا الشكل:\n\n"
        "الاسم: أحمد محمد\n"
        "قطعة الأرض: قطعة 36"
    )

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    # هنا يمكنك وضع كود تحليل النص وإنشاء PDF كما في سكريبت Apps Script
    await update.message.reply_text(f"تم استلام طلبك: {text}")

# إضافة معالج الأوامر
application.add_handler(CommandHandler("start", start))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))

# ==================== إعداد Webhook ====================
async def setup_webhook():
    # الرابط الذي سيعطيك إياه Render بعد النشر
    render_url = os.environ.get("RENDER_URL")
    if not render_url:
        logging.error("RENDER_URL غير معرف في المتغيرات البيئية")
        return
    webhook_url = f"{render_url}/webhook"
    await application.bot.set_webhook(webhook_url)
    logging.info(f"Webhook تم تعيينه على: {webhook_url}")

@app_quart.route("/webhook", methods=["POST"])
async def webhook():
    """نقطة دخول الـ Webhook من Telegram"""
    body = await request.get_data()
    try:
        update = Update.de_json(json.loads(body), application.bot)
        await application.process_update(update)
    except Exception as e:
        logging.error(f"خطأ في معالجة التحديث: {e}")
    return Response(status=200)

@app_quart.route("/healthcheck", methods=["GET"])
async def healthcheck():
    """نقطة للتحقق من صحة الخدمة (مطلوبة من Render)"""
    return Response(status=200)

# ==================== تشغيل الخادم ====================
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    loop = asyncio.new_event_loop()
    loop.run_until_complete(setup_webhook())
    # تشغيل خادم Quart (مطلوب لاستقبال الـ Webhooks)
    app_quart.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))