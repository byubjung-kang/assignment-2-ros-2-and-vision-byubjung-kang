
#!/usr/bin/env python

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node

import wave
import struct

import sys
import glob
import os

import whisper


class WordsPublisher(Node):
    def __init__(self):
        super().__init__('words_publisher')

        # Create a publisher for recognized words.
        self.publisher_ = self.create_publisher(String, 'words', 10)

        # Subscribe to the recorded audio file paths.
        self.subscription = self.create_subscription(
            String,
            'recording',
            self.listener_callback,
            10)

        self.subscription  # prevent unused variable warning

        # Load the Whisper base speech recognition model.
        self.model = whisper.load_model("base")

    def listener_callback(self, msg):

        # Display the audio file being analyzed.
        self.get_logger().info('whisper is analysing: "%s"' % msg.data)

        # Open the recorded WAV file.
        audio_file = wave.open(msg.data)

        # Get the sample rate of the audio file.
        fs = audio_file.getframerate()

        # Read all audio frames from the file.
        audio_string = audio_file.readframes(-1)

        # Convert the raw audio bytes into integer samples.
        audio = [struct.unpack("<h", audio_string[i:i+2])[0]
                 for i in range(0, len(audio_string), 2)]

        # Create a String message for the recognized text.
        text = String()

        # Convert the recorded speech into text.
        text.data = self.mystt(fs, msg.data)

        # Display the recognized words.
        self.get_logger().info('I heard: "%s"' % text.data)

        # Publish the recognized text to the words topic.
        self.publisher_.publish(text)

    def mystt(self, fs, audio):

        # Transcribe the audio using the Whisper model.
        # Use FP32 and specify English as the language.
        transcription = self.model.transcribe(
            audio, fp16=False, language='English')

        # Display the transcription result.
        self.get_logger().info(
            'transcribe_result is: "%s"' % transcription['text'])

        # Return the text without leading or trailing spaces.
        return transcription['text'].strip()


def main(args=None):

    # Initialize ROS 2.
    rclpy.init(args=args)

    # Create the WordsPublisher node.
    words_publisher = WordsPublisher()

    # Keep the node running to receive messages.
    rclpy.spin(words_publisher)

    # Destroy the node and shut down ROS 2.
    words_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
