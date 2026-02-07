import json
import pandas as pd
import csv
import os
from confluent_kafka import Consumer
from typing import Dict, Any
from quality_rules import order_schema

# Consumer Configuration
config: Dict[str, Any] = {
    'bootstrap.servers': 'localhost:29092',
    'group.id': 'order-audit-service-v1',
    'auto.offset.reset': 'earliest'
}

consumer = Consumer(config)
consumer.subscribe(['dbserver1.public.orders'])

# CSV File for Audit Exceptions
csv_file = "audit_exceptions_report.csv"

print("=" * 60)
print("Data Quality Monitor ACTIVE")
print("Saving rejections to: audit_exceptions_report.csv")
print("Dashboard: streamlit run dashboard_app.py")
print("=" * 60)

try:
    while True:
        msg = consumer.poll(1.0)
        if msg is None: 
            continue
        
        binary_value = msg.value()
        if binary_value is None: 
            continue

        raw_message = json.loads(binary_value.decode('utf-8'))
        order_data = raw_message.get('payload', {}).get('after', {})

        if order_data:
            df = pd.DataFrame([order_data])

            try:
                # Run validation check
                order_schema.validate(df)
                print(f"✅ PASS: Order {order_data.get('order_id', 'N/A')} is valid.")
            
            except Exception as e:
                # Extract clean error message
                error_msg = str(e).split('\n')[0]
                
                # Determine severity and invalid value based on error type
                severity = "MEDIUM"
                invalid_value = ""
                error_category = "UNKNOWN"
                
                if "email" in error_msg.lower():
                    severity = "MEDIUM"
                    invalid_value = str(order_data.get('email', 'N/A'))
                    error_category = "EMAIL"
                elif "price" in error_msg.lower() or "total_price" in error_msg.lower():
                    severity = "HIGH"
                    invalid_value = str(order_data.get('total_price', 'N/A'))
                    error_category = "PRICE"
                elif "status" in error_msg.lower():
                    severity = "MEDIUM"
                    invalid_value = str(order_data.get('status', 'N/A'))
                    error_category = "STATUS"
                elif "customer_name" in error_msg.lower():
                    severity = "MEDIUM"
                    invalid_value = str(order_data.get('customer_name', 'N/A'))
                    error_category = "NAME"
                else:
                    invalid_value = "See issue_detected for details"
                
                # Structure audit record
                error_info = {
                    "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "order_id": order_data.get('order_id', 'N/A'),
                    "customer": order_data.get('customer_name', 'Unknown'),
                    "issue_detected": error_msg,
                    "invalid_value": invalid_value,
                    "severity": severity
                }
                
                # Save to CSV
                try:
                    file_exists = os.path.isfile(csv_file)
                    with open(csv_file, 'a', newline='', encoding='utf-8') as f:
                        writer = csv.DictWriter(f, fieldnames=error_info.keys())
                        if not file_exists: 
                            writer.writeheader()
                        writer.writerow(error_info)
                    
                    print(f"❌ REJECTED: Order {order_data.get('order_id', 'N/A')} - {severity} severity [{error_category}]")
                    
                except PermissionError:
                    print("⚠️ File locked by another program! Cannot write to CSV.")
                except Exception as write_error:
                    print(f"⚠️ Error writing to CSV: {write_error}")

except KeyboardInterrupt:
    print("\n" + "=" * 60)
    print("👋 Shutting down consumer gracefully...")
    print("=" * 60)
finally:
    consumer.close()
    print("✅ Consumer closed successfully.")