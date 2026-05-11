from __future__ import annotations

from telegram.ext import Application, CommandHandler, MessageHandler, filters

from bot.handlers import UploadHandler


def build_application(bot_token: str, upload_handler: UploadHandler) -> Application:
    application = Application.builder().token(bot_token).build()
    application.add_handler(CommandHandler("start", upload_handler.start))
    application.add_handler(MessageHandler(filters.Document.ALL, upload_handler.handle_document))
    return application
