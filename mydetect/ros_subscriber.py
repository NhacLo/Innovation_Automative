#!/usr/bin/env python3
"""
ROS Subscriber for Gender Detection Data
Run this on WSL Ubuntu with ROS installed
"""

import rospy
from std_msgs.msg import String
import json


def gender_callback(msg):
    """Callback function when gender data is received"""
    try:
        data = json.loads(msg.data)
        gender = data.get('gender', 'Unknown')
        total_people = data.get('total_people', 0)
        timestamp = data.get('timestamp', 0)
        
        rospy.loginfo(f"🎯 Received -> Gender: {gender} | People: {total_people}")
        
        # Add your custom logic here
        # For example: control robot, save to database, etc.
        
    except Exception as e:
        rospy.logerr(f"Error processing message: {e}")


def main():
    # Initialize ROS node
    rospy.init_node('gender_detection_subscriber', anonymous=True)
    
    # Subscribe to gender detection topic
    rospy.Subscriber('/gender_detection', String, gender_callback)
    
    rospy.loginfo("🚀 Gender Detection Subscriber Started")
    rospy.loginfo("📡 Listening on topic: /gender_detection")
    
    # Keep node running
    rospy.spin()


if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass
