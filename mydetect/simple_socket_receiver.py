#!/usr/bin/env python3
"""
Simple Socket Receiver for WSL/ROS
Receives gender detection data via TCP socket
Run this on WSL Ubuntu
"""

import socket
import json
import time

# Configuration
HOST = '0.0.0.0'  # Listen on all interfaces
PORT = 5555

def main():
    # Create socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # Bind and listen
    try:
        server_socket.bind((HOST, PORT))
        server_socket.listen(1)
        print(f"🚀 Receiver started on {HOST}:{PORT}")
        print("⏳ Waiting for connection from Windows...")
        
        conn, addr = server_socket.accept()
        print(f"✅ Connected from {addr}")
        
        buffer = ""
        
        while True:
            try:
                # Receive data
                data = conn.recv(1024).decode('utf-8')
                
                if not data:
                    print("⚠️ Connection closed by client")
                    break
                
                buffer += data
                
                # Process complete messages (separated by newline)
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    
                    try:
                        message = json.loads(line)
                        gender = message.get('gender', 'Unknown')
                        total_people = message.get('total_people', 0)
                        timestamp = message.get('timestamp', 0)
                        
                        print(f"📡 Received -> Gender: {gender} | People: {total_people} | Time: {timestamp:.2f}")
                        
                        # ===================================
                        # ADD YOUR ROS PUBLISHING CODE HERE
                        # ===================================
                        # Example:
                        # pub.publish(gender_msg)
                        # rospy.loginfo(f"Gender: {gender}")
                        
                    except json.JSONDecodeError as e:
                        print(f"⚠️ Invalid JSON: {e}")
            
            except Exception as e:
                print(f"⚠️ Error receiving data: {e}")
                break
        
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        server_socket.close()
        print("✅ Socket closed")


if __name__ == "__main__":
    main()
