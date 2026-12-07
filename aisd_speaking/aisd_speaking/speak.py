
#!/usr/bin/env python

import io
from gtts import gTTS
from pydub import AudioSegment
from pydub.playback import play
from aisd_msgs.srv import Speak

import rclpy
from rclpy.node import Node


class SpeakService(Node):

    def __init__(self):
        super().__init__('speak')

        # Create a ROS 2 service named speak.
        self.srv = self.create_service(
            Speak,
            'speak',
            self.speak_callback
        )

    def speak_callback(self, request, response):

        # Create a temporary audio buffer in memory.
        with io.BytesIO() as f:

            # Convert the requested English text into MP3 audio.
            gTTS(text=request.words, lang='en').write_to_fp(f)

            # Move the file pointer back to the beginning.
            f.seek(0)

            # Load the MP3 audio from the memory buffer.
            song = AudioSegment.from_file(f, format="mp3")

            # Play the generated audio through the speaker.
            play(song)

            # Set the service response to indicate success.
            response.response = "OK"

            # Return the response to the service client.
            return response


def main(args=None):

    # Initialize ROS 2.
    rclpy.init(args=args)

    # Create the SpeakService node.
    speak_service = SpeakService()

    # Keep the service running to receive requests.
    rclpy.spin(speak_service)

    # Release node resources.
    speak_service.destroy_node()

    # Shut down ROS 2.
    rclpy.shutdown()


if __name__ == "__main__":
    main()
