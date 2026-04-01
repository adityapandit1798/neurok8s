#!/usr/bin/env python3
"""Backend API - Receives orders and pushes to RabbitMQ"""
from flask_cors import CORS
from flask import Flask, request, jsonify
import pika
import os
import uuid
import time
import random
import json
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[BACKEND] %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
# Enable CORS for all routes (for demo; restrict in production)
CORS(app, resources={r"/*": {"origins": "*"}})
# Configuration from environment
RABBIT_HOST = os.getenv('RABBIT_HOST', 'rabbitmq.app.svc.cluster.local')
RABBIT_PORT = int(os.getenv('RABBIT_PORT', '5672'))
RABBIT_USER = os.getenv('RABBIT_USER', 'admin')
RABBIT_PASS = os.getenv('RABBIT_PASS', 'admin123')
QUEUE_NAME = os.getenv('QUEUE_NAME', 'orders')

def get_rabbit_connection():
    """Create a new RabbitMQ connection"""
    credentials = pika.PlainCredentials(RABBIT_USER, RABBIT_PASS)
    parameters = pika.ConnectionParameters(
        host=RABBIT_HOST,
        port=RABBIT_PORT,
        credentials=credentials,
        heartbeat=600,
        blocked_connection_timeout=300
    )
    return pika.BlockingConnection(parameters)

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "backend",
        "version": "1.0.0"
    }), 200

@app.route('/order', methods=['POST'])
def create_order():
    """Create a new order and publish to RabbitMQ"""
    try:
        data = request.get_json(silent=True) or {}
        order_id = str(uuid.uuid4())[:8]
        
        # Prepare order payload
        order_data = {
            "order_id": order_id,
            "customer": data.get('customer', 'anonymous'),
            "product": data.get('product', 'default-product'),
            "quantity": int(data.get('quantity', 1)),
            "timestamp": time.time(),
            "source": "backend-api"
        }
        
        # Publish to RabbitMQ
        connection = get_rabbit_connection()
        channel = connection.channel()
        channel.queue_declare(queue=QUEUE_NAME, durable=True)
        
        channel.basic_publish(
            exchange='',
            routing_key=QUEUE_NAME,
            body=json.dumps(order_data),
            properties=pika.BasicProperties(
                delivery_mode=2,  # Make message persistent
                content_type='application/json'
            )
        )
        connection.close()
        
        logger.info(f"Order created: {order_id} for customer={order_data['customer']}")
        
        return jsonify({
            "message": "Order created successfully",
            "order_id": order_id,
            "queue": QUEUE_NAME,
            "status": "queued"
        }), 201
        
    except pika.exceptions.AMQPConnectionError as e:
        logger.error(f"RabbitMQ connection error: {str(e)}")
        return jsonify({"error": "Queue service unavailable", "details": str(e)}), 503
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": "Internal server error", "details": str(e)}), 500

@app.route('/simulate-load', methods=['POST'])
def simulate_load():
    """Generate multiple orders for load testing"""
    try:
        data = request.get_json(silent=True) or {}
        count = int(data.get('count', 10))
        
        logger.info(f"Starting load simulation: {count} orders")
        
        for i in range(count):
            order_id = str(uuid.uuid4())[:8]
            order_data = {
                "order_id": order_id,
                "customer": f"loadtest-{i}",
                "product": f"product-{random.randint(1, 100)}",
                "quantity": random.randint(1, 10),
                "timestamp": time.time(),
                "source": "load-simulator"
            }
            
            connection = get_rabbit_connection()
            channel = connection.channel()
            channel.queue_declare(queue=QUEUE_NAME, durable=True)
            
            channel.basic_publish(
                exchange='',
                routing_key=QUEUE_NAME,
                body=json.dumps(order_data),
                properties=pika.BasicProperties(delivery_mode=2)
            )
            connection.close()
        
        logger.info(f"Load simulation complete: {count} orders published")
        
        return jsonify({
            "message": f"Successfully created {count} orders",
            "queue": QUEUE_NAME
        }), 200
        
    except Exception as e:
        logger.error(f"Load simulation failed: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/simulate-error', methods=['POST'])
def simulate_error():
    """Intentionally fail for testing alerts (configurable error rate)"""
    try:
        data = request.get_json(silent=True) or {}
        error_rate = int(data.get('error_rate', 50))
        
        if random.randint(1, 100) <= error_rate:
            logger.error("Simulated error triggered by /simulate-error endpoint")
            raise Exception("Intentional failure for testing alerting")
        
        return jsonify({"message": "No error this time", "error_rate": error_rate}), 200
        
    except Exception as e:
        return jsonify({"error": str(e), "simulated": True}), 500

if __name__ == '__main__':
    logger.info(f"Starting backend service on port 5000")
    logger.info(f"RabbitMQ: {RABBIT_HOST}:{RABBIT_PORT}, Queue: {QUEUE_NAME}")
    app.run(host='0.0.0.0', port=5000, debug=False)
