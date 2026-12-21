from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler
import traceback
from config import TOKEN
from handlers import start_command, help_command, handle_message, handle_button_click, error
from db_connection import conn, select, get_due_reminders, mark_reminded,reschedule_event, get_events_to_reschedule

if __name__ == '__main__':
    print('Starting bot...')
    app = Application.builder().token(TOKEN).build()

    async def check_reminders(context):
        print("Checking reminders...")

        reminders = get_due_reminders()
        print("Found reminders:", reminders)

        for event_id, user_tg_id, title, start_time in reminders:
            try:
                print("Sending reminder...")

                await context.bot.send_message(
                    chat_id=user_tg_id,
                    text=f"⏰ Reminder:\n{title} at {start_time.strftime('%H:%M')}"
                )

                print("Message sent!")

                mark_reminded(event_id)
                print("Reminder marked as sent!")
                reschedule_event(event_id)
                print("Event rescheduled")
            except Exception:
                traceback.print_exc()
    async def rescheduling(context):
        events_to_reschedule = get_events_to_reschedule()
        for (event_id,) in events_to_reschedule:
            try:
                reschedule_event(event_id)
            except:
                traceback.print_exc()


    app.job_queue.run_repeating(check_reminders, interval = 60, first = 3)
    app.job_queue.run_repeating(rescheduling, interval = 60, first = 0)

    app.add_handler(CommandHandler('start',start_command))
    app.add_handler(CommandHandler('help',help_command))
    app.add_handler(CallbackQueryHandler(handle_button_click))

    #Messages
    app.add_handler(MessageHandler(filters.TEXT, handle_message))

    #Errors
    app.add_error_handler(error)

    #Polling
    print('Polling...')
    app.run_polling(poll_interval=1)

