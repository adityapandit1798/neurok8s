#!/usr/bin/env python3
"""Worker - Consumes orders from RabbitMQ and processes them"""

import pika
import os
import json
import time
import random
import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[WORKER:%(process)d] %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration from environment
RABBIT_HOST = os.getenv('RABBIT_HOST', 'rabbitmq.app.svc.cluster.local')
RABBIT_PORT = int(os.getenv('RABBIT_PORT', '5672'))
RABBIT_USER = os.getenv('RABBIT_USER', 'admin')
RABBIT_PASS = os.getenv('RABBIT_PASS', 'admin123')
QUEUE_NAME = os.getenv('QUEUE_NAME', 'orders')
PROCESS_TIME_MIN = float(os.getenv('PROCESS_TIME_MIN', '0.5'))
PROCESS_TIME_MAX = float(os.getenv('PROCESS_TIME_MAX', '2.0'))
ERROR_RATE = int(os.getenv('ERROR_RATE', '0'))  # 0-100 percent

def process_order(order_data):
    """Simulate order processing logic"""
    order_id = order_data.get('order_id', 'unknown')
    logger.info(f"Processing order: {order_id}")
    
    # Simulate variable processing time
    process_time = random.uniform(PROCESS_TIME_MIN, PROCESS_TIME_MAX)
    time.sleep(process_time)
    
    # Simulate occasional errors (for testing alerting)
    if ERROR_RATE > 0 and random.randint(1, 100) <= ERROR_RATE:
        raise Exception(f"Simulated processing error for order {order_id}")
    
    # Simulate "business logic" - e.g., inventory check, payment, etc.
    logger.info(f"✅ Order {order_id} completed in {process_time:.2f}s")
    return True

def callback(ch, method, properties, body):
    """RabbitMQ message callback"""
    try:
        order_data = json.loads(body)
        process_order(order_data)
        # Acknowledge successful processing
        ch.basic_ack(delivery_tag=method.delivery_tag)
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse message: {str(e)}")
        # Reject and don't requeue - bad message
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        
    except Exception as e:
        logger.error(f"Error processing order: {str(e)}")
        # Reject and requeue - transient error
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

def main():
    """Main worker loop"""
    logger.info(f"Starting worker - Queue: {QUEUE_NAME}, RabbitMQ: {RABBIT_HOST}:{RABBIT_PORT}")
    
    while True:
        connection = None
        try:
            # Connect to RabbitMQ
            credentials = pika.PlainCredentials(RABBIT_USER, RABBIT_PASS)
            parameters = pika.ConnectionParameters(
                host=RABBIT_HOST,
                port=RABBIT_PORT,
                credentials=credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            connection = pika.BlockingConnection(parameters)
            channel = connection.channel()
            
            # Declare queue (idempotent)
            channel.queue_declare(queue=QUEUE_NAME, durable=True)
            
            # Prefetch 1 message at a time for fair dispatch
            channel.basic_qos(prefetch_count=1)
            
            # Start consuming
            channel.basic_consume(
                queue=QUEUE_NAME,
                on_message_callback=callback,
                auto_ack=False
            )
            
            logger.info(f"Waiting for messages on queue '{QUEUE_NAME}'. To exit press CTRL+C")
            channel.start_consuming()
            
        except pika.exceptions.AMQPConnectionError as e:
            logger.error(f"Connection error: {str(e)}. Retrying in 5 seconds...")
            if connection and not connection.is_closed:
                connection.close()
            time.sleep(5)
            
        except KeyboardInterrupt:
            logger.info("Worker shutting down...")
            if connection and not connection.is_closed:
                connection.close()
            sys.exit(0)
            
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}. Retrying in 5 seconds...")
            if connection and not connection.is_closed:
                connection.close()
            time.sleep(5)

if __name__ == '__main__':
    main()
