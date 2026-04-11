from typing import Tuple
import pika, json, os
from flask import render_template
import time

BROKER_URL = os.getenv("RABBIT_MQ_URL")

_connection = None
_channel = None

#Broker initialisation
async def get_connection_and_channel():
    global _connection, _channel
    try:
        if _connection and _connection.is_open and _channel and _channel.is_open:
            return _connection, _channel

        params = pika.URLParameters(BROKER_URL)
        _connection = pika.BlockingConnection(params)
        _channel = _connection.channel()
        return _connection, _channel
    except Exception as e:
        _connection, _channel = None, None
        raise e


async def send_email(Subject, recepients, message) -> Tuple[bool, str]:
    try:
        _, channel = await get_connection_and_channel()

        channel.queue_declare(queue='mailer_queue', durable=True)

        message = {
            "recepient": recepients,
            "subject": Subject,
            "body": message
        }

        channel.basic_publish(
            exchange='',
            routing_key='mailer_queue',
            body=json.dumps(message),
            properties=pika.BasicProperties(delivery_mode=2) 
        )

        return True, "Email task sent to queue successfully"
    except Exception as e:
        print(f"Error sending email: {e}")
        time.sleep(5)
        return await send_email(Subject, recepients, message)

def render_html_to_string(template_name: str, context: dict) -> str: 
    return render_template(template_name, **context)

