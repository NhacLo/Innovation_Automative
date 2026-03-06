# ROS Gender Detection System - Windows to WSL

## 📋 Overview
This system detects gender using OpenCV on Windows and sends data to ROS running on WSL.

## 🔧 Setup Instructions

### 1. Install ROS on WSL Ubuntu

```bash
# On WSL Ubuntu terminal
# Install ROS Noetic (for Ubuntu 20.04) or ROS Melodic (for Ubuntu 18.04)

# For ROS Noetic:
sudo sh -c 'echo "deb http://packages.ros.org/ros/ubuntu $(lsb_release -sc) main" > /etc/apt/sources.list.d/ros-latest.list'
sudo apt install curl
curl -s https://raw.githubusercontent.com/ros/rosdistro/master/ros.asc | sudo apt-key add -
sudo apt update
sudo apt install ros-noetic-desktop-full

# Source ROS
echo "source /opt/ros/noetic/setup.bash" >> ~/.bashrc
source ~/.bashrc

# Install rosbridge for HTTP communication
sudo apt install ros-noetic-rosbridge-server
```

### 2. Install Python Dependencies on Windows

```powershell
# On Windows PowerShell
pip install opencv-python numpy requests
```

### 3. Start ROS Core on WSL

```bash
# Terminal 1 on WSL
roscore
```

### 4. Start ROS Bridge Server on WSL

```bash
# Terminal 2 on WSL
roslaunch rosbridge_server rosbridge_websocket.launch
```

### 5. Run ROS Subscriber on WSL

```bash
# Terminal 3 on WSL
cd /mnt/c/mydetect
python3 ros_subscriber.py
```

### 6. Run Gender Detection Publisher on Windows

```powershell
# On Windows PowerShell
cd c:\mydetect
python ros_sender.py
```

## 🔗 Alternative Method: Direct Socket Communication

If you don't want to use rosbridge, use direct TCP socket:

### Windows Sender (Simpler Version):
```python
import socket
import json

# Connect to ROS machine
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect(('localhost', 5555))  # WSL localhost

# Send data
data = {'gender': 'Male', 'total_people': 2}
sock.send(json.dumps(data).encode())
```

### WSL Receiver:
```python
import socket
import json

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.bind(('0.0.0.0', 5555))
sock.listen(1)

while True:
    conn, addr = sock.accept()
    data = conn.recv(1024).decode()
    print("Received:", json.loads(data))
```

## 📊 Message Format

```json
{
    "gender": "Male" or "Female",
    "total_people": 2,
    "confidence": 0.95,
    "timestamp": 1234567890.123
}
```

## 🛠️ Troubleshooting

### Find WSL IP Address:
```bash
# On WSL
hostname -I
# Or
ip addr show eth0
```

### Check ROS Topics:
```bash
# On WSL
rostopic list
rostopic echo /gender_detection
```

### Test ROS Bridge:
```bash
# On WSL - check if rosbridge is running
rosnode list
# Should show /rosbridge_websocket
```

## 📝 Configuration

Edit `ros_sender.py` to change:
- `WSL_IP`: Your WSL IP address (default: localhost)
- `ROS_BRIDGE_PORT`: Default 9090
- `ROS_TOPIC`: Topic name (default: /gender_detection)

## ⚡ Quick Start (Simple Socket Version)

See `simple_socket_sender.py` for a simpler alternative without ROS Bridge.
